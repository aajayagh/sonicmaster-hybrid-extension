"""Prepare fixed audio, features and a shared cross-fitted anchor on CPU."""
from pathlib import Path
import hashlib
import io
import json
import math
import os
import tempfile
import time
import numpy as np
import pandas as pd
import soundfile as sf
from common import *
from data_contract import load_bank, discover_a1
from checkpoint_io import specialist_bundle, validate_specialist
from scientific_sources import SOURCES, SOURCE_SHA256

GENERATOR_SHA='851b88705e838fdf165088f4538fbd2fa27381a2cc2defe8b53d839a3cc841c4'


def wave_hash(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype='<f4').tobytes()).hexdigest()


def equal_params(a,b):
    a,b=plain(a),plain(b)
    if isinstance(a,dict) and isinstance(b,dict):
        return a.keys()==b.keys() and all(equal_params(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):
        return len(a)==len(b) and all(equal_params(x,y) for x,y in zip(a,b))
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return bool(np.isfinite(a) and np.isfinite(b) and np.isclose(a,b,rtol=1e-9,atol=1e-10))
    return a==b


def find_data(root, override, expected):
    candidates=[Path(override)] if override else sorted({p.parent for p in Path(root).rglob('restoration64_manifest.json')})
    good=[]
    for path in candidates:
        try:
            if read_json(path/'restoration64_manifest.json')==expected:good.append(path)
        except (OSError,ValueError):pass
    if not good:raise RuntimeError('Attach Restoration64 matching the Bank, or set DATA_OVERRIDE.')
    # Equivalent manifests are resolved deterministically; files are verified next.
    return sorted(good,key=str)[0]


def input_namespace(data):
    source=(data/'degradation_generator.py').read_bytes()
    if hashlib.sha256(source).hexdigest()!=GENERATOR_SHA:
        raise RuntimeError('Restoration64 degradation generator SHA mismatch.')
    generator={'__name__':'sonicmaster_verified_generator','__file__':str(data/'degradation_generator.py')}
    exec(compile(source,str(data/'degradation_generator.py'),'exec'),generator)
    ns={'__name__':'sonicmaster_frozen_input','DATA':data,'degrade':generator['degrade']}
    exec(compile(SOURCES['CPU_INPUT'],'frozen_cpu_input.py','exec'),ns)
    def case_audio(row):
        g=ns['read30'](row['track'],row['context_start'])
        x,params=generator['degrade'](g,row['kind'],int(row['severity']),int(row['seed']))
        return g,ns['checked'](x,g),params
    ns['case_audio']=case_audio
    return ns


def audit_waveform(bank,row,g,x,params,ns,audit,numeric_audit):
    cid=row['cache_id'];prefix='cache/cases/'+cid+'/'
    if g.shape!=(2,30*SR) or x.shape!=g.shape or not np.isfinite(g).all() or not np.isfinite(x).all():
        raise RuntimeError('Invalid stereo 30-second waveform: '+cid)
    gh,xh=wave_hash(g),wave_hash(x)
    if gh!=row['reference_sha256']:raise RuntimeError('Reference SHA differs from Bank: '+cid)
    done_path=bank.bank_file(prefix+'done.json');done=read_json(done_path)
    expected={'protocol':bank.ph,'case':cid,'input_sha256':row['input_sha256'],
              'reference_sha256':row['reference_sha256'],'prompt':bank.protocol['prompts'][row['kind']]}
    if done.get('identity')!=expected:raise RuntimeError('Bank done/index identity mismatch: '+cid)
    param_path=bank.bank_file(prefix+'params.json')
    if done['files'].get('params.json')!=sha(param_path) or not equal_params(params,read_json(param_path)):
        raise RuntimeError('Bank generator parameter mismatch: '+cid)
    features=ns['router_features'](x[:,10*SR:20*SR])
    rec={'case':cid,'input_sha256':xh,'reference_sha256':gh,
         'bank_input_sha256':row['input_sha256'],'exact_bank_input':xh==row['input_sha256'],
         'source_done_sha256':sha(done_path),'provenance':'EXACT_BANK',
         'frozen_input_contract':'ONE_CASE_FLOAT32_IN_MEMORY_VERIFIED',
         'historical_comparison':'exact input' if xh==row['input_sha256'] else 'numeric provenance only'}
    if xh!=row['input_sha256'] and row['audited']:
        name=row['source_case']
        if name not in audit.index or name not in numeric_audit.files:
            raise RuntimeError('Missing original numeric audit: '+name)
        idx=np.linspace(0,x.shape[-1]-1,4096,dtype=np.int64)
        expected_sparse=np.asarray(numeric_audit[name],dtype=np.float32)
        actual=x[:,idx]
        ratio=float(np.sqrt(np.mean(np.square(x,dtype=np.float64)))/
                    max(np.sqrt(np.mean(np.square(g,dtype=np.float64))),EPS))
        if expected_sparse.shape!=actual.shape or not np.isfinite(expected_sparse).all() or not np.allclose(actual,expected_sparse,rtol=2e-5,atol=2e-6):
            raise RuntimeError('Original sparse numeric audit failed: '+cid)
        if not np.isclose(ratio,float(audit.loc[name,'rms_ratio']),rtol=2e-5,atol=2e-6):
            raise RuntimeError('Original RMS-ratio audit failed: '+cid)
        rec.update(provenance='ORIGINAL_SPARSE_NUMERIC',
                   dataset_input_sha256=str(audit.loc[name,'input_sha256']),
                   sparse_max_abs=float(np.max(np.abs(actual-expected_sparse))),rms_ratio=ratio)
    elif xh!=row['input_sha256']:
        feat_path=bank.bank_file(prefix+'features.npz');metric_path=bank.bank_file(prefix+'metrics.json')
        if done['files'].get('features.npz')!=sha(feat_path) or done['files'].get('metrics.json')!=sha(metric_path):
            raise RuntimeError('Bank numeric-proxy files mismatch: '+cid)
        with np.load(feat_path,allow_pickle=False) as f:
            names=[str(v) for v in f['feature_names'].tolist()]
            expected_features=np.asarray(f['router'],dtype=np.float64)
        if names!=ns['FEATURE_NAMES'] or expected_features.shape!=features.shape or not np.allclose(features,expected_features,rtol=2e-4,atol=5e-5):
            raise RuntimeError('Bank 99-feature numeric proxy failed: '+cid)
        copies=[v for v in read_json(metric_path) if v.get('method')=='COPY']
        if len(copies)!=1:raise RuntimeError('Missing/ambiguous Bank COPY metric: '+cid)
        cg,cx=g[:,10*SR:20*SR].astype(np.float64),x[:,10*SR:20*SR].astype(np.float64)
        mse=float(np.mean((cx-cg)**2));nmse=mse/max(float(np.mean(cg*cg)),EPS)
        if not np.isclose(mse,float(copies[0]['MSE']),rtol=2e-4,atol=2e-7) or not np.isclose(nmse,float(copies[0]['NMSE']),rtol=2e-4,atol=2e-7):
            raise RuntimeError('Bank COPY metric numeric proxy failed: '+cid)
        rec.update(provenance='BANK_FEATURE_METRIC_PROXY',
                   feature_max_abs=float(np.max(np.abs(features-expected_features))),
                   current_copy_mse=mse,current_copy_nmse=nmse)
    return features,rec



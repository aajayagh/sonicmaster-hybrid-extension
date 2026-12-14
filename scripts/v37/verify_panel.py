"""Validate r05 measurement receipts before admitting them to a selection panel."""
from collections import Counter
import hashlib
import json
import math
import re

from scripts.extension.v5_c3_validation import FIXED, LEARNED, OVERRIDE
from .roster import require


ARMS = {'export0': [OVERRIDE,LEARNED], 'export1': ['base_ctf',FIXED],
        'export2': ['k05','k1'], 'export3': ['M2']}


def load(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_trace(rows, ids, strengths):
    expected=Counter((sid,k) for sid in ids for k in strengths)
    require(Counter((r['sample_id'],r['k']) for r in rows)==expected,'Unexpected EnvA0 combinations')
    for row in rows:
        require(row['finite'] is True and row['frames']==1320960,'Invalid EnvA0 waveform')
        require(all(math.isfinite(row[k]) for k in ('peak_before','peak_after','seconds_elapsed')),
                'Missing or non-finite EnvA0 telemetry')
        require(row['peak_before']>0 and 0<row['peak_after']<=1 and row['seconds_elapsed']>=0,'Invalid peak or elapsed time')
        if row['k']==0:
            require(0<=row['identity']<=1e-6,'Failed EnvA0 identity')


def verify_export(root, core, files):
    paths={p.name:p for p in files}
    expected={'receipt.json'}
    if core=='export2':
        expected.update(['smoke.json','env_trace.json'])
    require(set(paths)==expected and len(paths)==len(files),'Missing or duplicate export artifacts')
    d=load(paths['receipt.json'])
    require(d['arms']==ARMS[core] and d['protocol']==sha(root/'protocol_A1.json'),'Wrong panel or protocol')
    require(d['build']['part']==int(core[-1]) and d['build']['stage']=='export','Mismatched job')
    require(d['build']['files']['env.json']==sha(root/'protocol_envA0.json'),'Changed EnvA0 protocol')
    require(set(d['scores'])>={'embeddings.npz','pq.json','spectral.json'},'Incomplete measurement')
    require(all(re.fullmatch('[a-f0-9]{64}',v) for v in d['scores'].values()),'Invalid score hash')
    checks={}
    for i in range(2):
        checks.update(load(root/f'parity{i}.json')['arms'])
    require(d['parity']==checks and all(v['passed'] for v in checks.values()),'PCM16 parity evidence changed')
    for arm in ARMS:
        previous=root/arm/'receipt.json'
        if previous.is_file():
            require(load(previous)['versions']==d['versions'],'Mixed scoring versions')
    if core=='export2':
        spec=load(root/'protocol_envA0.json')
        ids=load(root/'c3b/pq.json')['ids']
        for name in ('smoke.json','env_trace.json'):
            require(sha(paths[name])==d['scores'][name],'Trace file changed')
        verify_trace(load(paths['smoke.json']),spec['smoke_ids'],spec['kappa'])
        verify_trace(load(paths['env_trace.json']),ids,[k for k in spec['kappa'] if k!=0])
    if core=='export3':
        original=load(root/'parity0.json')['records']
        switches=[sid for sid,v in original.items() if v[OVERRIDE]['u']>=.5]
        require(sorted(d['switched'])==sorted(switches),'M2 changed threshold or IDs')

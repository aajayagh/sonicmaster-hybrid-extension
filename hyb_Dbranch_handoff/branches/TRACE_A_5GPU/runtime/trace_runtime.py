"""Five independent TRACE-A GPU shards. Each regenerates one verified input at a time."""
from pathlib import Path
import os,sys,io,json,math,time,tempfile,logging,random,hashlib,traceback,uuid,gc
import importlib.metadata as md
import numpy as np
import pandas as pd
import soundfile as sf
from common import *
from data_contract import load_bank,discover_a1
from checkpoint_io import specialist_bundle,validate_specialist
from scientific_sources import SOURCES,SOURCE_SHA256
from trace_inputs import find_data,input_namespace,audit_waveform,wave_hash,GENERATOR_SHA
from trace_oracle import POOL,METHODS,POLICY,run_oracles,nmse
from trace_checkpoint import Periodic,zip_atomic

N_SHARDS=5
SCHEMA='D027-TRACE-A-v1'

class RepeatedIDs(logging.Filter):
    def filter(self,record):
        msg=record.getMessage().lower();return not (('txt_ids' in msg or 'img_ids' in msg) and 'deprecated' in msg and '3d' in msg)

def stratified_plan(rows,mode):
    # Deterministic round robin over partition/kind/severity groups, balancing exactly by count.
    from collections import defaultdict
    groups=defaultdict(list)
    for row in rows:groups[(row['partition'],row['kind'],str(row['severity']))].append(row)
    bins=[[] for _ in range(N_SHARDS)];offset=0
    for key,rs in sorted(groups.items()):
        for j,r in enumerate(sorted(rs,key=lambda r:r['cache_id'])):bins[(offset+j)%N_SHARDS].append(r)
        offset=(offset+len(rs))%N_SHARDS
    # Interleave task groups in each shard; validation and clean/clip/reverb canaries are early.
    def ordering(rs):
        groups=defaultdict(list)
        for r in rs:groups[(r['partition'],r['kind'])].append(r)
        keys=sorted(groups,key=lambda k:(k[0]!='validation',k[1] not in ('clipping','clean','small_room','big_room','mixed_room'),k))
        return [groups[k][i] for i in range(max(map(len,groups.values()),default=0)) for k in keys if i<len(groups[k])]
    bins=[ordering(b) for b in bins]
    if mode=='SMOKE':bins=[b[:2] for b in bins]
    elif mode=='PILOT':bins=[b[:8] for b in bins]
    elif mode!='FULL':raise ValueError('MODE must be FULL, PILOT or SMOKE')
    return bins

def init_asset_namespace(bank,root,out,config):
    import torch
    if not torch.cuda.is_available():raise RuntimeError('Enable GPU accelerator; one independent GPU notebook per shard.')
    torch.set_float32_matmul_precision('highest');torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    ns={'__name__':'trace_frozen_gpu','BANK':bank.root,'INV':bank.inventory,'protocol':bank.protocol,'PH':bank.ph,'ROOT':root,'OUT':out,'WORK':Path(config['WORK_ROOT']),
        'STUDY':'D027_TRACE_A','MODE':'FULL','SR':SR,'EPS':EPS,'SEED':20261211,'DEVICE':'cuda:0','bank_file':bank.bank_file,'readj':read_json,'sha':sha,'digest':digest,
        'js':lambda name,obj:write_json(out/name,obj),'heartbeat':heartbeat,'RepeatedIDs':RepeatedIDs,'tempfile':tempfile,'md':md,'logging':logging,'Path':Path,'os':os,'sys':sys,'json':json,'hashlib':hashlib,
        'RUN_PQ':False,'RUN_FAD':False,'ALLOW_HF_METADATA_LOOKUP':True,'RIR_OVERRIDE':''}
    for name in ('GPU_IMPORTS','ASSETS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
    return ns

def finish_models(ns,bundles):
    import torch
    for name in ('GPU_METRICS','EXPERTS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
    for study,var in [('D025CL1','CL'),('D025R1','RN')]:
        bundle=bundles[study];state=torch.load(io.BytesIO(bundle['raw']['expert_weights.pt']),map_location='cpu',weights_only=True)
        net=ns['ClipExpert']() if var=='CL' else ns['RoomExpert']();net.load_state_dict(state,strict=True)
        if not all(torch.isfinite(t).all() for t in net.state_dict().values()):raise RuntimeError('Nonfinite expert weights')
        ns[var]=net.to('cuda:0').eval().requires_grad_(False);ns['CL_LOCK' if var=='CL' else 'RN_LOCK']=bundle['lock']
    for name in ('MODEL_SETUP','MODEL_FUNCTIONS','POOL'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
    t=np.arange(4*SR,dtype=np.float32)/SR;a=np.stack([.2*np.sin(2*np.pi*110*t),.2*np.sin(2*np.pi*170*t)]).astype(np.float32);c=np.clip(a,-.1,.1);m=ns['clip_mask'](c)
    y=ns['clip_predict'](ns['CL'],c)
    if not np.isfinite(y).all() or not np.array_equal(y[~m],c[~m]):raise RuntimeError('Clip projection API test failed')
    y=ns['room_predict'](ns['RN'],a)
    if y.shape!=a.shape or not np.isfinite(y).all():raise RuntimeError('Room expert API test failed')
    print('[MODEL FUNCTIONAL PREFLIGHT PASS]',torch.cuda.get_device_name(0),flush=True)


def verify_audio_sources(data,rows,a1,input_ns):
    meta=pd.read_csv(data/'metadata.csv');plan=pd.read_csv(data/'evaluation_cases.csv');audit=pd.read_csv(data/'case_audit.csv').set_index('case')
    numeric=np.load(data/'case_numeric_audit.npz',allow_pickle=False)
    if meta.track.nunique()!=64 or len(audit)!=384 or plan.case.nunique()!=384:raise RuntimeError('Unexpected Restoration64 metadata')
    tracks={r['track'] for r in rows};reserved=set(a1['split']['test_reserved'])
    if tracks&reserved:raise RuntimeError('Reserved test data must never be read')
    chosen=meta[meta.track.isin(tracks)]
    if len(chosen)!=len(tracks):raise RuntimeError('Missing or duplicate source tracks')
    for r in chosen.to_dict('records'):
        path=data/'ground_truth'/f"{r['track']}.wav";info=sf.info(path)
        if (info.samplerate,info.channels,info.frames)!=(SR,2,90*SR) or sha(path)!=r['wav_sha256']:raise RuntimeError('Ground truth source mismatch: '+r['track'])
    input_ns['FEATURE_NAMES'].extend(a1['feature_names'])
    return audit,numeric


def latent_pair(bank,row,x30,g30,ns):
    import torch
    cid=row['cache_id'];exact=wave_hash(x30)==row['input_sha256'] and wave_hash(g30)==row['reference_sha256']
    if exact:
        pre=f'cache/cases/{cid}/';done=read_json(bank.bank_file(pre+'done.json'));p=bank.bank_file(pre+'latents.pt')
        if sha(p)!=done['files'].get('latents.pt'):raise RuntimeError('Latent SHA mismatch: '+cid)
        c=torch.load(p,map_location='cpu',weights_only=True);z=c['initial'].to('cuda:0');generic=c['final_generic'].to('cuda:0');specific=c['states'][-1].to('cuda:0')
        if tuple(c['states'].shape)!=(11,1,64,645):raise RuntimeError('Invalid cached trajectory geometry')
        origin='BANK_EXACT'
    else:
        z=ns['encode_native'](x30);generic=ns['flow'](z,duration=30,prompt=ns['GENERIC_PROMPT'],native=True);specific=ns['flow'](z,duration=30,prompt=ns['PROMPTS'][row['kind']],native=True);origin='FRESH_NATIVE_NUMERIC_AUDIT'
    if any(tuple(a.shape)!=(1,64,645) or not torch.isfinite(a).all() for a in (z,generic,specific)):raise RuntimeError('Invalid latent tensor')
    return z,generic,specific,origin


def sample_ids(bins):
    # One deterministic development/validation clip per kind; no test and no metric-driven selection.
    rows=[r for b in bins for r in b];chosen={}
    for r in sorted(rows,key=lambda r:(r['partition']!='validation',r['kind'],r['cache_id'])):chosen.setdefault(r['kind'],r['cache_id'])
    return set(chosen.values())


def run_case(bank,a1,row,ns,input_ns,audit,numeric,out,identity,save_audio,first_exact):
    import torch
    cid=row['cache_id'];start=time.monotonic();g30,x30,p=input_ns['load23'](row)
    feats,prov=audit_waveform(bank,row,g30,x30,p,input_ns,audit,numeric)
    g,x=g30[:,10*SR:20*SR].copy(),x30[:,10*SR:20*SR].copy()
    with torch.inference_mode():
        z,generic,specific,origin=latent_pair(bank,row,x30,g30,ns)
        if origin=='BANK_EXACT' and not first_exact[0]:
            fresh=ns['encode_native'](x30);err=ns['relnorm'](fresh,z)
            if err>1e-4:raise RuntimeError(f'Native encoder parity failed: {err:.6g}')
            # Verify the actual upstream hook and 10-step trajectory against the original implementation.
            ns['verify_parity'](fresh,ns['PROMPTS'][row['kind']]);fresh_spec=ns['flow'](fresh,duration=30,prompt=ns['PROMPTS'][row['kind']],native=True);serr=ns['relnorm'](fresh_spec,specific)
            if serr>1e-4:raise RuntimeError(f'Cached specific flow parity failed: {serr:.6g}')
            write_json(out/'native_parity.json',{'case':cid,'encoder_relative_error':err,'specific_relative_error':serr});first_exact[0]=True
        raw=ns['blind_pool'](x30,z,generic);safe=ns['guard_pool'](x,raw)
        waves=dict(raw);waves.update({'SAFE_'+k:v for k,v in safe.items() if k!='COPY'})
        waves.update(GT=g,E0_SPECIFIC=ns['render_latent'](specific),VAE_RECON=ns['render_latent'](z))
        if set(waves)!=set(POOL)|{'GT','E0_SPECIFIC','VAE_RECON'}:raise RuntimeError('Unexpected source pool')
        records,rendered,details=run_oracles(waves,g,x,row,p,ns,'cuda:0',x30=x30)
    # A1 is historical reference only. No old scores are substituted for current waveforms.
    old=a1['metrics'];hist=old[(old.cache_id==cid)&old.method.isin(['COPY','E0_GENERIC','E0_SPECIFIC','VAE_RECON'])].set_index('method')
    current={r['method']:r for r in records};parity={}
    for k in hist.index:
        n=float(hist.loc[k,'NMSE']);v=float(current[k]['NMSE']);parity[k]={'historical_nmse':n,'current_nmse':v,'absolute_delta':abs(v-n),'exact_bank_input':origin=='BANK_EXACT'}
        if k=='COPY' and not np.isclose(v,n,rtol=2e-4,atol=2e-7):raise RuntimeError('Historical COPY NMSE parity failed: '+cid)
    for r in records:r.update({k:row[k] for k in ('cache_id','case','track','kind','partition','severity')},latent_origin=origin)
    audio={}
    if save_audio:
        names=('COPY','GT','E0_SPECIFIC','E0_GENERIC','GLOBAL_NO_COPY','TF_WITH_INPUT','TRACE_CONSTRAINED_ORACLE','TRACE_PRIVILEGED_ORACLE')
        for k in names:
            if k not in rendered:continue
            path=out/'audio'/f'{cid}__{k}.wav';path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.partial');sf.write(tmp,rendered[k].T,SR,format='WAV',subtype='FLOAT');os.replace(tmp,path);audio[str(path.relative_to(out))]=sha(path)
    return {'schema':SCHEMA,'run_id':identity,'case_id':cid,'row':{k:row[k] for k in ('cache_id','case','track','kind','partition','severity')},'input_sha256':wave_hash(x30),'reference_sha256':wave_hash(g30),'provenance':prov,'latent_origin':origin,'a1_parity':parity,'oracle_audit':details,'records':records,'audio_sha256':audio,'elapsed_seconds':time.monotonic()-start}


def flatten_records(units):
    rows=[]
    for u in units:
        for r in u['records']:
            out={k:v for k,v in r.items() if not isinstance(v,(dict,list))}
            for k,v in r.items():
                if isinstance(v,(dict,list)):out[k+'_json']=json.dumps(plain(v),sort_keys=True,ensure_ascii=True,separators=(',',':'))
            rows.append(out)
    return pd.DataFrame(rows)


def run(config,build):
    import torch
    root=Path(config['INPUT_ROOT']);work=Path(config['WORK_ROOT']);shard=int(config['SHARD_ID']);mode=str(config['MODE']).upper()
    if not 0<=shard<N_SHARDS:raise ValueError('SHARD_ID must be 0..4')
    out=work/f'D027_TRACE_A_{mode}_S{shard}_{uuid.uuid4().hex[:8]}';out.mkdir(parents=True,exist_ok=False);unit_paths=[];cp=None;numeric=None
    try:
        with heartbeat('01 Validate Bank identity and A1 plan'):
            bank=load_bank(root,config.get('BANK_OVERRIDE',''));a1=discover_a1(root,bank,config.get('A1_OVERRIDE',''),report_dir=out)
            bins=stratified_plan(a1['rows'],mode);rows=bins[shard];assignments=[[r['cache_id'] for r in b] for b in bins]
            if mode=='FULL' and (sum(map(len,bins))!=438 or sorted(map(len,bins))!=[87,87,88,88,88]):raise RuntimeError('Full sharding coverage mismatch')
            if len(set(sum(assignments,[])))!=sum(map(len,assignments)):raise RuntimeError('Duplicate shard cases')
            print('[SHARD PLAN]',list(map(len,bins)),'this shard=',shard,flush=True)
        # Local verified model assets first, before expensive audio reconstruction or GPU models.
        ns=init_asset_namespace(bank,root,out,config)
        with heartbeat('02 Verify Restoration64, experts and selected reference files'):
            data=find_data(root,config.get('DATA_OVERRIDE',''),bank.protocol['dataset_manifest']);manifest=read_json(data/'restoration64_manifest.json')
            if manifest.get('generator_sha256')!=GENERATOR_SHA:raise RuntimeError('Generator manifest mismatch')
            bundles={s:validate_specialist(specialist_bundle(root,s,config.get('CHECKPOINTS_OVERRIDE','')),s,a1,manifest,data) for s in ('D025CL1','D025R1')}
            ins=input_namespace(data)
            if any(r['kind']=='real_rir' for r in rows):
                rir=Path(config.get('RIR_OVERRIDE') or root/'d022-real-rir');ins['REAL_IR']=sorted(rir.rglob('*.wav')) if rir.is_dir() else []
                if not ins['REAL_IR']:raise RuntimeError('Real RIR cases require original RIR dataset via RIR_OVERRIDE')
            audit,numeric=verify_audio_sources(data,rows,a1,ins)
        identity={'schema':SCHEMA,'build':build,'mode':mode,'bank':bank.ph,'bank_inventory_sha':bank.complete['inventory_sha256'],'a1_files_sha':a1['files_sha'],'a1_identity':digest(a1['identity']),'dataset_manifest':digest(manifest),'data_identity':{'metadata':sha(data/'metadata.csv'),'evaluation_cases':sha(data/'evaluation_cases.csv'),'case_audit':sha(data/'case_audit.csv'),'numeric_audit':sha(data/'case_numeric_audit.npz')},'specialists':{k:v['hash'] for k,v in bundles.items()},'generator':GENERATOR_SHA,'versions':{k:v for k,v in runtime_versions().items() if k not in ('platform','huggingface_hub')},'policy':POLICY,'sources':SOURCE_SHA256,'assignments':assignments,'split':a1['split'],'test_used':False}
        common_id=digest(identity);run_id=digest({'common_id':common_id,'shard':shard})
        write_json(out/'run_identity.json',{'identity':identity,'common_id':common_id,'run_id':run_id,'shard':shard,'gpu_name':torch.cuda.get_device_name(0),'gpu_capability':list(torch.cuda.get_device_capability(0))})
        write_json(out/'shard_plan.json',{'shard':shard,'rows':rows,'assignments':assignments,'all_rows':[{k:r[k] for k in ('cache_id','case','track','kind','partition','severity')} for b in bins for r in b]})
        cp=Periodic(out,run_id,config);ensure_free(out,350_000_000)
        finish_models(ns,bundles);del bundles
        # First case on each shard is a real canary. No HF gate or cross-notebook dependency.
        progress=Progress(out,f'TRACE A GPU {shard+1}/5',len(rows));first_exact=[False];units=[];score=sample_ids(bins) if config.get('SAVE_LISTENING_SAMPLES',True) else set()
        for i,row in enumerate(rows,1):
            tick=time.monotonic();cid=row['cache_id'];print('[CASE START]',shard,i,len(rows),row['kind'],cid,flush=True)
            with heartbeat('TRACE case '+cid):u=run_case(bank,a1,row,ns,ins,audit,numeric,out,run_id,cid in score,first_exact)
            if len(u['records'])!=len(METHODS) or {r['method'] for r in u['records']}!=set(METHODS):raise RuntimeError('Incomplete oracle records')
            path=out/'units'/f'{cid}.json';write_json(path,u);unit_paths.append(path);units.append(u)
            cp.tick(unit_paths);progress.show(i,0,cid,time.monotonic()-tick)
            if i==1:print('[REAL CASE CANARY PASS] shard',shard,flush=True)
            if i==min(8,len(rows)):print('[EARLY PILOT COMPLETE]',i,'cases in this shard; continuing automatically',flush=True)
        table=flatten_records(units);atomic_csv(table,out/'case_metrics.csv');
        fixed={'run_identity.json':out/'run_identity.json','shard_plan.json':out/'shard_plan.json','case_metrics.csv':out/'case_metrics.csv','checkpoint_policy.json':out/'checkpoint_policy.json'}
        for p in unit_paths:fixed[f'units/{p.name}']=p
        for name in ('ModelAssetAudit.json','weights_audit.json','native_parity.json','hook_parity.json','partition_audit.json','source_rejections.json'):
            if (out/name).is_file():fixed[name]=out/name
        marker={'schema':SCHEMA,'status':'SHARD_FULL_LOCAL_COMPLETE' if mode=='FULL' else f'SHARD_{mode}_LOCAL_COMPLETE','common_id':common_id,'run_id':run_id,'shard':shard,'mode':mode,'cases':len(rows),'records':len(table),'case_ids':assignments[shard],'files':{k:sha(p) for k,p in fixed.items()},'audio_files':{k:v for u in units for k,v in u['audio_sha256'].items()},'test_used':False,'cloud_required':False}
        write_json(out/'TRACE_A_SHARD_COMPLETE.json',marker);fixed['TRACE_A_SHARD_COMPLETE.json']=out/'TRACE_A_SHARD_COMPLETE.json'
        archive=work/f'TRACE_A_{mode}_S{shard}_{run_id[:12]}_reports.zip';zip_atomic(archive,fixed)
        cp.finish(unit_paths);write_json(out/'FINAL_STATUS.json',{'status':marker['status'],'archive':str(archive),'cases':len(rows),'cloud_required':False});print('[TRACE A SHARD COMPLETE]',archive,flush=True)
        return str(archive)
    except BaseException as e:
        write_json(out/'FAILURE.json',{'status':'FAILED','type':type(e).__name__,'message':str(e)[:1500],'completed_cases':len(unit_paths)})
        # Preserve completed local units even when the current case fails; no mandatory remote flush.
        if cp is not None and unit_paths:
            try:cp.tick(unit_paths,force=True)
            except Exception as ex:print('[LOCAL SNAPSHOT ERROR]',type(ex).__name__,flush=True)
        raise
    finally:
        if numeric is not None:numeric.close()

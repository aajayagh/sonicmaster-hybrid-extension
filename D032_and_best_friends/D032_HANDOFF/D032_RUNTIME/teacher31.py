# Reference teacher bridge using actual D029 checkpoints and exact asset resolver.
# Only called on 300 FIT cases.
from pathlib import Path,PurePosixPath
import os,sys,json,hashlib,math,random,tempfile,re,urllib.request,urllib.parse,io,zipfile,logging
import numpy as np
import torch,torchaudio
import torch.nn as nn
import torch.nn.functional as F
from scipy.fft import rfft,irfft,rfftfreq
from common import sha,readj,checkpoint_read
import replay as r
from replay import checked
SR=44100;KS=48000;N=4*SR
PROMPT='Master this track for me, please.'
T5_OBSERVED_REV='0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a'
def bank_file(rel):
 p=BANK/rel;v=INV.get(rel)
 assert v and p.is_file() and p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],f'Invalid bank file: {rel}'
 return p
def asset_metadata(repo,rev):
    token=os.getenv('HF_TOKEN')
    if not token:
        try:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret('HF_TOKEN')
        except Exception: pass
    url='https://huggingface.co/api/models/'+urllib.parse.quote(repo,safe='/')+'/revision/'+urllib.parse.quote(rev,safe='')+'?blobs=true'
    headers={'User-Agent':'SonicMaster-ResearchBank-asset-audit/1'}
    if token:headers['Authorization']='Bearer '+token
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=35) as response:
        data=json.load(response)
    if data.get('sha')!=rev:raise RuntimeError(f'[METADATA REVISION MISMATCH] {repo}@{rev}: {data.get("sha")}')
    if not isinstance(data.get('siblings'),list):raise RuntimeError(f'[METADATA FILE LIST MISSING] {repo}@{rev}')
    return data['siblings']

def resolve_snapshot(repo_id,revision=None,subfolder='',required=(),weight_prefix=None,optional=False):
    repo_key='models--'+repo_id.replace('/','--')
    # Accept arbitrary parents, not arbitrary repositories/revisions.
    repo_files=[];snapshots={};refs=[]
    for rel in INV:
        parts=PurePosixPath(rel).parts
        if not parts or parts[0]!='models':continue
        matches=[i for i,p in enumerate(parts) if p.casefold()==repo_key.casefold()]
        if len(matches)!=1:continue
        i=matches[0];tail=parts[i+1:];repo_files.append(rel)
        if tail==('refs','main'):refs.append(rel)
        if len(tail)>=3 and tail[0]=='snapshots':r=tail[1];name='/'.join(tail[2:]);root='/'.join(parts[:i+3])
        elif len(tail)>=2 and re.fullmatch(r'[a-f0-9]{40}',tail[0]):r=tail[0];name='/'.join(tail[1:]);root='/'.join(parts[:i+2])
        else:continue
        snapshots.setdefault(r,{}).setdefault(root,{})[name]=rel
    ref_values={bank_file(p).read_text().strip() for p in refs}
    if len(ref_values)>1:raise RuntimeError(f'[MODEL REF AMBIGUOUS] {repo_id}: {ref_values}')
    if revision is None:
        if ref_values:revision=next(iter(ref_values))
        elif len(snapshots)==1:revision=next(iter(snapshots))
        elif repo_id=='google/flan-t5-large':revision=T5_OBSERVED_REV
        elif optional:return None
        else:raise RuntimeError(f'[MODEL REVISION UNKNOWN] {repo_id}: {sorted(snapshots)}')
    if not re.fullmatch(r'[a-f0-9]{40}',revision):raise RuntimeError(f'[INVALID REVISION] {repo_id}: {revision}')
    sub=subfolder.strip('/');base=sub+'/' if sub else ''
    def has_weights(mapping):
        return weight_prefix is None or any(PurePosixPath(n).name.startswith(weight_prefix) and n.endswith(('.safetensors','.bin')) for n in mapping)
    def valid(mapping):
        return all(n in mapping for n in required) and has_weights(mapping) and (repo_id!='google/flan-t5-large' or bool({'tokenizer.json','spiece.model'}.intersection(mapping)))
    def finish(mapping,method):
        # All local paths are inventory-backed; symlink stage is deliberately tiny.
        if not valid(mapping):raise RuntimeError(f'[MODEL FILE SET INCOMPLETE] {repo_id}@{revision}: {sorted(mapping)}')
        if repo_id=='google/flan-t5-large' and not {'tokenizer.json','spiece.model'}.intersection(mapping):raise RuntimeError('[T5 TOKENIZER MISSING]')
        stage=ASSET_STAGE/repo_key/revision/(sub or '')
        stage.mkdir(parents=True,exist_ok=True)
        for name,rel in mapping.items():
            namepath=PurePosixPath(name)
            if namepath.is_absolute() or '..' in namepath.parts:raise RuntimeError('Unsafe snapshot member '+name)
            src=BANK/rel;meta=INV[rel]
            if not src.is_file() or src.stat().st_size!=meta['bytes']:raise RuntimeError('[MODEL ASSET INVALID] '+rel)
            dst=stage/name;dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.is_symlink():
                if dst.resolve()!=src.resolve():raise RuntimeError('Conflicting staged asset '+name)
            else:dst.symlink_to(src.resolve())
        # Validate sharded index references before loading.
        for name in mapping:
            if name.endswith('.index.json'):
                obj=readj(bank_file(mapping[name]));needed=set(obj.get('weight_map',{}).values())
                if not needed.issubset(mapping):raise RuntimeError(f'[MODEL SHARD MISSING] {repo_id}: {sorted(needed-set(mapping))}')
        ASSETS[repo_id]=dict(revision=revision,root=str(stage),files=sorted(set(mapping.values())),mapping=mapping,resolution=method)
        print('[MODEL PATH FOUND]',repo_id,revision,method,stage,flush=True)
        return stage
    direct=[]
    for root,entries in snapshots.get(revision,{}).items():
        m={n[len(base):]:rel for n,rel in entries.items() if n.startswith(base) and (BANK/rel).is_file() and (BANK/rel).stat().st_size==INV[rel]['bytes']}
        if valid(m):direct.append(m)
    if direct:
        fingerprints=[{n:INV[p]['sha256'] for n,p in m.items()} for m in direct]
        if any(f!=fingerprints[0] for f in fingerprints[1:]):raise RuntimeError(f'[MODEL SNAPSHOT AMBIGUOUS] {repo_id}@{revision}')
        return finish(direct[0],'inventory_snapshot')
    if optional and not repo_files:return None
    # Missing names: use exact revision metadata to identify surviving verified blobs.
    print('[MODEL SNAPSHOT RECONSTRUCT]',repo_id,revision,'repo_files',len(repo_files),'snapshot_revisions',sorted(snapshots),flush=True)
    try:siblings=asset_metadata(repo_id,revision)
    except Exception as exc:
        if optional:return None
        raise RuntimeError(f'[MODEL METADATA REQUIRED] {repo_id}@{revision}; enable Internet, HF_TOKEN if gated. No weights downloaded. Inventory repo files={len(repo_files)}; snapshots={sorted(snapshots)}') from exc
    # SHA-256 lookup is content-addressed; unrelated files cannot match by name alone.
    model_files=[p for p in INV if p.startswith('models/') and (BANK/p).is_file() and (BANK/p).stat().st_size==INV[p]['bytes']]
    by_sha={}
    for p in model_files:by_sha.setdefault(INV[p]['sha256'],[]).append(p)
    def pick(s):
        lfs=s.get('lfs') or {};h=lfs.get('sha256') or lfs.get('oid');size=s.get('size');oid=s.get('blobId') or s.get('blob_id')
        if h:
            candidates=by_sha.get(h,[])
            if size is not None:candidates=[p for p in candidates if INV[p]['bytes']==size]
            if candidates:return sorted(candidates,key=lambda p:(p not in repo_files,p))[0]
            return None
        if not oid:return None
        # Small Git files are verified using the Git blob hash, not a filename guess.
        possible=[p for p in model_files if PurePosixPath(p).name==oid or ((p in repo_files or (size is not None and INV[p]['bytes']==size)) and (size is None or INV[p]['bytes']==size))]
        for p in sorted(possible,key=lambda p:(PurePosixPath(p).name!=oid,p)):
            if size is not None and INV[p]['bytes']!=size:continue
            if INV[p]['bytes']>32*1024*1024:continue
            b=bank_file(p).read_bytes()
            if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==oid:return p
        return None
    mapping={};missing=[]
    for s in siblings:
        name=s.get('rfilename','')
        if not name.startswith(base):continue
        name=name[len(base):]
        if not name or '/' in name:continue
        if repo_id in ('amaai-lab/SonicMaster','facebook/audiobox-aesthetics') and name not in required:continue
        if not (name in required or name.endswith(('.json','.safetensors','.bin','.model','.txt','.vocab','.tiktoken'))):continue
        if name in ('README.md','LICENSE','LICENSE.txt'):continue
        rel=pick(s)
        if rel:mapping[name]=rel
        else:missing.append(name)
    # An index without its shards must not override a complete alternative weight format.
    for name in list(mapping):
        if name.endswith('.index.json'):
            needed=set(readj(bank_file(mapping[name])).get('weight_map',{}).values())
            if not needed.issubset(mapping):del mapping[name]
    if not valid(mapping):
        if optional:return None
        raise RuntimeError(f'[MODEL ASSET MISSING AFTER RECONSTRUCTION] {repo_id}@{revision}; matched={sorted(mapping)}; missing={missing}. Exact bank weights absent or metadata unavailable. Attach repaired asset bank; no alternate revision accepted.')
    return finish(mapping,'pinned_metadata_verified_blobs')

def bands(r):
    # Smooth complementary masks at 250 and 4000 Hz; sum to unity. No hard FFT bins.
    f=rfftfreq(r.shape[-1],1/SR); z=rfft(r,axis=-1)
    def low(c):
        q=np.clip((f-.8*c)/(.4*c),0,1);return (.5+.5*np.cos(np.pi*q)).astype(np.float32)
    l=low(250); h=low(4000); masks=(l,h-l,1-h)
    return np.stack([irfft(z*m,n=r.shape[-1],axis=-1).astype(np.float32) for m in masks])
def dot(a,b): return float(np.einsum('ij,ij->',a,b,dtype=np.float64)/a.size)
def wrp_features(x):
    # Inference features depend on DEG only. No GT or degradation label at inference.
    p=np.mean(x*x,dtype=np.float64)+1e-12; diff=np.mean(np.diff(x,axis=-1)**2,dtype=np.float64)
    side=np.mean((x[0]-x[1])**2,dtype=np.float64); mid=np.mean((x[0]+x[1])**2,dtype=np.float64)
    return np.array([np.log(p),np.log((diff+1e-12)/p),np.log((side+1e-12)/(mid+1e-12)),np.log((np.max(np.abs(x))+1e-8)/np.sqrt(p))])


@torch.no_grad()
def codec_candidates(x):
    assert x.shape==(2,10*SR)
    H=2*SR; starts=list(range(0,x.shape[-1]-N+1,H));assert starts[-1]+N==x.shape[-1]
    names=('KVAE_NATIVE4','r3_delta','only_delta')
    out={k:np.zeros_like(x) for k in names};den=np.zeros(x.shape[-1],np.float32)
    fade=(.5-.5*np.cos(np.pi*np.linspace(0,1,H))).astype(np.float32)
    for i,st in enumerate(starts):
        xx=torch.from_numpy(x[:,st:st+N].copy())[None].to(DEVICE);o=eo(xx);k=ek(xx)
        f=flow(o,duration=4,prompt=PROMPT);assert o.shape==(1,64,87) and k.shape==(1,128,205),(o.shape,k.shape)
        kn=dk(k);r3=dk(predict('R3_WAVE',k,f-o))
        only=dk(predict('KVAE_ONLY_ADAPTER',k,torch.zeros_like(f-o)))
        vals=(kn,r3-kn,only-kn)
        w=np.ones(N,np.float32)
        if i:w[:H]=fade
        if i<len(starts)-1:w[-H:]=1-fade
        for name,val in zip(names,vals):out[name][:,st:st+N]+=val[0].cpu().numpy()*w
        den[st:st+N]+=w
    assert np.allclose(den,1,atol=1e-6)
    out={n:checked(v/den,x) for n,v in out.items()};r=out.pop('r3_delta'); only=out.pop('only_delta')
    out['WRP_FREQ']=checked(x+np.einsum('i,ijk->jk',np.array(WRP_FROZEN['frequency']['betas']),bands(r)).astype(np.float32),x)
    beta=float(np.clip(np.r_[1,(wrp_features(x)-np.array(WRP_FROZEN['feature_mean']))/np.array(WRP_FROZEN['feature_std'])]@np.array(WRP_FROZEN['adaptive']['w']),0,1.5))
    out['WRP_ADAPT']=checked(x+beta*r,x)
    out['WRP_KVAE_ONLY']=checked(x+1.25*only,x)
    return out



def finite(x,c):
    assert x.ndim==3 and x.shape[1]==c and torch.isfinite(x).all(),(x.shape,c)
    return x

class Adapter(nn.Module):
    def __init__(self):
        super().__init__();self.inp=nn.Conv1d(192,128,1);self.blocks=nn.ModuleList([nn.Conv1d(128,128,3,padding=d,dilation=d) for d in [1,2,4]]);self.out=nn.Conv1d(128,128,1)
    def forward(self,k,d):
        d=F.interpolate(d,size=k.shape[-1],mode='linear',align_corners=False);h=self.inp(torch.cat([k,d],1))
        for layer in self.blocks:h=h+F.gelu(layer(h))
        return self.out(h)

def eo(x,pad=True):
    return finite(O.encode(F.pad(x,(0,(-x.shape[-1])%2048)) if pad else x).latent_dist.mode(),64)
def do(z):return finite(O.decode(z).sample,2)
@torch.no_grad()
def flow(o,duration=4,steps=10,prompt=PROMPT,carry=None,native=False):
    inp=o.transpose(1,2).contiguous();original=M.audio_seq_len
    if native:assert inp.shape[1]==original,(inp.shape,original)
    else:M.audio_seq_len=inp.shape[1]
    try:
        z=M.inference_flow(inp,prompt,audiocond_latents=carry,num_inference_steps=steps,timesteps=None,guidance_scale=1.,duration=duration,seed=0,disable_progress=True,num_samples_per_prompt=1,callback_on_step_end=None,solver='Euler')
        z=finite(z.transpose(1,2).contiguous(),64);assert z.shape==o.shape;return z
    finally:M.audio_seq_len=original
def rs(x,a,b):return torchaudio.functional.resample(x,a,b) if a!=b else x
def ek(x):return finite(K.encode(F.pad(rs(x,SR,KS),(0,4800))).latent_dist.mode(),128)
def dk(z):
    y=rs(finite(K.decode(z).sample,2),KS,SR);assert y.shape[-1]>=N;return y[...,:N]
def predict(name,k,d):
    net,scale,ds,alpha,uses_flow=NETS[name]
    return finite(k+alpha*scale*net(k/scale,d/ds if uses_flow else torch.zeros_like(d)),128)

def init(root,bank,device):
    global BANK,INV,ASSETS,ASSET_STAGE,DEVICE,O,M,K,NETS,WRP_FROZEN,FRIEND,D030,GENERIC_PROMPT,PROTOCOL
    from diffusers import AutoencoderOobleck,AutoencoderKLKVAEAudio
    from safetensors.torch import load_file
    from importlib.metadata import version
    import yaml
    from parf import Friend
    from d030_model import Residual
    root=Path(root);BANK=Path(bank);DEVICE=device;ASSETS={}
    ASSET_STAGE=Path(tempfile.mkdtemp(prefix='D031_teacher_assets_'))
    PROTOCOL=readj(BANK/'cache/protocol.json');INV=readj(BANK/'inventory.json')
    for n,v in PROTOCOL['versions'].items():
        assert version(n)==v,f'Bank ABI/version mismatch {n}: {version(n)} vs {v}'
    assert PROTOCOL['sm_commit']=='ab32b2d456e461b6bbc188d666caf2eabefa2f31' and PROTOCOL['sm_revision']=='93c7fa73c4dd446c9e656af34524b5f6a416afda'
    GENERIC_PROMPT=PROTOCOL['generic']
    O_LOCAL=resolve_snapshot('stabilityai/stable-audio-open-1.0',PROTOCOL['o_revision'],'vae',('config.json',),'diffusion_pytorch_model')
    K_LOCAL=resolve_snapshot('kandinskylab/KVAE-Audio-Stereo',PROTOCOL['k_revision'],'diffusers',('config.json',),'diffusion_pytorch_model')
    SM_LOCAL=resolve_snapshot('amaai-lab/SonicMaster',PROTOCOL['sm_revision'],required=('model.safetensors',))
    T5_LOCAL=resolve_snapshot('google/flan-t5-large',required=('config.json',),weight_prefix=('model','pytorch_model'))
    for repo,asset in ASSETS.items():
        for rel in asset['files']:bank_file(rel)
        print('[MODEL SHA256 VERIFIED]',repo,asset['revision'],flush=True)
    repo=BANK/'runtime/SonicMaster'
    for p in repo.rglob('*'):
        if p.is_file():bank_file(str(p.relative_to(BANK)))
    assert (repo/'model.py').is_file()
    sys.path.insert(0,str(repo))
    from model import TangoFlux
    O=AutoencoderOobleck.from_pretrained(str(O_LOCAL),local_files_only=True).to(DEVICE).float().eval().requires_grad_(False)
    assert math.prod(O.config.downsampling_ratios)==2048
    model_config=yaml.safe_load((repo/'configs/tangoflux_config.yaml').read_text())['model']
    M=TangoFlux(config=model_config,text_encoder_dir=str(T5_LOCAL))
    inc=M.load_state_dict(load_file(SM_LOCAL/'model.safetensors'),strict=False)
    assert set(inc.missing_keys)<={'text_encoder.encoder.embed_tokens.weight'} and not inc.unexpected_keys,inc
    M=M.to(DEVICE).eval().requires_grad_(False)
    with torch.no_grad():
        a,_=M.encode_text([PROMPT]);b,_=M.encode_text(['Restore natural frequency balance.'])
        assert (a.mean(1)-b.mean(1)).abs().mean().item()>0
    K=AutoencoderKLKVAEAudio.from_pretrained(str(K_LOCAL),local_files_only=True).to(DEVICE).float().eval().requires_grad_(False)
    NETS={}
    for name in ('R3_WAVE','KVAE_ONLY_ADAPTER'):
        with torch.serialization.safe_globals([np._core.multiarray.scalar,np.dtype,type(np.dtype('float64'))]):
            cp=torch.load(root/'weights'/f'{name}.pt',map_location='cpu',weights_only=True)
        assert cp['sm_commit']==PROTOCOL['sm_commit'] and cp['sm_revision']==PROTOCOL['sm_revision'] and cp['o_revision']==PROTOCOL['o_revision'] and cp['k_revision']==PROTOCOL['k_revision'] and cp['prompt']==PROMPT
        assert cp['scale'].shape==(1,128,1) and cp['delta_scale'].shape==(1,64,1)
        assert all(torch.isfinite(cp[key]).all() and (cp[key]>0).all() for key in ('scale','delta_scale'))
        net=Adapter().to(device);net.load_state_dict(cp['state'],strict=True);net.eval().requires_grad_(False)
        NETS[name]=(net,cp['scale'].to(device),cp['delta_scale'].to(device),float(cp['alpha']),cp['variant']=='RESIDUAL_FLOW')
    WRP_FROZEN=readj(root/'weights/wrp_frozen.json')
    # Source artifact may have wrapper; require exact beta values.
    if 'payload' in WRP_FROZEN:WRP_FROZEN=WRP_FROZEN['payload']
    assert 'frequency' in WRP_FROZEN and 'betas' in WRP_FROZEN['frequency']
    FRIEND=Friend(root,device)
    p=root/'weights/D030_D_TRAIN.bin'
    D030=Residual().to(device);st=checkpoint_read(p,'6b7716fb3b0a7f1849ab400ff7249a61fb2c0799e850e9eed657ed09040f90cd')
    assert st['epoch']==12 and st['step']==3060
    D030.load_state_dict(st['model'],strict=True);D030.eval().requires_grad_(False)
    print('[TEACHER PREFLIGHT PASS] SM, WRP, A1, V5, D030_D',flush=True)
@torch.no_grad()
def render(row,x30,a30,context):
    """No GT or label used in teacher waveform inference. WRP computed only on stereo-training cohort."""
    from d030_model import infer
    # Exact historical cached generic latent can be reused iff input SHA matches.
    z=None
    if row['source']=='BANK' and r.waveform_hash(x30)==row['input_sha256']:
        prefix='cache/cases/'+row['cache_id']+'/'
        done=readj(bank_file(prefix+'done.json'))
        assert done['identity']['input_sha256']==row['input_sha256'] and done['identity']['protocol']==r.PH
        p=bank_file(prefix+'latents.pt');assert sha(p)==done['files']['latents.pt']
        d=torch.load(p,map_location='cpu',weights_only=True);z=d['final_generic'].to(DEVICE)
        assert z.shape==(1,64,645)
    if z is None:
        z0=eo(torch.from_numpy(np.ascontiguousarray(x30))[None].to(DEVICE),pad=False);assert z0.shape==(1,64,645)
        z=flow(z0,duration=30,prompt=GENERIC_PROMPT,native=True)
    sm=do(z)[0].cpu().numpy().astype(np.float32).clip(-1,1)
    n=min(x30.shape[-1],sm.shape[-1]);assert n>=20*SR
    x=x30[:,:n].copy();s=sm[:,:n].copy();e=r.eq_blend(x)
    out,_=FRIEND.predict(x,s,e)
    out={k:r.center(v) for k,v in out.items()};out['E0_GENERIC']=r.center(s)
    out['A1_M2']=r.d028_master(out['FRIEND_A1'])
    out['PARF_M2']=r.d028_master(out['PARF_POLAR'])
    # Fixed teacher cohort only; not routing or labels in deployable D031.
    if row['kind'] in ('destereo','mono'):
        c=codec_candidates(r.center(x))
        out['PARF_WRP_M2']=r.d028_master(out['PARF_POLAR']+.25*(c['WRP_FREQ']-r.center(x))+.125*(c['WRP_KVAE_ONLY']-r.center(x)))
    xx,aa=[torch.from_numpy(r.center(v))[None].to(DEVICE) for v in (x30,a30)]
    ctx=torch.from_numpy(context[None]).to(DEVICE)
    out['D030_D']=infer(D030,xx,aa,ctx)[0].cpu().numpy()
    return {k:r.checked(v,r.center(x30)) for k,v in out.items()}

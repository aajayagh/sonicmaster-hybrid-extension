"""Resolve exact codec revisions from the historical Bank before opening any R64 WAV."""
import os,re,json,hashlib,shutil
from pathlib import Path
from common import sha,read_json,write_json
from store import ensure
from data_contract import load_bank
HERE=Path(__file__).parent
REPOS={'OOBLECK':('stabilityai/stable-audio-open-1.0','o_revision','vae',64,44100,2048),'KVAE':('kandinskylab/KVAE-Audio-Stereo','k_revision','diffusers',128,48000,960)}
O_HASH={'config.json':'858b6cce27aa1b2d1e8d331734d2d9690d9ea1dad2fb1e6bd23ee67a61058ad9','diffusion_pytorch_model.safetensors':'2131cdb52020b2473707465449d8bdb4f6cca61c93150a947baca02bc58ffd7b'}
def prepare(cfg):
    if cfg['MODE']=='SYNTHETIC':return {k:dict(synthetic=True,channels=(8 if k=='OOBLECK' else 12),sr=8000,hop=(80 if k=='OOBLECK' else 40)) for k in REPOS if k in cfg.get('CODECS_REQUIRED',REPOS)}
    from huggingface_hub import HfApi,hf_hub_download
    bank=load_bank(cfg['INPUT_ROOT'],cfg.get('BANK_OVERRIDE',''));contract=read_json(HERE/'asset_contract.json')
    ensure(bank.ph==contract['bank'] and bank.complete['inventory_sha256']==contract['bank_inventory_sha'],'Wrong ResearchBank identity')
    token=os.getenv('HF_TOKEN')
    if not token:
        try:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret('HF_TOKEN')
        except Exception:pass
    api=HfApi(token=token);out={};relocations=read_json(bank.bank_file('reports/ModelAssetRelocations.json')) if 'reports/ModelAssetRelocations.json' in bank.inventory else {}
    for codec,(repo,key,sub,ch,sr,hop) in REPOS.items():
        if codec not in cfg.get('CODECS_REQUIRED',REPOS):continue
        rev=bank.protocol.get(key);ensure(isinstance(rev,str) and re.fullmatch('[a-f0-9]{40}',rev),f'Bank missing pinned {key}; do not use main')
        if codec=='OOBLECK':ensure(rev=='f21265c1e2710b3bd2386596943f0007f55f802e','Oobleck historical revision mismatch')
        # Only exact revision, exact names, safetensors. No latest-revision fallback.
        prefix='models--'+repo.replace('/','--');names=['config.json','diffusion_pytorch_model.safetensors'];metadata=None
        view=Path(cfg['WORK_ROOT'])/'verified_codecs'/codec/rev;view.mkdir(parents=True,exist_ok=True);entries={};sources={}
        for name in names:
            remote=sub+'/'+name;expected=O_HASH.get(name) if codec=='OOBLECK' else None
            matches=[]
            for rel,info in bank.inventory.items():
                if prefix not in Path(rel).parts:continue
                if (rel.endswith('/snapshots/'+rev+'/'+remote) or (expected and info.get('sha256')==expected)) and (bank.root/rel).is_file():matches.append(rel)
            # Recover exact blob identity using official metadata only if necessary.
            if not matches:
                if metadata is None:
                    metadata=api.model_info(repo,revision=rev,files_metadata=True,timeout=30);ensure(metadata.sha==rev,'HF revision mismatch')
                sib=next((s for s in metadata.siblings if s.rfilename==remote),None);ensure(sib is not None,'Missing official '+repo+'/'+remote)
                lfs=getattr(sib,'lfs',None);lfs_sha=lfs.get('sha256') if isinstance(lfs,dict) else getattr(lfs,'sha256',None);oid=lfs_sha or getattr(sib,'blob_id',None)
                ensure(oid is not None,'Missing HF blob identity '+remote)
                if lfs_sha:
                    ensure(expected is None or expected==lfs_sha,'Official weight checksum mismatch');expected=lfs_sha
                for rel,info in bank.inventory.items():
                    if prefix in Path(rel).parts and (rel.endswith('/blobs/'+oid) or (expected and info.get('sha256')==expected)) and (bank.root/rel).is_file():matches.append(rel)
                for orig,v in relocations.items():
                    if prefix in Path(orig).parts and orig.endswith('/blobs/'+oid) and v.get('path') in bank.inventory and (bank.root/v['path']).is_file():matches.append(v['path'])
            if matches:
                hashes={bank.inventory[r]['sha256'] for r in matches};ensure(len(hashes)==1,'Ambiguous Bank assets '+remote);h=next(iter(hashes));ensure(expected is None or h==expected,'Bank checksum mismatch '+remote)
                src=bank.bank_file(sorted(matches)[0]);source='verified_bank'
            else:
                ensure(cfg.get('ALLOW_PINNED_CODEC_DOWNLOAD',True),'Missing verified codec asset '+remote)
                src=Path(hf_hub_download(repo,remote,revision=rev,token=token));h=sha(src);ensure(expected is None or h==expected,'Downloaded file SHA mismatch')
                if not lfs_sha:
                    raw=src.read_bytes();ensure(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==oid,'Git blob identity mismatch')
                # If original protocol contains the blob, compare exact historical SHA as well.
                historical={v for k,v in bank.protocol.get('model_assets',{}).items() if prefix in Path(k).parts and k.endswith('/blobs/'+oid)}
                ensure(not historical or historical=={h},'Historical protocol asset mismatch');source='pinned_official_download'
            dst=view/name
            if dst.exists() or dst.is_symlink():
                ensure(dst.is_file() and sha(dst)==h,'Existing local codec view mismatch '+str(dst))
            else:dst.symlink_to(Path(src).resolve())
            ensure(sha(dst)==h,'Local asset checksum mismatch');entries[name]=h;sources[name]=source
        out[codec]=dict(repo=repo,revision=rev,channels=ch,sr=sr,hop=hop,path=str(view),sha256=entries,sources=sources,bank=bank.ph)
        print('[ASSET VERIFIED]',codec,rev,sources,flush=True)
    return out

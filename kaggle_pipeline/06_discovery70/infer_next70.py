"""Kaggle inference + upstream scoring, continuing the verified pilot."""
import os,json,csv,hashlib,time,sys,subprocess,urllib.request
from pathlib import Path
OUT=Path('/kaggle/working/next70');OUT.mkdir(parents=True,exist_ok=True)
def save(name,obj):
    p=OUT/name;t=p.with_suffix(p.suffix+'.part');t.write_text(json.dumps(obj,indent=2));os.replace(t,p)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def main():
    matches=list(Path('/kaggle/input').rglob('stage_next/status.json'))
    assert len(matches)==1, 'Expected exactly one committed staging input'
    stage=matches[0].parent
    status=json.loads(matches[0].read_text());assert status['status']=='complete' and status['samples']==70
    records=list(csv.DictReader((stage/'manifest.csv').open()))
    assert len(records)==70 and len({r['sample_id'] for r in records})==70
    for r in records:assert r['analysis_partition']=='discovery' and r['split']=='test'
    for a in json.loads((stage/'audio_provenance.json').read_text()):
        assert sha(stage/'audio'/f"{a['sample_id']}_{a['branch']}.wav")==a['wav_sha256']
    vae_rev='f21265c1e2710b3bd2386596943f0007f55f802e'
    vaes=list(Path('/kaggle/input').rglob('diffusion_pytorch_model.safetensors'))
    assert len(vaes)==1,'Expected private VAE input'
    vae_dir=vaes[0].parent
    provenance=json.loads((vae_dir/'provenance.json').read_text())
    assert provenance['revision']==vae_rev
    for a in provenance['assets']:assert sha(vae_dir/a['file'])==a['sha256']
    config_bytes=(vae_dir/'config.json').read_bytes()
    save('preflight.json',{'status':'ready','audio_verified':140,'vae_config_sha256':hashlib.sha256(config_bytes).hexdigest()})
    if PREFLIGHT_ONLY:
        print('PREFLIGHT READY',flush=True);return
    import torch
    assert torch.cuda.is_available(),'GPU required after successful CPU preflight'
    subprocess.run([sys.executable,'-m','pip','install','-q','diffusers==0.35.1','transformers==4.57.1','accelerate==1.11.0','torchlibrosa==0.1.0','sentencepiece','datasets','safetensors','librosa==0.11.0','scikit-image==0.25.2'],check=True)
    from huggingface_hub import hf_hub_download,snapshot_download
    import soundfile as sf,numpy as np,yaml
    from safetensors.torch import load_file
    from diffusers import AutoencoderOobleck
    repo=Path('/tmp/SonicMaster');commit='ab32b2d456e461b6bbc188d666caf2eabefa2f31'
    if not repo.exists():subprocess.run(['git','clone','https://github.com/AMAAI-Lab/SonicMaster.git',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'checkout',commit],check=True)
    assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()==commit
    text_rev='0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a'
    text_dir=snapshot_download('google/flan-t5-large',revision=text_rev,allow_patterns=['*.json','*.model','*.safetensors','pytorch_model.bin'])
    sys.path.insert(0,str(repo));from model import TangoFlux
    cfg=yaml.safe_load((repo/'configs/tangoflux_config.yaml').read_text())
    model=TangoFlux(cfg['model'],text_encoder_dir=text_dir)
    weights=Path(hf_hub_download('amaai-lab/SonicMaster','model.safetensors',revision='93c7fa73c4dd446c9e656af34524b5f6a416afda'))
    state=load_file(str(weights));res=model.load_state_dict(state,strict=False)
    assert set(res.missing_keys)<= {'text_encoder.encoder.embed_tokens.weight'} and not res.unexpected_keys
    assert model.text_encoder.shared.weight.data_ptr()==model.text_encoder.encoder.embed_tokens.weight.data_ptr()
    del state
    model=model.to('cuda').eval()
    vae=AutoencoderOobleck.from_pretrained(str(vae_dir),local_files_only=True).to('cuda').eval()
    torch.backends.cuda.matmul.allow_tf32=True;torch.backends.cudnn.allow_tf32=True
    import importlib.metadata
    save('run_lock.json',dict(code_commit=commit,weights_sha256=sha(weights),vae_revision=vae_rev,text_revision=text_rev,seed=0,solver='Euler',steps=10,guidance=1,precision='float32',vae_mode='mode',output_subtype='PCM_16',torch=torch.__version__,packages={n:importlib.metadata.version(n) for n in ['diffusers','transformers','librosa','soundfile','scikit-image']},gpu=torch.cuda.get_device_name(0)))
    audio=OUT/'audio';audio.mkdir(exist_ok=True)
    completion=[]
    for i,r in enumerate(records):
        sid=r['sample_id'];start=time.monotonic();done=audio/f'{sid}.done.json'
        if done.exists():
            old=json.loads(done.read_text())
            if all(sha(audio/n)==h for n,h in old['hashes'].items()):completion.append(old);continue
        y,sr=sf.read(stage/'audio'/f'{sid}_input.wav');assert sr==44100
        x=torch.tensor(y.T,dtype=torch.float32,device='cuda').unsqueeze(0)
        with torch.no_grad():
            z=vae.encode(x).latent_dist.mode()
            v=vae.decode(z).sample.cpu().clamp(-1,1).squeeze(0).numpy().T
            z_out=model.inference_flow(z.transpose(1,2),r['prompt'],audiocond_latents=None,num_inference_steps=10,timesteps=None,guidance_scale=1.0,duration=30,seed=0,disable_progress=True,num_samples_per_prompt=1,callback_on_step_end=None,solver='Euler')
            sm=vae.decode(z_out.transpose(2,1)).sample.cpu().clamp(-1,1).squeeze(0).numpy().T
        for branch,data in [('vae',v),('sonicmaster',sm)]:
            p=audio/f'{sid}_{branch}.wav';part=p.with_suffix('.part');sf.write(part,data,44100,format='WAV',subtype='PCM_16');os.replace(part,p)
        import shutil
        for branch in ['clean','input']:shutil.copyfile(stage/'audio'/f'{sid}_{branch}.wav',audio/f'{sid}_{branch}.wav')
        item=dict(sample_id=sid,seconds=time.monotonic()-start,hashes={f'{sid}_{b}.wav':sha(audio/f'{sid}_{b}.wav') for b in ['clean','input','vae','sonicmaster']})
        done.write_text(json.dumps(item));completion.append(item);save('progress.json',completion)
        print(f'INFER {i+1}/70 {sid} {item["seconds"]:.1f}s',flush=True)
    assert len(completion)==70
    save('inference_status.json',{'status':'complete','samples':70,'sources':10})
    # Bundle contains unchanged metric functions + generic wrapper from audit v2.
    import base64,zlib
    for name,content in json.loads(zlib.decompress(base64.b64decode(SCORER_BUNDLE))).items():(OUT/name).write_text(content)
    manifest_dir=OUT/'data/manifests';manifest_dir.mkdir(parents=True,exist_ok=True)
    for name in ['pilot_manifest.csv','test_manifest.csv']:shutil.copyfile(stage/'manifest.csv',manifest_dir/name)
    os.environ.update(SONIC_ROOT=str(OUT),SONIC_WAV_DIR=str(audio),SONIC_AUDIT_OUT=str(OUT/'scores'))
    subprocess.run([sys.executable,str(OUT/'run_audit.py')],check=True)
    print('COMPLETE: 70 inference outputs and upstream scores',flush=True)
if __name__=='__main__':main()

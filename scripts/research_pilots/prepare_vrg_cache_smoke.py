"""Prepare the independent smoke cache; see AMENDMENT_01_CACHE_SCHEDULING.md."""
from pathlib import Path
import json,hashlib,ast
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';J=R/'artifacts/09_join_pilot'
src=json.loads((J/'payload.json').read_text())['text']
src=src[:src.index('    import math\n')]
src=src.replace('/kaggle/working/join_smoke','/kaggle/working/vrg_cache_smoke').replace('JOIN_ENV_READY','VRG_ENV_READY')
src=src.replace("output_subtype='PCM_16'","output_subtype='PCM_16',float_cache='preclamp_float32',support='common_prefix_fixed_all_branches'")
# Remove the unused full-song source list inherited from the setup template.
lines=src.splitlines(True)
for node in reversed(ast.parse(src).body):
    if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='RECORDS':
        del lines[node.lineno-1:node.end_lineno]
src=''.join(lines)
deadline="""
import signal
os.environ.setdefault('VRG_SCRIPT_STARTED',str(time.time()))
def wall_timeout(signum,frame):
    raise TimeoutError('VRG smoke one-hour script wall-clock budget exceeded')
remaining=int(3600-(time.time()-float(os.environ['VRG_SCRIPT_STARTED'])))
assert remaining>0,'VRG script wall-clock budget exhausted'
signal.signal(signal.SIGALRM,wall_timeout)
signal.alarm(remaining)
"""
src=src.replace('from pathlib import Path\n','from pathlib import Path\n'+deadline)
cache_body="""
    import shutil
    stagefiles=list(Path('/kaggle/input').rglob('vrg_stage/status.json'))
    assert len(stagefiles)==1
    stage=stagefiles[0].parent
    assert json.loads(stagefiles[0].read_text())['samples']==28
    records=json.loads((stage/'manifest.json').read_text())
    assert len(records)==28 and len({r['source_id'] for r in records})==4
    assert all(r['split']=='val' and r['smoke'] for r in records)
    for asset in json.loads((stage/'audio_provenance.json').read_text()):
        assert sha(stage/'audio'/f"{asset['sample_id']}_{asset['branch']}.wav")==asset['wav_sha256']
    torch.set_num_threads(2)
    audio=OUT/'audio';audio.mkdir(exist_ok=True)
    cache=OUT/'float_cache';cache.mkdir(exist_ok=True)
    save('manifest.json',records)
    start_job=time.monotonic();receipts=[]
    for i,rec in enumerate(records):
        assert time.monotonic()-start_job<3600,'VRG smoke one-hour cap'
        sid=rec['id'];tick=time.monotonic()
        done=cache/f'{sid}.done.json'
        if done.exists():
            old=json.loads(done.read_text())
            if sha(cache/f'{sid}.npz')==old['float_cache_sha256'] and all(sha(audio/f'{sid}_{b}.wav')==h for b,h in old['wav_hashes'].items()):
                receipts.append(old)
                continue
        clean,sr=sf.read(stage/'audio'/f'{sid}_clean.wav',always_2d=True)
        inp,rate=sf.read(stage/'audio'/f'{sid}_input.wav',always_2d=True)
        assert rate==sr==44100 and inp.shape[1]==clean.shape[1]==2
        x=torch.tensor(inp.T,dtype=torch.float32,device='cuda').unsqueeze(0)
        with torch.no_grad():
            z=vae.encode(x).latent_dist.mode()
            v=vae.decode(z).sample.cpu().squeeze(0).numpy().T
            result=model.inference_flow(z.transpose(1,2),rec['prompt'],audiocond_latents=None,num_inference_steps=10,timesteps=None,guidance_scale=1.0,duration=30,seed=0,disable_progress=True,num_samples_per_prompt=1,callback_on_step_end=None,solver='Euler')
            s=vae.decode(result.transpose(2,1)).sample.cpu().squeeze(0).numpy().T
        n=min(len(inp),len(clean),len(v),len(s))
        np.savez_compressed(cache/f'{sid}.npz',input=inp[:n].astype('float32'),clean=clean[:n].astype('float32'),vae=v[:n].astype('float32'),sonicmaster=s[:n].astype('float32'))
        for branch,y in [('vae',v),('sonicmaster',s)]:
            sf.write(audio/f'{sid}_{branch}.wav',np.clip(y,-1,1),sr,subtype='PCM_16')
        for branch in ['clean','input']:shutil.copyfile(stage/'audio'/f'{sid}_{branch}.wav',audio/f'{sid}_{branch}.wav')
        receipt=dict(sample_id=sid,source_id=rec['source_id'],seconds=time.monotonic()-tick,frames=dict(input=len(inp),clean=len(clean),vae=len(v),sonicmaster=len(s),common=n),raw_peak=dict(vae=float(abs(v).max()),sonicmaster=float(abs(s).max())),float_cache_sha256=sha(cache/f'{sid}.npz'),wav_hashes={b:sha(audio/f'{sid}_{b}.wav') for b in ['input','clean','vae','sonicmaster']})
        receipts.append(receipt);save('receipts.json',receipts)
        save(f'float_cache/{sid}.done.json',receipt)
        print('VRG CACHE',i+1,len(records),sid,flush=True)
    save('status.json',dict(status='complete',samples=28,sources=4,stage='float_cache_only',candidate_scoring='not_run',alignment='pending_local_audit'))

if __name__=='__main__':main()
"""
# Validate staging before loading models, and pin its exact manifest bytes.
preflight,body=cache_body.split('    torch.set_num_threads(2)\n',1)
manifest_hash=hashlib.sha256((O/'download_smoke/vrg_stage/manifest.json').read_bytes()).hexdigest()
preflight+=f"    assert sha(stage/'manifest.json')=={manifest_hash!r},'Staged manifest differs from locked smoke'\n"
src=src.replace('def main():\n','def main():\n'+preflight).replace("'audio_verified':0","'audio_verified':56")
src+='    torch.set_num_threads(2)\n'+body
compile(src,'vrg_cache_smoke.py','exec')
(O/'vrg_cache_smoke.py').write_text(src,encoding='utf-8')
payload=json.loads((J/'payload.json').read_text());payload.update(slug='aajayagh/sonicmaster-vrg-cache-smoke',newTitle='SonicMaster VRG Cache Smoke',text=src,kernelDataSources=['aajayagh/sonicmaster-vrg-stage-smoke'])
(O/'cache_smoke_payload.json').write_text(json.dumps(payload),encoding='utf-8')
print('Prepared VRG smoke cache script; NOT submitted; SHA256',hashlib.sha256(src.encode()).hexdigest())

"""Freeze level-matched exports before any new quality prediction."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import io,json,hashlib,subprocess,shutil,re,importlib.metadata
import numpy as np,soundfile as sf,pyloudnorm as pyln
from vrg_followup_recipe import original,controlled,sha_bytes,SR
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def main():
    if (O/'level_lock.json').exists():print('LEVEL LOCK EXISTS; NOT REPLACING');return
    recdir=O/'level_receipts';recdir.mkdir(exist_ok=True)
    meter=pyln.Meter(SR);A=V/'confirmation_analysis';index=read(A/'cache_index.json')
    lock=read(V/'confirmation_cache/confirmation_lock.json');listen=set(lock['listening_sample_ids'])
    scores={(r['sample_id'],r['branch']):r for r in read(A/'scores.json') if r['branch'] in ['sonicmaster','blend']}
    ffmpeg=shutil.which('ffmpeg');assert ffmpeg
    recipe_sha=sha(S/'vrg_followup_recipe.py');items={}
    for number,sid in enumerate(sorted(index),1):
        item=index[sid];p=recdir/(sid+'.json')
        if p.exists():
            rec=read(p);assert rec['recipe_sha256']==recipe_sha and rec['float_sha256']==item['float_sha256'];items[sid]=rec;continue
        cp=Path(item['cache_path']);assert sha(cp)==item['float_sha256']
        with np.load(cp) as z:
            details={}
            for b in ['sonicmaster','blend']:
                old,y=original(z,b);assert sha_bytes(old)==scores[(sid,b)]['pcm_sha256']
                l=float(meter.integrated_loudness(y));peak=float(np.max(np.abs(y)))
                assert np.isfinite(l) and peak>0
                details[b]=dict(original_pcm_sha256=sha_bytes(old),original_lufs=l,original_peak=peak)
            target=min([-18.]+[d['original_lufs']+20*np.log10(.95/d['original_peak']) for d in details.values()])
            for b,d in details.items():
                gain=float(10**((target-d['original_lufs'])/20));old,pcm=controlled(z,b,gain)
                exported,sr=sf.read(io.BytesIO(pcm),always_2d=True);measured=float(meter.integrated_loudness(exported))
                assert abs(measured-target)<.02 and sr==SR and len(exported)==scores[(sid,b)]['common_frames']
                d.update(gain=gain,pcm_sha256=sha_bytes(pcm),pcm_lufs=measured,pcm_peak=float(np.max(np.abs(exported))))
                if sid in listen:
                    dest=O/'level_crosscheck.wav';dest.write_bytes(pcm)
                    run=subprocess.run([ffmpeg,'-hide_banner','-nostats','-i',str(dest),'-af','ebur128=peak=true:framelog=verbose','-f','null','NUL'],capture_output=True,text=True,check=True)
                    tail=run.stderr[run.stderr.rfind('Summary:'):]
                    d['ffmpeg_lufs']=float(re.search(r'I:\s+([-+\d.]+) LUFS',tail).group(1))
                    (recdir/(sid+'_'+b+'_ebu.log')).write_text(tail,encoding='utf-8')
            assert abs(details['sonicmaster']['pcm_lufs']-details['blend']['pcm_lufs'])<.02
            if sid in listen:assert abs(details['sonicmaster']['ffmpeg_lufs']-details['blend']['ffmpeg_lufs'])<=.11
        rec=dict(source_id=item['source_id'],float_sha256=item['float_sha256'],frames=scores[(sid,'sonicmaster')]['common_frames'],
                 target_lufs=float(target),target_lowered_for_peak=bool(target<-18-1e-9),branches=details,recipe_sha256=recipe_sha)
        save(p,rec);items[sid]=rec
        if number%10==0:print('LEVEL EXPORT',number,'/140',flush=True)
    assert len(items)==140
    result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),status='exports_verified_before_PQ',
        protocol_sha256=sha(O/'PROTOCOL.md'),recipe_sha256=recipe_sha,preparation_code_sha256=sha(Path(__file__)),
        confirmation_result_sha256=sha(A/'confirmation_result.json'),original_pq_verification_sha256=sha(A/'pq_verification.json'),
        samples=items,branches=['sonicmaster','blend'],versions={k:importlib.metadata.version(k) for k in ['numpy','soundfile','pyloudnorm']},
        peak_lowered_samples=sum(r['target_lowered_for_peak'] for r in items.values()),max_pair_loudness_difference=max(abs(r['branches']['sonicmaster']['pcm_lufs']-r['branches']['blend']['pcm_lufs']) for r in items.values()),
        ffmpeg_crosschecked_samples=sorted(listen),retuning=False)
    save(O/'level_lock.json',result)
    print('LEVEL LOCKED',len(items),'max difference',result['max_pair_loudness_difference'],'LU',flush=True)
if __name__=='__main__':main()

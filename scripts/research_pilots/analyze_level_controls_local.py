"""Measure exported control streams and freeze PCM hashes independently of Kaggle PQ."""
from pathlib import Path
import json,hashlib,subprocess,re,shutil,io
import numpy as np,soundfile as sf,pyloudnorm as pyln
from level_control_recipe import iter_controls,pcm_window,SR
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/11_level_export_controls'
lock=json.loads((O/'gain_lock.json').read_text());A=O/'analysis';A.mkdir(exist_ok=True);E=A/'ebu_receipts';E.mkdir(exist_ok=True);T=O/'scratch';T.mkdir(exist_ok=True)
ffmpeg=shutil.which('ffmpeg');assert ffmpeg
version=subprocess.check_output([ffmpeg,'-version'],text=True).splitlines()[0]
meter=pyln.Meter(SR);rows=[];window_hashes=[]
for sid in sorted(lock['gains']):
    audio={}
    for rec in [r for r in lock['source_receipts'] if r['source_id']==sid]:
        p=Path(rec['source_path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
        y,sr=sf.read(p,always_2d=True);assert sr==SR and len(y)==rec['frames'];audio[rec['branch']]=y
    for arm,y in iter_controls(sid,audio,lock['gains']):
        receipt=E/f'{sid}_{arm}.json'
        wh=[]
        for st in range(0,len(y),30*SR):
            raw=y[st:st+30*SR];pcm=pcm_window(raw)
            wh.append(dict(source_id=sid,arm=arm,start_seconds=st/SR,valid_seconds=len(raw)/SR,pcm_window_sha256=hashlib.sha256(pcm).hexdigest()))
        window_hashes+=wh
        if receipt.exists():rows.append(json.loads(receipt.read_text()));continue
        p=T/'current_stream.wav';sf.write(p,y,SR,subtype='PCM_16')
        exported,rate=sf.read(p,always_2d=True);assert rate==SR and exported.shape==y.shape
        measured=float(meter.integrated_loudness(exported))
        run=subprocess.run([ffmpeg,'-hide_banner','-nostats','-i',str(p),'-af','ebur128=peak=true:framelog=verbose','-f','null','NUL'],capture_output=True,text=True,check=True)
        tail=run.stderr[run.stderr.rfind('Summary:'):]
        def parse(pattern):return float(re.search(pattern,tail).group(1))
        target_arm=arm.endswith('_target')
        row=dict(source_id=sid,arm=arm,frames=len(y),source_peak=float(abs(y).max()),pcm_peak=float(abs(exported).max()),pcm_lufs=measured,ffmpeg_lufs=parse(r'I:\s+([-+\d.]+) LUFS'),lra_lu=parse(r'LRA:\s+([-+\d.]+) LU'),true_peak_dbtp=parse(r'Peak:\s+([-+\d.]+) dBFS'),target_error_lu=measured+18 if target_arm else None,full_pcm_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),ffmpeg=version,window_count=len(wh))
        assert np.isfinite(measured) and row['source_peak']<=.980001
        if target_arm:assert abs(row['target_error_lu'])<.02,'Target not reached; report and investigate'
        receipt.write_text(json.dumps(row,indent=2));(E/f'{sid}_{arm}.log').write_text(tail);rows.append(row)
        print('MEASURED',sid,arm,measured,flush=True)
    (A/'measurements_progress.json').write_text(json.dumps(rows,indent=2))
assert len(rows)==96 and len(window_hashes)==816
(A/'local_measurements.json').write_text(json.dumps(rows,indent=2))
(A/'local_window_hashes.json').write_text(json.dumps(window_hashes,indent=2))
print('LOCAL CONTROLS COMPLETE',len(rows),len(window_hashes),flush=True)

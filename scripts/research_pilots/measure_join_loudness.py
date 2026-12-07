"""FFmpeg EBU R128 whole-file loudness, LRA and true-peak on original-level streams."""
from pathlib import Path
import subprocess,json,re,shutil
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';A=O/'analysis_full12';D=O/'combined12/join_smoke';F=A/'ebu_receipts';F.mkdir(exist_ok=True)
exe=shutil.which('ffmpeg');assert exe
version=subprocess.check_output([exe,'-version'],text=True).splitlines()[0]
records=json.loads((O/'manifest.json').read_text());rows=[]
for rec in records:
 sid=rec['source_id']
 for branch,shift in [('clean',None),('input',None),('vae',0),('sonicmaster',0),('vae',5),('sonicmaster',5)]:
  p=D/'audio'/f'{sid}_{branch}.wav' if shift is None else A/f'{sid}_shift{shift}_{branch}_anchored.wav'
  assert p.exists(),str(p)
  out=F/f'{sid}_{branch}_{shift}.json'
  if out.exists():rows.append(json.loads(out.read_text()));continue
  run=subprocess.run([exe,'-hide_banner','-nostats','-i',str(p),'-af','ebur128=peak=true:framelog=verbose','-f','null','NUL'],capture_output=True,text=True,check=True)
  log=run.stderr;last=log[log.rfind('Summary:'):]
  def parse(pattern):return float(re.search(pattern,last).group(1))
  row=dict(source_id=sid,branch=branch,shift=shift,integrated_lufs=parse(r'I:\s+([-+\d.]+) LUFS'),loudness_range_lu=parse(r'LRA:\s+([-+\d.]+) LU'),true_peak_dbtp=parse(r'Peak:\s+([-+\d.]+) dBFS'),format='original PCM16 reference/input or FLOAT anchored model output; no per-file normalization',ffmpeg=version)
  out.write_text(json.dumps(row,indent=2));(F/f'{sid}_{branch}_{shift}.log').write_text(last);rows.append(row);print('EBU',sid,branch,shift,flush=True)
(A/'whole_song_loudness.json').write_text(json.dumps(rows,indent=2));print('EBU COMPLETE',len(rows),flush=True)

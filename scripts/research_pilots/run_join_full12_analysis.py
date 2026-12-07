from pathlib import Path
import os,sys,subprocess,json,time
R=Path(r'D:\SonicMaster_Reproducing');S=R/'scripts/research_pilots';O=R/'artifacts/09_join_pilot';A=O/'analysis_full12';A.mkdir(exist_ok=True)
assert (O/'download_remaining10/download_receipt.json').exists(),'Wait for full download'
subprocess.run([sys.executable,str(S/'prepare_join_full12.py')],check=True)
env=dict(os.environ,SONIC_JOIN_DATA=str(O/'combined12/join_smoke'),SONIC_JOIN_ANALYSIS=str(A),SONIC_JOIN_LISTEN=str(O/'listening_full12'),PYTHONUTF8='1')
stages=[('audit_join_timeline.py','timeline_audit.json'),('analyze_join_smoke.py','summary.json'),('score_join_matched.py','matched_summary.json'),('diagnose_overlap_energy.py','overlap_energy_summary.json')]
for script,artifact in stages:
 marker=A/(script+'.complete.json')
 if marker.exists():continue
 print('START',script,flush=True);tick=time.monotonic()
 with (A/(script+'.log')).open('w',encoding='utf-8') as log:subprocess.run([sys.executable,str(S/script)],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 assert (A/artifact).exists();marker.write_text(json.dumps(dict(seconds=time.monotonic()-tick)))
 print('DONE',script,flush=True)
subprocess.run([sys.executable,str(S/'summarize_join_full12.py')],env=env,check=True)
print('FULL12 PRIMARY ANALYSIS COMPLETE; secondary endpoints remain',flush=True)

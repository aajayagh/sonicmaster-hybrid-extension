from pathlib import Path
import json,ast,hashlib,datetime
import requests,soundfile as sf
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot'
records=json.loads((O/'manifest.json').read_text());remaining=records[2:]
timings=json.loads((O/'download/join_smoke/timings.json').read_text())
rtf=sum(t['seconds'] for t in timings)/sum(t['input_duration'] for t in timings)
durations=[dict(source_id=r['source_id'],seconds=sf.info(R/'SonicMaster'/r['repo_path']).duration) for r in remaining]
auth={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
r=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=auth,timeout=30);r.raise_for_status();quota=r.json();g=quota['gpuQuota'];left=g['totalTimeAllowed']['seconds']-g['timeUsed']['seconds']-g['timeReserved']['seconds']
estimate=1.3*rtf*2*sum(d['seconds'] for d in durations)+600
budget=dict(recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),remaining_sources=durations,measured_schedule_rtf=rtf,estimate_seconds_including_1_3_factor_and_600s_setup=estimate,available_gpu_seconds=left,max_campaign_seconds=.7*left,quota=quota,hard_job_cap_seconds=7200)
assert estimate<.7*left and estimate<7200
(O/'batch_budget.json').write_text(json.dumps(budget,indent=2))
payload=json.loads((O/'payload.json').read_text());src=payload['text'];lines=src.splitlines(True)
node=next(n for n in ast.parse(src).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='RECORDS' for t in n.targets))
lines[node.lineno-1:node.end_lineno]=['RECORDS='+repr(remaining)+'\n'];src=''.join(lines)
src=src.replace("OUT.mkdir(parents=True,exist_ok=True)","OUT.mkdir(parents=True,exist_ok=True)\nCAMPAIGN_START=time.monotonic()")
src=src.replace("sid=rec['source_id'];path=repo/rec['repo_path'];", "assert time.monotonic()-CAMPAIGN_START<7200,'Pilot time budget exceeded'\n        sid=rec['source_id'];path=repo/rec['repo_path'];")
src=src.replace("stage='smoke_inference_only'","stage='remaining10_inference_only'").replace("next='timeline audit before batch'","next='combined12 timeline and matched diagnostics'")
# Lock describes actual audio encodings; raw stitched audio and chunk arrays are float.
src=src.replace("output_subtype='PCM_16'","reference_subtype='PCM_16',raw_output_subtype='FLOAT',chunk_dtype='float32'")
compile(src,'join_remaining10.py','exec')
(O/'join_remaining10.py').write_text(src,encoding='utf-8')
payload.update(slug='aajayagh/sonicmaster-join-pilot-remaining10',newTitle='SonicMaster Join Pilot Remaining10',text=src)
(O/'batch_payload.json').write_text(json.dumps(payload),encoding='utf-8')
print(json.dumps({k:v for k,v in budget.items() if k!='quota'},indent=2))

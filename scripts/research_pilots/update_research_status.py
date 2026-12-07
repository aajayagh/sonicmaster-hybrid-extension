"""Refresh remote status without discarding verified local milestones."""
from pathlib import Path
from datetime import datetime, timezone
import json, requests

R = Path(r'D:\SonicMaster_Reproducing')
now = datetime.now(timezone.utc).isoformat()
headers = {'Authorization': 'Bearer ' + Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
slugs = ['sonicmaster-join-pilot-remaining10', 'sonicmaster-vrg-stage-selection',
         'sonicmaster-vrg-cache-smoke', 'sonicmaster-join-full12-pq']
remote = {}
for slug in slugs:
    response = requests.get('https://www.kaggle.com/api/v1/kernels/status', headers=headers,
                            params={'userName':'aajayagh','kernelSlug':slug},timeout=30)
    response.raise_for_status()
    remote[slug] = response.json()
    print(slug, remote[slug])

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

O = R / 'artifacts/09_join_pilot'
A = O / 'analysis_full12'
s = read(O / 'status.json')
s.update(updated_utc=now, remote=remote[slugs[0]], whole_song_pq_remote=remote[slugs[3]])
decision = A / 'pilot_decision.json'
if decision.exists():
    d = read(decision)
    s.update(analyzed_sources=12, full12_analysis='complete_primary',
             full_pilot_conclusion=d['decision'], allow_vrg=d['allow_vrg'])
else:
    s['full12_analysis'] = 'running' if A.exists() else 'not_run'
s['whole_song_loudness'] = 'complete_72_streams' if (A/'whole_song_loudness.json').exists() else 'pending'
s['whole_song_pq'] = 'complete_verified' if (A/'pq_verification.json').exists() else remote[slugs[3]]['status']
s['listening'] = 'overall_smoke_feedback_received_full12_per_trial_pending'
s['full12_listening_pack'] = 'ready' if (O/'listening_full12/LISTEN.html').exists() else 'pending'
active = any(remote[k]['status'] in ['running','queued'] for k in [slugs[0],slugs[3]])
s['status'] = 'running' if active or not decision.exists() else 'partial'
(O/'status.json').write_text(json.dumps(s,indent=2))

O = R / 'artifacts/10_vrg_pilot'
A = O / 'smoke_analysis'
s = read(O/'status.json')
s.update(updated_utc=now, remote=remote[slugs[1]], selection_staging_remote=remote[slugs[1]]['status'],
         cache_smoke_remote=remote[slugs[2]], candidate_scoring_gate='recorded_join_decision_and_recorded_timing_gate')
if (A/'cache_audit.json').exists():
    audit = read(A/'cache_audit.json')
    s['cache_smoke'] = 'complete_verified'
    s['initial_timing_gate_passed'] = audit['timing_gate_passed']
else:
    s['cache_smoke'] = remote[slugs[2]]['status']
if (A/'dense_timing_audit.json').exists():
    audit = read(A/'dense_timing_audit.json')
    s['expanded_timing_gate_passed'] = audit['expanded_timing_gate_passed']
    s['timing_unresolved_samples'] = audit['uncovered_samples']
    s['timing_offclock_reliable_windows'] = len(audit['offclock_reliable_windows'])
if (A/'grid_status.json').exists():
    s['smoke_scoring'] = read(A/'grid_status.json')
    s['candidate_scoring'] = 'complete_smoke_only'
if (A/'timing_resolution.json').exists():
    s['smoke_timing_resolution'] = read(A/'timing_resolution.json')
V=O/'validation_cache'
S=O/'selection_analysis'
validation_active=False
if (V/'status.json').exists():
    vs=read(V/'status.json')
    s['validation_cache']=vs
    s['remaining252_inference']={k:v.get('status') for k,v in vs.get('batches',{}).items()}
    validation_active=vs['status']=='running'
if (S/'cache_audit.json').exists():
    s['selection_cache_audit']=read(S/'cache_audit.json')
if (S/'timing_resolution.json').exists():
    s['selection_timing_resolution']=read(S/'timing_resolution.json')
if (S/'grid_status.json').exists():
    gs=read(S/'grid_status.json')
    s['selection_scoring']=gs
    s['candidate_scoring']='selection_'+gs['status']
    validation_active=validation_active or gs['status']=='running'
if (S/'cpu_shortlist.json').exists():
    s['cpu_selection']=read(S/'cpu_shortlist.json')
if (S/'pq_verification.json').exists():
    s['selection_PQ_verification']=read(S/'pq_verification.json')
if (O/'selection_pq/status.json').exists():
    pqs=read(O/'selection_pq/status.json')
    s['selection_PQ']=pqs
    validation_active=validation_active or pqs['status'] in ['running','queued','submitted']
if (S/'validation_decision.json').exists():
    s['validation_decision']=read(S/'validation_decision.json')
s['status'] = 'running' if validation_active or remote[slugs[2]]['status'] in ['running','queued'] else 'partial'
if not validation_active and (S/'validation_decision.json').exists():
    if not read(S/'validation_decision.json')['selected']:
        s['status']='complete_validation_negative'
s['confirmation']='not_run' if not (O/'confirmation_analysis/status.json').exists() else read(O/'confirmation_analysis/status.json')
(O/'status.json').write_text(json.dumps(s,indent=2))

O=R/'artifacts/11_level_export_controls'
if (O/'analysis/verification.json').exists():
    s=read(O/'status.json')
    verification=read(O/'analysis/verification.json')
    s.update(updated_utc=now,status='complete_quantitative_listening_pending',
             verification=verification,listening='ready_not_rated')
    (O/'status.json').write_text(json.dumps(s,indent=2))

# Keep the later frozen confirmation/FAD milestones when refreshing older jobs.
import subprocess,sys
subprocess.run([sys.executable,str(R/'scripts/research_pilots/sync_vrg_milestones.py')],check=True)

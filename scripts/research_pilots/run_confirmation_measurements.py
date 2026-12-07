"""Continue this authorized one-shot run after the already-running caches finish."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys,time
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';C=O/'confirmation_cache';A=O/'confirmation_analysis';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def step(script,*args):
    (A/'execution_status.json').write_text(json.dumps(dict(status='running',step=script,updated_utc=datetime.now(timezone.utc).isoformat()),indent=2))
    print('CONFIRMATION STEP',script,flush=True)
    subprocess.run([sys.executable,str(S/script),*args],check=True)
started=time.monotonic()
while read(C/'status.json')['status'] not in ['downloaded_pending_audit','complete_verified']:
    assert time.monotonic()-started<7200,'Cache monitor wait expired; inspect remote before resume'
    time.sleep(30)
try:
    if not (A/'cache_audit.json').exists():step('audit_vrg_confirmation_cache.py')
    if not (A/'scores.json').exists():step('score_vrg_confirmation.py')
    if not (A/'cpu_verification.json').exists():step('summarize_vrg_confirmation.py')
    step('prepare_submit_confirmation_pq.py','--submit')
    step('watch_vrg_confirmation_pq.py')
    step('prepare_submit_vrg_fad.py','--partition','confirmation','--submit')
    step('watch_vrg_fad.py','confirmation')
    (A/'execution_status.json').write_text(json.dumps(dict(status='measurements_complete',updated_utc=datetime.now(timezone.utc).isoformat()),indent=2))
    print('CONFIRMATION MEASUREMENTS COMPLETE; listening/report remain',flush=True)
except Exception as e:
    state=read(A/'execution_status.json') if (A/'execution_status.json').exists() else {}
    state.update(status='failed',error_type=type(e).__name__,updated_utc=datetime.now(timezone.utc).isoformat())
    (A/'execution_status.json').write_text(json.dumps(state,indent=2))
    raise

"""Wait for the current scan, resume all 7,000 cases, then export the review."""
import json
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / 'artifacts/15_audio_triage_20261111'
STATUS = ARTIFACTS / 'scan_status.json'
SCRIPTS = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--resume-now', action='store_true')
    args = parser.parse_args()
    last_change = time.monotonic()
    previous = None
    while STATUS.exists() and not args.resume_now:
        state = json.loads(STATUS.read_text())
        if state['complete'] or state['errors']:
            break
        if state != previous:
            previous = state
            last_change = time.monotonic()
        if time.monotonic() - last_change > 180:
            raise RuntimeError('Scan stopped updating. Check its process before resuming.')
        time.sleep(10)
    subprocess.run([sys.executable, str(SCRIPTS/'scan.py'), '--workers', '4'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(SCRIPTS/'report.py'), '--visqol'], cwd=ROOT, check=True)
    summary = json.loads((ARTIFACTS/'review_summary.json').read_text())
    if summary['scanned'] != 7000:
        raise RuntimeError('Review was exported before the full scan finished')
    print(json.dumps(summary), flush=True)

if __name__ == '__main__':
    main()

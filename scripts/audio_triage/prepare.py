"""Resolve the official 7,000 cases; download only missing, hash-verified references.

Run with Windows Python. No inference, uploads, or benchmark modifications.
"""
import argparse
import concurrent.futures as cf
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'artifacts/15_audio_triage_20261111'
RUN = ROOT / 'artifacts/14_run7000'
HIST = ROOT / 'artifacts/07_run1400'
KNOWN = ['1283374_deg2', '792131_deg2', '1577531_deg1', '1909745_deg6',
         '1640646_deg6', '1811880_deg5', '1115233_deg5', '1934408_deg1',
         '1045452_deg6', '1061961_deg5']

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(p)

def digest(p):
    return hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()

def relative(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()

def build():
    cases = [json.loads(x) for x in (RUN/'manifest7000.jsonl').read_text(encoding='utf-8').splitlines()]
    outputs = {r['sample_id']: r for r in read(RUN/'autopilot/sonicmaster7000_verified_inventory.json')}
    assets = {}
    for d in sorted((RUN/'autopilot/jobs').glob('s*/stage')):
        if not (d/'stage_manifest.json').exists():
            continue
        for r in read(d/'stage_manifest.json')['assets']:
            assets[r['sample_id'], r['branch']] = {'path': relative(d/r['file']), 'sha256': r['sha256']}
    b = RUN/'local_stage/run7000_benchmark_stage'
    for r in read(b/'audio_provenance.json'):
        p = b/'audio'/f"{r['sample_id']}_{r['branch']}.wav"
        assets[r['sample_id'], r['branch']] = {'path': relative(p), 'sha256': r['wav_sha256']}
    old = {(r['sample_id'], r['branch']):r for r in csv.DictReader((HIST/'evaluation/audio_inventory.csv').open(encoding='utf-8-sig'))}
    kernels = {r['sample_id']:r['kernel'] for r in read(RUN/'reused1400/verified_inventory.json')}
    # An exact filename is only a candidate: all content is hash-checked at load time.
    paths = subprocess.check_output(['rg', '--files', 'artifacts', 'outputs', 'data', '-g', '*.wav'], cwd=ROOT, text=True).splitlines()
    byname = {}
    for p in paths:
        byname.setdefault(Path(p).name, []).append(ROOT/p)
    known_clean = {}
    for (sid, branch), r in old.items():
        if branch != 'clean':
            continue
        for p in byname.get(f'{sid}_clean.wav', []):
            if digest(p) == r['sha256']:
                known_clean[r['sha256']] = p
                break
    pq = {}
    for r in csv.DictReader((RUN/'evaluation/fad_pq/per_sample_pq_7000.csv').open(encoding='utf-8-sig')):
        pq.setdefault(r['sample_id'], {})[r['branch']] = float(r['PQ'])
    metrics = {}
    for r in csv.DictReader((RUN/'evaluation/kl_ssim/kaggle/per_sample_7000.csv').open(encoding='utf-8-sig')):
        metrics.setdefault(r['sample_id'], {}).setdefault(r['branch'], {})[r['metric']] = float(r['value'])
    rows = []
    for c in cases:
        sid, src = c['sample_id'], str(c['source_id'])
        o = outputs[sid]
        refs = {'sonicmaster': {'path': relative(o['file']), 'sha256':o['sha256']}}
        for branch in ['clean', 'input']:
            r = assets.get((sid, branch)) or assets.get((src, branch))
            if r is not None:
                refs[branch] = dict(r)
            elif (sid, branch) in old:
                expected = old[sid, branch]['sha256']
                candidates = byname.get(f'{sid}_{branch}.wav', [])
                if branch == 'clean' and expected in known_clean:
                    candidates = [known_clean[expected]] + candidates
                p = next((p for p in candidates if digest(p) == expected), None)
                target = OUT/'references'/branch/f'{expected}.wav'
                if p is None and target.exists() and digest(target) == expected:
                    p = target
                refs[branch] = {'path': relative(p or target), 'sha256': expected,
                    'download': None if p else {'kernel':kernels[sid],
                                               'remote_path':f'batch350/audio/{sid}_{branch}.wav'}}
            else:
                raise ValueError('Unresolved reference ' + sid + ' ' + branch)
        known_sources = {x.split('_')[0] for x in KNOWN}
        split = 'calibration' if src in known_sources or int(hashlib.sha256(('triage-v1:'+src).encode()).hexdigest()[:8],16)%5 == 0 else 'audit'
        rows.append({'sample_id':sid, 'source_id':src, 'genre':c['genre_group'],
                     'degradations':c['degradations_specifics'], 'prompt':c['prompt'],
                     'partition':split, 'known_listening':sid in KNOWN, 'assets':refs,
                     'pq':pq[sid], 'benchmark_metrics':metrics[sid]})
    assert len(rows) == len({x['sample_id'] for x in rows}) == 7000
    save(OUT/'inventory.json', rows)
    coverage = {b:sum((ROOT/r['assets'][b]['path']).exists() for r in rows) for b in ['clean','input','sonicmaster']}
    save(OUT/'coverage.json', {'samples':7000, 'sources':len({r['source_id'] for r in rows}), 'local_cases_by_branch':coverage,
                            'partition_sources':{s:len({r['source_id'] for r in rows if r['partition']==s}) for s in ['calibration','audit']}})
    print(json.dumps(coverage), flush=True)
    return rows

def download_missing(rows):
    missing = {a['path']:a for r in rows for a in r['assets'].values() if not (ROOT/a['path']).exists()}
    if not missing:
        return
    sys.path.insert(0,str(RUN/'autopilot'))
    from common import Api,fetch_bytes,Transient
    api=Api('primary')
    # Resolve signed download URLs through Kaggle's listing API, never guess a download route.
    save(OUT/'download_status.json',{'phase':'resolving_output_urls','total':len(missing),'done':0,'failures':[]})
    maps={}
    for kernel in sorted({a['download']['kernel'] for a in missing.values()}):
        owner,slug=kernel.split('/'); params={'userName':owner,'kernelSlug':slug,'pageSize':100};mapping={}
        while True:
            for attempt in range(10):
                try:
                    listing=api.get('kernels/output',params);break
                except Transient:
                    if attempt==9: raise
                    print('Kaggle listing rate-limited; retrying after 30 seconds',flush=True)
                    time.sleep(30)
            for entry in listing.get('files',[]): mapping[entry['fileName']]=entry['url']
            if not listing.get('nextPageToken'):break
            params['pageToken']=listing['nextPageToken'];time.sleep(1)
        maps[kernel]=mapping
    print('Resolved remote file listings',len(maps),flush=True)
    def one(a):
        if (OUT/'stop_download').exists():
            return {'path':a['path'],'error':'Stopped'}
        p = ROOT/a['path']; meta = a['download']; p.parent.mkdir(parents=True,exist_ok=True)
        url = maps[meta['kernel']][meta['remote_path']]
        for attempt in range(4):
            try:
                raw = fetch_bytes(url)
                if hashlib.sha256(raw).hexdigest() != a['sha256']:
                    raise ValueError('Reference hash mismatch')
                tmp = p.with_suffix('.part'); tmp.write_bytes(raw); tmp.replace(p)
                return a['path']
            except Exception as exc:
                if attempt == 3:
                    return {'path':a['path'], 'error':type(exc).__name__}
                time.sleep(2*(attempt+1))
    failures=[]; done=0
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(one, missing.values()):
            done+=1
            if isinstance(result,dict): failures.append(result)
            if done%25 == 0 or done==len(missing):
                save(OUT/'download_status.json', {'done':done,'total':len(missing),'failures':failures})
                print(f'references {done}/{len(missing)} failures={len(failures)}',flush=True)
    if failures:
        raise RuntimeError(f'{len(failures)} downloads failed; see download_status.json')

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--download',action='store_true'); args=p.parse_args()
    rows=build()
    if args.download:
        download_missing(rows); build()

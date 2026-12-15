"""Build a separate anonymous internal verification bundle after its Kaggle audit."""
import argparse
import json
from pathlib import Path
import re
import zipfile
from .screen10_inputs import REV,ROUNDS,reported,sha
from .screen10_dispatch import RUN,PROOF
from .screen10_audit import verify_result
from .paper_env import PAPER,check
from .make_tables import git
from .verify_paper import require

README="""Rechecking the published point comparisons

Extract every file to one folder. Use Python 3.11 or newer with the standard
library. The reference run used no network, recordings or learned weights.

    python3 -B -S replay_points.py

The study letters match the manuscript and supplement. The policy files
contain complete comparison panels. A policy can enter several panels.
Count a proposal only in the panel that calls it a candidate. All rows use
the same development recordings. A repeated row is not a new experiment.

point_inputs.json records the role of each policy, eligibility counts and
error ratios in the order given by tags. Per study the program checks every
engineering decision and recovers the best SSIM at a candidate's PQ. It
constructs the upper concave chain with rational arithmetic on the printed
decimals. A supporting line bounds every control and its mixtures. The
reported mixture must reach that bound at the target quality within the
specified tolerance. Tied maximizing pairs need not have identical names.

points counts all rows. candidates counts proposals. absolute counts
engineering passes. supported counts observed points inside the control
range. matched additionally requires the reported minimum draw support
and a strictly positive adjusted lower endpoint. joint lists candidates
passing both checks. worst is the largest discrepancy among reconstructed
quality, envelope SSIM and matched gap.

This package checks aggregate arithmetic only. It takes the uncertainty
bounds and supported bootstrap counts as given. It cannot recreate the
signals, infer subjective preference, establish license or split provenance,
or validate per-recording resampling, FAD or generalization. The summary
reports fixed development comparisons and carries no held-out scores.
"""


def verify_receipt(receipt,payload):
    proof=receipt['proof']
    require(proof['protocol']==PROOF and proof['revision']==receipt['protocol_commit'],'registration')
    require(proof['payload']==sha(payload),'receipt')


def contents():
    spec=json.loads((RUN/'protocol.json').read_bytes())
    require(sha((RUN/'protocol.json').read_bytes())==PROOF,'protocol')
    result=json.loads((RUN/'result.json').read_bytes())
    receipt=json.loads((RUN/'receipt.json').read_bytes())
    require(verify_result(result,spec),'unverified point check')
    verify_receipt(receipt,(RUN/'result.json').read_bytes())
    inputs=reported(REV,ROUNDS)
    encoded=json.dumps(inputs,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require(sha(encoded)==spec['clean_manifest'],'changed point inputs')
    source=git('show',receipt['protocol_commit']+':scripts/v38/replay_points.py')
    require(sha(source)==spec['payload']['scripts/v38/replay_points.py'],'changed analysis')
    files={k+'_policies.csv':s.encode('utf-8') for k,s in inputs['tables'].items()}
    files['point_inputs.json']=json.dumps(inputs['meta'],sort_keys=True,indent=1,allow_nan=False).encode()+b'\n'
    files['replay_points.py']=source
    files['README.txt']=README.encode('utf-8')
    for name,raw in files.items():
        require(Path(name).name==name and len(raw)>0,'archive name or size')
        require(not re.search(rb'(?i)/users/|https?://|sc203|codex/|maitvng|aajayagh|ntbaoheyhey|kaggle/|@',raw),
                'identifying text')
    return files


def build(tag):
    check()
    require(re.fullmatch('[a-zA-Z0-9-]+',tag),'archive tag')
    files=contents()
    dest=PAPER/(tag+'.zip')
    require(not dest.is_symlink(),'archive path')
    if not dest.exists():
        with zipfile.ZipFile(dest,'x') as z:
            for name in sorted(files):
                info=zipfile.ZipInfo(name,(2026,12,15,0,0,0))
                z.writestr(info,files[name],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as z:
        require(z.namelist()==sorted(files) and z.testzip() is None,'archive entries')
        for name,raw in files.items():
            require(z.read(name)==raw,'archive payload')
    print(dest.name,len(files),dest.stat().st_size,sha(dest.read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tag',required=True)
    build(p.parse_args().tag)

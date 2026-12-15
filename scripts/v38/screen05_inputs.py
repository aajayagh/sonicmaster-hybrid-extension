"""Build only code for a private numerical check on constructed arrays."""
import ast
from pathlib import Path

from scripts.v37.build_recovery import stats


def payload():
    files=stats()
    assert set(files)=={'scripts/v37/frozen_stats.py'}
    for name in ('scripts/v36/summarize_scores.py','scripts/v38/fixed_slope.py','scripts/v38/screen05_worker.py'):
        files[name]=Path(name).read_bytes()
    for path,func,target,pre in (
        ('scripts/v38/summary.py','match','reference_match','import numpy as np\nfrom itertools import combinations\nB=10000\n'),
        ('scripts/v38/worker07.py','matrix_hash','worker07','import hashlib\n')):
        text=Path(path).read_text()
        item,=[x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef) and x.name==func]
        files['scripts/v38/'+target+'.py']=(pre+ast.get_source_segment(text,item)+'\n').encode()
    assert len(files)==6
    for name,raw in files.items():
        compile(raw,name,'exec')
    return files

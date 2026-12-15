"""Bind the R22 anonymous input and only the published fraction summaries for a tie audit."""
import json
from scripts.v37.build_recovery import stats
from .common import ROOT, read, digest
from .dispatch import encode, sha
from . import round22 as parent
from .audit22 import verify_result
from .r22_inputs import table

CODE = ('scripts/v38/screen11_worker.py', 'scripts/v36/summarize_scores.py')


def payload():
    source = parent.RUN / 'result.json'
    receipt = read(parent.RUN / 'receipt.json')
    spec = read(parent.RUN / 'protocol.json')
    result = read(source)
    assert digest(parent.RUN / 'protocol.json') == receipt['proof']['protocol'] == parent.PROOF
    assert digest(source) == receipt['proof']['payload']
    assert verify_result(result, spec)
    raw = table()
    assert sha(raw) == spec['clean_manifest']
    fields = ('scope', 'arms', 'definition', 'margin', 'counts', 'clip_fraction', 'recording_fraction')
    obj = dict(cases=[{k: row[k] for k in fields} for row in result['cases']],
               weights=result['weights'], inputs=json.loads(raw))
    files = stats()
    files['plans.json'] = encode(obj)
    for name in CODE:
        files[name] = (ROOT / name).read_bytes()
        compile(files[name], name, 'exec')
    return files

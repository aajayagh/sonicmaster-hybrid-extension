"""Use exactly the serialized training rows from the approved C3e screen."""
from .remote import CACHE,check
from .build_val import R
from .package import pack
from scripts.extension.v5_c3_release import unpack_notebook
import json,hashlib
def main():
    check()
    assert 'R1' in json.loads((R/'c3e/risk.json').read_bytes())['eligible_for_full_length_check']
    p=CACHE/'packages/sc203-v37-risk-r1/kernel.py'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads((CACHE/'receipts/sc203-v37-risk-r1').read_bytes())['job_sha']
    files=unpack_notebook(p.read_text())
    pack('sc203-v37-m3fit-r1','scripts.v37.m3fit',['scripts/v37/m3fit.py'],
        {k:files[k] for k in ('data.bin','ids.json')})
if __name__=='__main__':main()

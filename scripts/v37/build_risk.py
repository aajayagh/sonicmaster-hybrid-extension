from pathlib import Path
import struct,hashlib,json
from .package import pack
from .remote import CACHE,check
from .build_recovery import stats
from .build_val import R
from scripts.extension.v5_c3_jobs import SPLIT,SPLIT_SHA,CROP_SHA
def main():
    check()
    expected=set(json.loads(Path(SPLIT).read_bytes())['train_sources'])
    data={}
    for k in range(5):
        folder=CACHE/'pull'/f'sc203-v37-fold{k}-r1'
        d=json.loads((folder/'receipt.json').read_bytes())
        p=folder/'clips.jsonl'
        assert d['fold']['fold']==k and d['split_sha256']==SPLIT_SHA and d['manifest_sha256']==CROP_SHA
        assert hashlib.sha256(p.read_bytes()).hexdigest()==d['output_sha256']
        rows=[json.loads(line) for line in p.read_text().splitlines()]
        assert len(rows)==588 and {r['source_id'] for r in rows}==set(d['fold']['held_out_sources'])
        for r in rows:
            sid=r['sample_id'];v=r['features'];loss=r['losses']
            assert r['fold']==k and sid not in data
            data[sid]=(k,struct.pack('<dd33f',loss['A0'],loss['111'],*v['R0'],*v['R1'],*v['R2']))
    ids=sorted(data)
    assert set(ids)=={f'{s}_deg{i}' for s in expected for i in range(1,8)}
    pack('sc203-v37-risk-r1','scripts.v37.risk',['scripts/v37/risk.py','scripts/v37/paired.py','scripts/v36/summarize_scores.py','scripts/extension/v5_c3c_harm.py'],
        {**stats(),'ids.json':json.dumps([[i,data[i][0]] for i in ids]).encode(),'data.bin':b''.join(data[i][1] for i in ids),
        'diagnostics.json':(R/'protocol_diagnostics.json').read_bytes()})
if __name__=='__main__':main()

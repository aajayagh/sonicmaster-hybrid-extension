"""Only metadata fixtures. No Kaggle calls or waveform processing."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .build_val import R
from .verify_panel import ARMS, OVERRIDE, load, sha, verify_export, verify_trace


class PanelTests(unittest.TestCase):
    def test_trace_and_integrity(self):
        spec=load(R/'protocol_envA0.json')
        ids=spec['smoke_ids']
        strengths=spec['kappa']
        trace=[dict(sample_id=sid,k=k,finite=True,peak_before=1.3,peak_after=.99,
                    frames=1320960,seconds_elapsed=1.,identity=0. if k==0 else None)
               for sid in ids for k in strengths]
        verify_trace(trace,ids,strengths)
        for key,bad in [('sample_id',ids[-1]),('k',.25),('identity',1.1e-6),('frames',0),
                        ('finite',False),('seconds_elapsed',-1),('peak_before',float('nan')),('peak_after',1.1)]:
            with self.subTest(key=key):
                changed=copy.deepcopy(trace)
                changed[0][key]=bad
                with self.assertRaises(ValueError):
                    verify_trace(changed,ids,strengths)
        with self.assertRaises(ValueError):
            verify_trace(trace[:-1],ids,strengths)

    def test_m2_receipt(self):
        parity=load(R/'parity0.json')
        checks={**parity['arms'],**load(R/'parity1.json')['arms']}
        ids=[sid for sid,m in parity['records'].items() if m[OVERRIDE]['u']>=.5]
        fake=dict(arms=ARMS['export3'],protocol=sha(R/'protocol_A1.json'),switched=ids,
                  parity=checks,versions={'backend':'test-only'},
                  build=dict(stage='export',part=3,files={'env.json':sha(R/'protocol_envA0.json')}),
                  scores={p:'a'*64 for p in ('embeddings.npz','pq.json','spectral.json')})
        with TemporaryDirectory() as tmp:
            # The test fixture must stay independent of any measured version receipts.
            root=Path(tmp)
            for name in ('protocol_A1.json','protocol_envA0.json','parity0.json','parity1.json'):
                (root/name).symlink_to(R.resolve()/name)
            p=root/'receipt.json'
            p.write_text(json.dumps(fake))
            verify_export(root,'export3',[p])
            for key,bad in [('switched',ids+['unexpected']),('parity',{}),('protocol','bad'),
                            ('arms',['wrong']),('scores',{})]:
                with self.subTest(key=key):
                    p.write_text(json.dumps({**fake,key:bad}))
                    with self.assertRaises(ValueError):
                        verify_export(root,'export3',[p])


if __name__=='__main__':
    unittest.main()

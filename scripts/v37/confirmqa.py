"""Kaggle CPU integration test with locally generated placeholders, without models or cohorts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
from threadpoolctl import threadpool_limits

from . import independent as study
from . import transfer as wire
from . import worker
from .worker import OUT,save,sha,read


def main():
    checks=[]
    rng=np.random.default_rng(42)
    ids=[f'test_{i:03}' for i in range(420)]
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        with patch.object(wire,'OUT',root),patch.object(wire,'N',320),patch.object(wire,'TMP',root/'decoded'),patch.object(worker,'IN',root):
            with wire.AudioExport('independent',study.RENDERED,ids) as writer:
                for sid in ids:
                    x=rng.standard_normal((320,2),dtype=np.float32)*.1
                    writer.put(study.BASE,sid,x)
                    writer.put('candidate',sid,-x)
            writer.finish(dict(synthetic=True))
            record=read(root/'independent_manifest.json')
            for arm in study.RENDERED:
                paths=wire.restore('independent',record,ids,[arm])
                assert all(sha(paths[sid][arm])==record['files'][arm][sid] for sid in ids)
                checks.append('restore_420_'+arm)
            for stage,size in [('independent',560),('blind',420),('m1',420)]:
                try:
                    wire.AudioExport(stage,study.RENDERED,[str(j) for j in range(size)])
                except AssertionError:
                    checks.append('reject_'+stage+'_'+str(size))
                else:
                    raise AssertionError('Unexpected sample count accepted')
        # Four artificial sources. Test alignment, unlabelled guards and paired reduction without a real score.
        rows=[dict(sample_id=f'q_{i:03}',source_id=str(i//3),degradations=['bright']) for i in range(12)]
        manifest=dict(ids=[r['sample_id'] for r in rows],diagnostics=[],ordered_ids='fixture',candidate={'synthetic':True})
        receipts=[]
        for i,arm in enumerate(study.ARMS):
            dst=root/f'ind_column_{i}'
            dst.mkdir()
            save(dst/'pq.json',dict(ids=manifest['ids'],scores={arm:rng.uniform(4,6,12).tolist()}))
            save(dst/'spectral.json',{sid:{arm:dict(ssim=float(rng.random()),kl1000=1.,guard_errors={'bright':1.})} for sid in manifest['ids']})
            vectors={arm:rng.standard_normal((12,4))}
            if i==0:
                vectors['clean']=np.repeat(rng.standard_normal((4,4)),3,axis=0)
            np.savez_compressed(dst/'embeddings.npz',ids=manifest['ids'],**vectors)
            save(dst/'receipt.json',dict(render='test',arms=[arm],versions={},scores={p.name:sha(p) for p in dst.iterdir()}))
            receipts.append(sha(dst/'receipt.json'))
        with patch.object(worker,'IN',root),patch.object(study,'OUT',root):
            study.reduce_columns(rows,manifest,'test',{'pinned_inputs':dict(scores=receipts)},{})
        test=read(root/'independent/result.json')
        assert test['candidate']==manifest['candidate'] and set(test['groups']['all']['systems'])==set(study.ARMS)
        assert not test['guards']['candidate']['attributes']['vocal']['eligible']
        checks+=['model_record_retained','four_columns_joined','absent_guard_ineligible']
        assert test['groups']['all']['draws']==10000 and test['groups']['all']['sources']==4
        checks.append('paired_reduction_on_synthetic_sources')
    files=[Path('scripts/v37')/(s+'.py') for s in ('independent','confirm','transfer','worker','summary','paired','confirmqa')]
    save(OUT/'confirmqa.json',dict(scope='Synthetic fixtures only. No real cohort, label, checkpoint or score.',
         tests=checks,sha256={p.name:sha(p) for p in files}))


if __name__=='__main__':
    with threadpool_limits(1):
        main()

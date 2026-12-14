"""Score all 560 IDs of each assigned arm. No per-shard FAD averaging."""
from pathlib import Path
import sys
import time

from .transfer import restore
from .worker import ENV, OUT, install, read, save, score, sha, single, verify


def main(part):
    start=time.monotonic()
    versions=install()
    rows,ref,_,assets,_=verify()
    ids=[row['sample_id'] for row in rows]
    stage='m1' if part in range(4) else 'blind'
    src=single(f'{stage}_manifest.json')
    manifest=read(src)
    if stage=='m1':
        expected=[f'r{x:g}' for x in ENV['M1']['r'][1:]]
        assert manifest['arms']==expected
        assert set(manifest['checks'])==set(ids)
        assert all(m['ola']<=2e-6 and m['r0_vs_F111']<=2e-6 for m in manifest['checks'].values())
        arms=[expected[part]]
        output=OUT/f'mixscore{part}'
    else:
        assert part==4 and manifest['kappa'] in ENV['kappa']
        arms=['M0_blind']+(['EnvA0_blind'] if manifest['kappa']>0 else [])
        assert manifest['arms']==arms
        output=OUT/'blindscore'
    paths=restore(stage,manifest,ids,arms)
    score(rows,ref,paths,arms,assets,output,True)
    assert read(output/'pq.json')['ids']==ids
    save(output/'receipt.json',dict(arms=arms, clips=len(ids), sources=len({r['source_id'] for r in rows}),
        versions=versions, build=read(Path('build.json')), protocol=sha(Path('env.json')),
        a1=sha(Path('A1.json')), manifest=sha(src), kappa=manifest.get('kappa'),
        baseline=manifest.get('baseline'), seconds=time.monotonic()-start,
        scores={p.name:sha(p) for p in output.iterdir() if p.is_file()}))


if __name__=='__main__':
    main(int(sys.argv[1]))

"""Verify private mounts and audio headers on Kaggle CPU, without rendering or scoring."""
from pathlib import Path
from .confirm import preflight
from .worker import OUT, P, install, read, save, sha, single


def main():
    versions=install()
    config,build,rows,ident=preflight('independent')
    assert len(rows)==420 and len({r['source_id'] for r,*_ in rows})==60
    assets=single('v36_scorers.json').parent
    for name,expected in P['scorers'].items():
        assert sha(assets/name)==expected
    receipt=single('verified.json')
    assert read(receipt)==P['release']
    for entry in P['release']['checkpoints']:
        assert sha(receipt.parent/entry['path'])==entry['sha256']
    assert config['checkpoint_sha256'] in [x['sha256'] for x in P['release']['checkpoints']]
    assert build['phase']=='render' and build['candidate']==sha(Path('candidate.json'))
    save(OUT/'cohortcheck.json',dict(stage='input_verification',clips=420,sources=60,identity=ident,
         candidate=build['candidate'],versions=versions,protocol=build['protocol'],inputs=build['pinned_inputs'],
         render_package=read(Path('render_digest.json'))['sha256'],checker=sha(Path(__file__)),
         evaluated_clips=0,scored_clips=0))


if __name__=='__main__':
    main()

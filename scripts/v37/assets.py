"""Resolve C3 checkpoint blobs by immutable commit and V36 scorer revisions, Kaggle CPU only."""
import json
from pathlib import Path
from scripts.v36 import scorer_assets,inference

def main():
    path=Path('artifacts/10_extension/v5/clean_retrain')
    root=Path('/kaggle/working/checkpoints')
    revision='4e46d7705dd7793c354bbd6972784104b716fa03'
    meta=json.loads((path/'public_release.json').read_text())
    for m in meta['checkpoints']:
        url=f"https://raw.githubusercontent.com/aajayagh/sonicmaster-hybrid-extension/{revision}/{path}/{m['path']}"
        file=inference.fetch(url,root/m['path'],m['sha256'])
        assert file.stat().st_size==m['bytes']
        print(m['arm'],inference.sha(file),flush=True)
    (root/'verified.json').write_text(json.dumps(meta))
    scorer_assets.main()

if __name__=='__main__':main()

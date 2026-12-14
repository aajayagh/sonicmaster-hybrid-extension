"""Reconstruct the original per-arm score directories under the private notebook temp root."""
from hashlib import sha256
import json


def restore(index_file,expected,temp):
    if sha256(index_file.read_bytes()).hexdigest()!=expected['manifest_sha256']:
        raise ValueError('M1 index changed')
    data=json.loads(index_file.read_bytes())
    if data['manifest']!=expected['render'] or len(data['files'])!=16:
        raise ValueError('M1 render or file count changed')
    folders=[]
    for i,receipt_sha in enumerate(expected['scores']):
        folder=temp/f'mixscore{i}'
        folder.mkdir(exist_ok=False,parents=True)
        for name in ('receipt.json','pq.json','spectral.json','embeddings.npz'):
            key=f'arm{i}_'+name.replace('.','_')+'.bin'
            entry=data['files'][key]
            content=(index_file.parent/key).read_bytes()
            if entry!=dict(file=name,part=i,sha256=sha256(content).hexdigest()):
                raise ValueError('Invalid M1 score file')
            if name=='receipt.json' and entry['sha256']!=receipt_sha:
                raise ValueError('Different M1 receipt')
            (folder/name).write_bytes(content)
        folders.append(folder/'receipt.json')
    if len(folders)!=4:
        raise ValueError('Incomplete M1 sweep')
    return folders

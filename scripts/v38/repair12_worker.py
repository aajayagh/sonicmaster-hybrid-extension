"""Repair only the two R12 controls whose pre-scoring energy parity failed.
No threshold tuning. Source and transformation functions are imported from the
original pinned package. All invalid rows must pass before any scorer is called.
"""
from pathlib import Path
from zipfile import ZipFile
import time

import numpy as np

from scripts.v37.worker import (IN, M0, OUT, TMP, install, read, read_pair, save,
                                score, sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .structure_transfer import check_masks, render


def inputs(key, design, ids):
    file, = IN.rglob('wave12-'+key+'/pq.json')
    root = file.parent.parent
    origin = design['originals'][key]
    assert sha(root/'proof.json') == origin['proof']
    rec = read(root/'proof.json')
    assert rec['role']==key and rec['protocol']==design['protocol']
    assert sha(root/'mass.json')==rec['mass']==origin['mass']
    assert sha(root/'exports.json')==rec['exports']==origin['exports']
    assert rec['payload']==origin['payload']
    assert all(sha(file.parent/n)==v for n,v in rec['payload'].items())
    masses=read(root/'mass.json')
    assert sorted(masses)==ids
    return file.parent, masses


def compose(key, folder, ids, bad, paths, diag, template, ref, rows, assets):
    raw,masses=template
    target=folder/('wave12-'+key)
    # Only technically invalid control rows are evaluated. Keep the other 553 exactly.
    short=TMP/'scored'/key
    subset=[r for r in rows if r['sample_id'] in bad]
    assert [r['sample_id'] for r in subset]==bad and sorted(paths)==bad
    score(subset,ref,paths,[key],assets,short,True)
    old=read(raw/'pq.json')
    new=read(short/'pq.json')
    old_spec=read(raw/'spectral.json')
    new_spec=read(short/'spectral.json')
    old_hash=read(raw.parent/'exports.json')
    assert old['ids']==sorted(old_spec)==sorted(old_hash)==ids
    assert new['ids']==sorted(new_spec)==bad
    with np.load(raw/'embeddings.npz',allow_pickle=False) as prior, np.load(
            short/'embeddings.npz',allow_pickle=False) as patch:
        assert set(prior.files)==set(patch.files)=={'ids',key}
        assert list(prior['ids'])==ids and list(patch['ids'])==bad
        vectors=prior[key].copy()
        assert vectors.shape==(560,512) and patch[key].shape==(len(bad),512)
        assert vectors.dtype==patch[key].dtype
        for i,sid in enumerate(bad):
            q=ids.index(sid)
            old['scores'][key][q]=new['scores'][key][i]
            old_spec[sid]=new_spec[sid]
            old_hash[sid]=sha(paths[sid][key])
            vectors[q]=patch[key][i]
            masses[sid]=diag[sid]
        assert np.isfinite(vectors).all()
        keep=[i for i,sid in enumerate(ids) if sid not in bad]
        assert np.array_equal(vectors[keep],prior[key][keep])
        target.mkdir(parents=True)
        np.savez_compressed(target/'embeddings.npz',ids=prior['ids'],**{key:vectors})
    for path,data in ((target/'pq.json',old),(target/'spectral.json',old_spec),
                      (folder/'exports.json',old_hash),(folder/'mass.json',masses)):
        save(path,data)
    return dict(payload={s:sha(target/s) for s in ('pq.json','spectral.json','embeddings.npz')},
                exports=sha(folder/'exports.json'),mass=sha(folder/'mass.json'),key=key,
                preserved=len(keep),repaired=len(bad))


def main():
    start=time.monotonic()
    lock=read(Path('binding.json'))
    cfg=read(Path('repair.json'))
    spec=read(Path('spec12.json'))
    assert lock['protocol']==sha(Path('repair.json'))
    assert all(sha(Path(k))==v for k,v in lock['files'].items())
    assert cfg['protocol']==sha(Path('spec12.json')) and spec['run_id']=='r12'
    assert cfg['roles']==['oriented','uniform'] and cfg['tolerance']==1e-6
    gates()
    versions=install()
    assert versions==spec['software']
    rows,ref,teacher,assets,_=verify()
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    records=read(parity)['records']
    ids=[r['sample_id'] for r in rows]
    assert sorted(records)==ids and len(ids)==560
    data={key:inputs(key,cfg,ids) for key in ['joint',*cfg['roles']]}
    anchor=data['joint'][1]
    def drift(k,item):
        value=anchor[k]['target']
        return abs(item['target']-value)/max(value,1e-20)
    bad=cfg['failed_ids']
    assert len(bad)==7 and bad==sorted(set(bad))
    original={}
    for key in cfg['roles']:
        original[key]={s:drift(s,d) for s,d in data[key][1].items() if drift(s,d)>cfg['tolerance']}
        assert sorted(original[key])==bad
    tests=check_masks()
    paths={k:{} for k in cfg['roles']}
    diagnostics={k:{} for k in cfg['roles']}
    discrepancies={}
    with ZipFile(single('float0.zip')) as bundle:
        for row in rows:
            sid=row['sample_id']
            if sid not in bad:
                continue
            raw=float_wave(bundle,records,M0,sid)
            x,s=read_pair(ref/(sid+'_input.flac'),teacher/row['a0_path'],
                          row['input_sha256'],row['a0_sha256'])
            base=envelope(raw,s.T,.5)
            for key in cfg['roles']:
                y,record=render(x.T,base,s.T,key)
                mismatch=drift(sid,record)
                discrepancies[key+'/'+sid]=mismatch
                diagnostics[key][sid]=record
                dest=TMP/'repair'/key/(sid+'.flac')
                wave24(dest,y)
                paths[key][sid]={key:dest}
    assert len(discrepancies)==14
    passed=all(v<=cfg['tolerance'] for v in discrepancies.values())
    frozen={k:{sid:sha(paths[k][sid][k]) for sid in bad} for k in cfg['roles']}
    save(OUT/'technical.json',dict(original=original,rerendered=discrepancies,tests=tests,
                                 accepted=passed,files=frozen))
    sealed=sha(OUT/'technical.json')
    merged={}
    if passed:
        for key in cfg['roles']:
            merged[key]=compose(key,OUT/'corrected'/key,ids,bad,paths[key],diagnostics[key],
                                data[key],ref,rows,assets)
    assert sha(OUT/'technical.json')==sealed
    assert all(sha(paths[k][sid][k])==frozen[k][sid] for k in cfg['roles'] for sid in bad)
    save(OUT/'repair-proof.json',dict(protocol=cfg['protocol'],registration=lock['protocol'],
        build=sha(Path('binding.json')),revision=lock['revision'],versions=versions,
        accepted=passed,technical=sealed,scored=len(bad)*len(merged),corrected=merged,
        elapsed=time.monotonic()-start))


if __name__=='__main__':
    main()

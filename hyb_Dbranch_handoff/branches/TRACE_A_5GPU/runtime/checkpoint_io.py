"""Locate extracted specialist exports without relying on archive filenames."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import zipfile
from common import digest, sha

NAMES=('expert_weights.pt','expert_lock.json','training_protocol.json',
       'split_protocol.json','data_identity.json')


def specialist_bundle(root, study, override=''):
    root=Path(override or root)
    entries=[];rejections=[]
    paths=[root] if root.is_file() else sorted(root.rglob('training_protocol.json'))
    for path in paths:
        if not path.is_file() or path.suffix.lower()=='.zip':continue
        try:
            protocol=json.loads(path.read_text())
            if protocol.get('architecture')!=study:continue
            raw={name:(path.parent/name).read_bytes() for name in NAMES}
            entries.append((str(path.parent),raw))
        except Exception as ex:
            rejections.append({'source':str(path),'reason':str(ex)})
    archives=([root] if root.is_file() and root.suffix.lower()=='.zip'
              else sorted(p for p in root.rglob('*')
                          if p.is_file() and p.suffix.lower()=='.zip') if root.is_dir() else [])
    for path in archives:
        try:
            with zipfile.ZipFile(path) as z:
                # Inspect the central directory first. Archive filenames are not
                # authoritative, and Checkpoints_2 may package both experts in
                # separate subfolders with identical artifact basenames.
                infos=[item for item in z.infolist() if not item.is_dir()]
                names=[item.filename for item in infos]
                manifests=[item for item in infos
                           if PurePosixPath(item.filename).name=='training_protocol.json']
                if not manifests:continue
                if len(names)!=len(set(names)):
                    raise ValueError('Duplicate archive member names')
                if any('\\' in n or PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts for n in names):
                    raise ValueError('Unsafe archive member')
                members={item.filename:item for item in infos}
                for manifest_info in manifests:
                    label=str(path)+'::'+manifest_info.filename
                    try:
                        if manifest_info.file_size>4*1024*1024:
                            raise ValueError('Training protocol exceeds 4 MiB metadata limit')
                        protocol=json.loads(z.read(manifest_info.filename))
                        if protocol.get('architecture')!=study:continue
                        prefix=manifest_info.filename[:-len('training_protocol.json')]
                        missing=[name for name in NAMES if prefix+name not in members]
                        if missing:raise ValueError('Incomplete checkpoint prefix: '+str(missing))
                        for name in NAMES:
                            limit=512*1024*1024 if name=='expert_weights.pt' else 4*1024*1024
                            if members[prefix+name].file_size>limit:
                                raise ValueError('Checkpoint member exceeds bounded read size: '+name)
                        # Read only the five selected files. CRC is checked by
                        # ZipFile.read; unrelated Bank/model/audio payloads are
                        # neither decompressed nor copied into memory.
                        raw={name:z.read(prefix+name) for name in NAMES}
                        entries.append((str(path)+'::'+prefix,raw))
                    except Exception as ex:
                        rejections.append({'source':label,'reason':str(ex)})
        except Exception as ex:
            rejections.append({'source':str(path),'reason':str(ex)})
    unique={}
    for source,raw in entries:
        key=digest({n:hashlib.sha256(b).hexdigest() for n,b in raw.items()})
        unique.setdefault(key,(source,raw))
    if len(unique)!=1:
        raise RuntimeError(f'{study}: expected one distinct complete bundle; found {len(unique)}. '
                           f'Keep D025CL1 and D025R1 subfolders. Rejections={rejections[:5]}')
    fingerprint,(source,raw)=next(iter(unique.items()))
    return {'source':source,'raw':raw,'hash':fingerprint,
            'protocol':json.loads(raw['training_protocol.json']),
            'split':json.loads(raw['split_protocol.json']),
            'data':json.loads(raw['data_identity.json']),
            'lock':json.loads(raw['expert_lock.json'])}


def validate_specialist(bundle, study, a1, dataset_manifest, data_root):
    tr,sp,di,lock=(bundle[k] for k in ('protocol','split','data','lock'))
    expected=a1['identity']['clip' if study=='D025CL1' else 'room']
    if bundle['hash']!=expected:raise RuntimeError(study+' differs from A1 checkpoint identity')
    if tr.get('architecture')!=study or int(tr.get('steps',0))<1200:
        raise RuntimeError(study+' architecture/training protocol mismatch')
    if di.get('dataset')!=dataset_manifest or di.get('metadata')!=sha(Path(data_root)/'metadata.csv') or di.get('plan')!=sha(Path(data_root)/'evaluation_cases.csv'):
        raise RuntimeError(study+' dataset identity mismatch')
    for part in ('fit','calibration','validation','test_reserved'):
        if set(sp.get(part,[]))!=set(a1['split'][part]):
            raise RuntimeError(study+' study split differs from A1: '+part)
    if set(tr.get('fit_tracks',[]))!=set(sp['fit']):
        raise RuntimeError(study+' training tracks differ from declared fit split')
    allowed=({'COPY','LINEAR','HERMITE','SPECTRAL_PROJECTED','MASKED_TCN','HYBRID_50'}
             if study=='D025CL1' else {'COPY','WPE_SHORT','WPE_LONG','WPE_BLEND25','TAIL_NET','HYBRID_50'})
    if lock.get('candidate') not in allowed or lock.get('alpha') not in (.25,.5,1.):
        raise RuntimeError(study+' unsupported locked policy')
    return bundle

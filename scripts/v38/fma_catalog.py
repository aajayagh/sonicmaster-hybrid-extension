"""Check catalog provenance and license labels only. No audio download, selection, split or scoring."""
import csv
import hashlib
import io
import json
import zipfile

from scripts.v37.remote import BASE, ROOT, check

SRC=BASE/'.git/v38/sources'
ARCHIVE=SRC/'fma_metadata.zip'
RECORD=ROOT/'docs/v38/fma_catalog.json'
LICENSES=['licenses/by/4.0','publicdomain/zero/1.0','licenses/by/3.0']


def record():
    check()
    known='f0df49ffe5f2a6008d7dc83c6915b31835dfe733'
    assert known in (SRC/'fma-raw').read_text()
    with ARCHIVE.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha1').hexdigest()==known
    with ARCHIVE.open('rb') as stream:
        sha=hashlib.file_digest(stream,'sha256').hexdigest()
    assert sha=='d9527a5297a65da31c5676484d5047c3e2b8a8060ce72a46e26158be736bf265'
    groups={'https://creativecommons.org/'+x+'/':(set(),set(),set()) for x in LICENSES}
    csv.field_size_limit(3000000)
    with zipfile.ZipFile(ARCHIVE) as z,z.open('fma_metadata/raw_tracks.csv') as f:
        for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8')):
            url=r['license_url'].strip().replace('http://','https://')
            if url not in groups or not r['track_id'] or not r['artist_id']:
                continue
            ids,artists,labels=groups[url]
            ids.add(r['track_id'])
            artists.add(r['artist_id'])
            labels.add(r['license_title'])
    return dict(stage='catalog only, no assignment or authentication of individual rights',
        archive='https://os.unil.cloud.switch.ch/fma/fma_metadata.zip',sha1=known,sha256=sha,
        member='fma_metadata/raw_tracks.csv',read_audio=False,read_measurements=False,
        counts={key:dict(distinct_track_ids=len(items),distinct_artist_ids=len(artists),labels=sorted(titles))
                for key,(items,artists,titles) in groups.items()})


if __name__=='__main__':
    result=record()
    check()
    if RECORD.exists():
        assert json.loads(RECORD.read_bytes())==result
    else:
        with RECORD.open('x') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
    print('Verified metadata only',len(result['counts']))

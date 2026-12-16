"""Join prior EXT staging receipts and author metadata, without opening any music or annotations."""
import argparse
import ast
import csv
import hashlib
import json
import re
import subprocess
from . import musdb_history as old
from .common import D,LOCAL,check,digest,read,save

OUT=D/'r3_stems.json'
RECORD=old.BASE+'sc203-c3-v34-ext-resume-r1/result.json'
RECEIPT='51ba52e07b5c3f209f42d4a9c067c41acad67271b16a7bb5488b12e0f0de2d5b'
REV='1fbc5c784e24c6f0eb826d7ee782b53a5964b9b6'
GIT={'moises-pin-r24':'README.md','moises-license-r24':'LICENSE','moises-track-r24':'moisesdb/track.py',
     'moises-dataset-r24':'moisesdb/dataset.py','moises-default-r24':'moisesdb/defaults.py',
     'moises-signal-r24':'moisesdb/signal.py'}
FILES=[*GIT,'moises-doc-r24','moises-tree-r24','moises-hub-r24','moises-web-r24',
       'moises-paper-r24','moises-licensecc-r24','moises-md-r24','mus-zen-r24','musdb-roster-pinned',
       'dsd-sigsep-r24','dsd-sisec-r24','poliphone-zen-r24']


def require(ok, why):
    if not ok:
        raise ValueError(why)


def short_version(item):
    a,b=item['geometry']
    require(item['reason']=='SOURCE_SHORTER_THAN_1323000_FRAMES','different historical screen')
    for row in (a,b):
        require(row['channels']==2 and row['sample_rate']==44100,'format')
        require(type(row['frames']) is int and 0<row['frames']<1323000,'frame range')
    require(a['frames']==b['frames'],'stem length mismatch')
    return a['frames']


def history(base):
    summary=old.inspect()
    require(summary==read(D/'musdb_history.json'),'older check')
    raw=subprocess.check_output(['git','-C',str(old.PANEL),'show',old.PREVIOUS+':'+RECORD])
    require(hashlib.sha256(raw).hexdigest()==RECEIPT,'stage hash')
    data=json.loads(raw)
    zen=read(base/'mus-zen-r24')
    archive,=zen['files']
    require(zen['doi']==data['dataset']['doi']=='10.5281/zenodo.3338373','edition')
    require('md5:'+data['archive_verified']['md5']==archive['checksum'] and
            data['archive_verified']['bytes']==archive['size'],'archive')
    require(data['split']=='EXT' and data['status']=='COMPLETE' and not data['failures']
            and data['dataset']['original_subset']=='train','scope')
    require(data['degradation_calls']==data['metric_calls']==data['model_calls']==0
            and data['protected_data_used'] is False,'staging scope')
    titles=data['membership_titles']
    require(hashlib.sha256(json.dumps(titles).encode()).hexdigest()==data['membership_sha256'],'roster')
    require(len(set(titles))==len(titles)==data['n_requested']==100,'distinct list')
    all_rows=data['items']+data['ineligible']
    require(sorted(titles)==sorted(row['title'] for row in all_rows)
            and len(set(row['source_id'] for row in all_rows))==100,'partition')
    staged={(v['source_id'],v['title']) for v in data['items']}
    require(len(staged)==data['n_complete']==data['n_eligible']==94,'eligible rows')
    with (base/'musdb-roster-pinned').open(encoding='utf-8-sig') as stream:
        roster={v['Track Name']:v['Source'] for v in csv.DictReader(stream)}
    names=('source_id','track','catalog_track','catalog_source','catalog_license','research_terms')
    records=list(old.fields(old.TERMS,names))
    require(staged=={(r[0],r[1]) for r in records},'name or identifier mismatch')
    medley={r[2] for r in records if r[3]=='MedleyDB'}
    dsd={r[2] for r in records if r[3]=='DSD'}
    require(all(r[4:] == ('Restricted','CONTRIBUTOR_RESEARCH_TERMS_UNCONFIRMED')
                for r in records if r[3]=='DSD'),'DSD rights flag')
    require(len(dsd)==54 and len(medley)==summary['measured_ext_keys']==40,'origins')
    short={item['title'] for item in data['ineligible']}
    frames=[short_version(item) for item in data['ineligible']]
    require(len(short)==6 and not short & medley and not short & dsd,'partition of short songs')
    require(short|medley=={k for k,v in roster.items() if v=='MedleyDB'},'complete Medley comparison')
    return dict(panel=old.PREVIOUS,record=RECORD,sha256=RECEIPT,old_sha256=digest(D/'musdb_history.json'),
                historical_subset=data['dataset']['original_subset'],roster=len(titles),
                metadata_complete=len(staged),staging_score_calls=data['metric_calls'],
                later_measured_medley=len(medley),medley_below_30s=len(short),sample_rate=44100,
                min_short_frames=min(frames),max_short_frames=max(frames),
                dsd_permission_unconfirmed=len(dsd),short_or_measured_medley=len(short|medley),
                scope='Only these historical EXT items. Other MUSDB material is not cleared by this check.')


def documents(base):
    tree=read(base/'moises-tree-r24')
    require(tree['sha']==read(base/'moises-doc-r24')['sha']==REV and not tree['truncated'],'revision')
    blobs={item['path']:item['sha'] for item in tree['tree'] if item['type']=='blob'}
    for k,path in GIT.items():
        raw=(base/k).read_bytes()
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[path],path)
    card=(base/'moises-pin-r24').read_text()
    sha,=re.findall(r'SHA256: ([0-9a-f]{64})',card.split('#### MoisesDB\n')[1].split('####')[0])
    require('license_name: cc-by-nc-sa-4.0' in card and
            'Attribution-NonCommercial-ShareAlike 4.0 International' in (base/'moises-license-r24').read_text(),'terms')
    host=(base/'moises-web-r24').read_text()
    require('240 previously unreleased songs by 47 artists' in host and
            'MoisesDB is offered free of charge for non-commercial research use only' in host,'official scope')
    repo=read(base/'moises-hub-r24')
    require(repo['id']=='wearemusicai/moisesdb','owner manifest')
    paths={x['rfilename'] for x in repo['siblings']}
    require(paths==set(blobs) or paths==set(blobs)|{'.gitattributes'},'inventory mismatch')
    require(all(p.endswith(('.py','.md','.toml','.csv')) or p in ('.gitattributes','.gitignore','LICENSE')
                for p in paths),'Hub assets have changed')
    # Parse declarations as data. No third-party package is installed or imported.
    source=ast.parse((base/'moises-default-r24').read_bytes())
    taxonomy,=[ast.literal_eval(v.value) for v in source.body if isinstance(v,ast.Assign)
               and isinstance(v.targets[0],ast.Name) and v.targets[0].id=='taxonomy']
    require('background vocals' in taxonomy['vocals'] and 'human choir' in taxonomy['vocals'],'voice taxonomy')
    methods=ast.parse((base/'moises-track-r24').read_bytes())
    calls={node.name:{c.func.id for c in ast.walk(node) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name)}
           for node in ast.walk(methods) if isinstance(node,ast.FunctionDef)}
    require('pad_and_mix' in calls['audio'] and 'trim_and_mix' in calls['stem_mixture'],'mix convention')
    metadata=read(base/'moises-md-r24')
    require('PQ' in [v['name'] for v in metadata['cardData']['dataset_info']['features']],'schema change')
    return dict(source_commit=REV,github_files=len(blobs),hub_revision=repo['sha'],hub_files=len(paths),
                hub_code_and_metadata_only=True,publisher_sha256_not_downloaded=sha,
                archive_verified=False,artist_count_as_reported=47,tracks_as_reported=240,
                secondary_metadata_schema_only=True,third_party_rows_read=False,
                download_or_contact_requested=False)


def audit():
    check()
    base=LOCAL.parent/'sources'
    with (D/'source_checks.csv').open() as stream:
        registered={row['id']:row for row in csv.DictReader(stream)}
    hashes={k:digest(base/k) for k in FILES}
    for k,h in hashes.items():
        require(registered[k]['sha256']==h and int(registered[k]['bytes'])==(base/k).stat().st_size,k)
        if k in GIT:
            require(registered[k]['url']=='https://raw.githubusercontent.com/moises-ai/moises-db/'+REV+'/'+GIT[k],k)
    return dict(stage='metadata_only',inputs=hashes,ext=history(base),moises=documents(base),
                selected=False,license_cleared=False,media_opened=False,new_scores=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--record',action='store_true')
    arg=p.parse_args()
    out=audit()
    if arg.record and not OUT.exists():
        save(OUT,out)
    require(read(OUT)==out,'receipt differs')
    print(digest(OUT),out['ext']['short_or_measured_medley'],out['moises']['hub_files'])

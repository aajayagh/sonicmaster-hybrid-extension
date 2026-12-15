"""One-off relocation for work that did not start. Never copy data or reassign a remote job."""
import fcntl
import os
import sys
import traceback
from pathlib import Path

import requests
from scripts.v37.pool_contract import READER, DATASET
from scripts.v37.remote import authenticate, check, listing, now, PRIMARY, state
from .access import change
from .common import CACHE, D, log, read, save
from .round08 import LOCAL, PROOF, VAL, audit, job, protocol, reassignment, receipt, recovered


def absent(api,ref,roster):
    assert ref not in roster
    try:
        state(api,ref)
    except requests.HTTPError as e:
        assert e.response.status_code in (403,404)
        return e.response.status_code
    raise ValueError('Remote version present')


def move(key):
    _,spec=protocol(True)
    target={'capture3':READER,'part0':'doanemily','part4':'nthkhanh'}[key]
    assert not reassignment(key) and target in spec['compute']['owners']
    old=job(key)
    assert old['owner']==PRIMARY and not (LOCAL/'submitted'/old['slug']).exists()
    assert not (LOCAL/'collected'/key).exists()
    owner=authenticate(PRIMARY)
    roster=listing(owner)
    code=absent(owner,old['ref'],roster)
    details={}
    if key=='capture3':
        pin=audit(key)
        failures=[]
        for path,ticket in [('rate-limited',receipt(key)),('rate-limited-again',recovered(key))]:
            item=read(LOCAL/path/old['slug'])
            assert item['http']==429 and item['job_sha']==pin['sha']==read(ticket)['job_sha']
            failures.append(dict(time=read(ticket)['time'],http=429,ref=old['ref']))
        details.update(sha=pin['sha'],rejections=failures)
    else:
        assert not receipt(key).exists() and not (LOCAL/'pins'/(key+'.json')).exists()
        assert reassignment('capture3')
        details['reason']='Prior primary capacity refusal. Partition has not been built or submitted.'
    other=authenticate(target)
    dest=old['slug'][:-1]+'2' if key=='capture3' else old['slug']
    assert target+'/'+dest not in listing(other)
    save(LOCAL/'allocation'/(key+'.json'),dict(key=key,time=now(),original_ref=old['ref'],
         original_owner=PRIMARY,owner=target,protocol=PROOF,absent_status=code,**details))
    print('Unstarted assignment',key,job(key)['owner'])


def permission(action):
    _,spec=protocol(True)
    assert reassignment('capture3')['owner']==READER and DATASET==VAL
    assert audit('capture3')['sha']==reassignment('capture3')['sha']
    verified=read(CACHE/'val560-transfer/verified.json')
    assert spec['inputs']['val560']==verified['manifest_sha256']
    old=read(CACHE/('revoked-val560-'+READER+'.json'))
    assert old['reader']==READER and old['action']=='grant' and old['private'] and not old['preexisting']
    import json
    records=[json.loads(line) for line in (D.parent/'v37/ACCESS.jsonl').read_text().splitlines() if line]
    history=[v for v in records if v.get('reader')==READER and v.get('dataset')==old['dataset']
             and v.get('owner')==PRIMARY and v.get('phase')=='verified' and v.get('action') in ('grant','revoke')]
    assert history[-1]['action']=='revoke' and not history[-1]['expected_access']
    assert old['owner']+'/'+old['dataset']==VAL
    def marker(user,op):
        return LOCAL/'val-access'/(user+'-'+op+'.json')
    def record(user,op,**fields):
        r=dict(reader=user,action=op,scope='validation',role='READER',private=True,resource=VAL,
               manifest=verified['manifest_sha256'],time=now(),run_id='r08',protocol=PROOF,**fields)
        save(marker(user,op),r)
        log(D/'ACCESS.jsonl',r)
    if action in ('grant','revoke'):
        change(READER,action=='grant',marker=marker,record=record,validation=True)
        return
    assert action in ('readback','denied')
    assert marker(READER,'grant' if action=='readback' else 'revoke').is_file()
    try:
        files=authenticate(READER).dataset_list_files(VAL,page_size=100).files
    except requests.HTTPError as e:
        code=e.response.status_code
        assert action=='denied' and code in (403,404)
        record(READER,'denied',can_read=False,http=code)
        print('Validation access denied',code)
        return
    assert action=='readback'
    manifest=CACHE/'val560-transfer'/VAL.split('/')[1]/'pool_val560.json'
    assert any(v.name==manifest.name and v.total_bytes==manifest.stat().st_size for v in files)
    record(READER,'readback',can_read=True)
    print('Private validation manifest visible to assigned worker')


if __name__=='__main__':
    check()
    os.umask(0o077)
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if sys.argv[1]=='move':
                move(sys.argv[2])
            else:
                permission(sys.argv[1])
        except Exception as error:
            print(type(error).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(error.__traceback__)][-5:],
                  getattr(getattr(error,'response',None),'status_code',None))
            sys.exit(1)

"""Verify only the temporary SC203 private readers' loss of dataset access."""
from .remote import check,OWNER,FOLD_READERS,PRIMARY,authenticate,ROOT,CACHE,now
import json,sys
def main(scope="crop"):
    check()
    assert OWNER in FOLD_READERS
    api=authenticate(OWNER)
    if scope=='crop':
        ref=PRIMARY+'/sc203-v5-c3-clean-5s'
        suffix=OWNER
    elif scope=='seed':
        from .pool_contract import READER
        assert OWNER==READER
        ref,suffix=PRIMARY+'/sc203-v5-c3-clean-5s','seed-'+OWNER
    elif scope=='repval':
        from .pool_contract import READER,DATASET
        assert OWNER==READER
        ref,suffix=DATASET,'repval-'+OWNER
    elif scope=='val560':
        from .pool_contract import CODEC_READER,READER,DATASET
        assert OWNER in (READER,CODEC_READER)
        ref,suffix=DATASET,'val560-'+OWNER
    else:
        raise ValueError('Unknown grant')
    # grant.py archives the original grant marker. The owner records revocation in the journal.
    grant=json.loads((CACHE/f'revoked-{suffix}.json').read_bytes())
    assert grant['reader']==OWNER and grant['owner']+'/'+grant['dataset']==ref
    assert grant['action']=='grant' and grant['phase']=='verified' and not grant['preexisting']
    rows=[json.loads(line) for line in (ROOT/'docs/v37/ACCESS.jsonl').read_text().splitlines() if line.strip()]
    events=[r for r in rows if r.get('reader')==OWNER and r.get('dataset')==grant['dataset']
            and r.get('owner')==PRIMARY and r.get('phase')=='verified' and r.get('scope')==grant.get('scope')]
    assert len(events)>=2 and events[-2]==grant
    proof=events[-1]
    assert proof['action']=='revoke' and proof['expected_access'] is False
    assert proof['metadata_sha256']==grant['metadata_sha256'] and proof['private'] is True
    try:
        api.dataset_list_files(ref,page_size=1)
    except Exception as e:
        status=getattr(getattr(e,'response',None),'status_code',None)
        if status not in (403,404):raise SystemExit('Unconfirmed: '+type(e).__name__) from None
        result=dict(ref=ref,time=now(),account=OWNER,action='reader_check',http=status,can_list=False)
        with (ROOT/'docs/v37/ACCESS.jsonl').open('a') as f:print(json.dumps(result),file=f)
        print('REVOKED, read denied',OWNER,status)
        return
    raise RuntimeError('Read still possible, recheck privacy and role')
if __name__=='__main__':main(*sys.argv[1:])

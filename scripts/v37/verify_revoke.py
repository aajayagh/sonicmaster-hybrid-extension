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
    elif scope=='val560':
        from .pool_contract import CODEC_READER,READER,DATASET
        assert OWNER in (READER,CODEC_READER)
        ref,suffix=DATASET,'val560-'+OWNER
    else:
        raise ValueError('Unknown grant')
    proof=json.loads((CACHE/f'revoked-{suffix}.json').read_bytes())
    assert proof['owner']+'/'+proof['dataset']==ref and proof['action']=='revoke'
    try:
        info=api.dataset_list_files(ref,page_size=1)
    except Exception as e:
        status=getattr(getattr(e,'response',None),'status_code',None)
        if status not in (403,404):raise SystemExit('Unconfirmed: '+type(e).__name__) from None
        result=dict(ref=ref,time=now(),account=OWNER,action='reader_check',http=status,can_list=False)
        with (ROOT/'docs/v37/ACCESS.jsonl').open('a') as f:print(json.dumps(result),file=f)
        print('REVOKED, read denied',OWNER,status)
        return
    raise RuntimeError('Read still possible, recheck privacy and role')
if __name__=='__main__':main(*sys.argv[1:])

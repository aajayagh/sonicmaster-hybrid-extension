"""Verify only the temporary SC203 crop readers' loss of dataset access."""
from .remote import check,OWNER,FOLD_READERS,PRIMARY,authenticate,ROOT,CACHE,now
import json
def main():
    check()
    assert OWNER in FOLD_READERS and (CACHE/f'revoked-{OWNER}.json').is_file()
    api=authenticate(OWNER)
    ref=PRIMARY+'/sc203-v5-c3-clean-5s'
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
if __name__=='__main__':main()

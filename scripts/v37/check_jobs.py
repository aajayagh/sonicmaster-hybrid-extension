"""One API read of SC203 receipts. Print only progress and sanitized failure lines."""
import re,sys
from .remote import check, CACHE, authenticate, OWNER, output_pages, state
check()
api=authenticate(OWNER)
for r in sorted((CACHE/'receipts').iterdir()):
    if sys.argv[1:] and not any(w in r.name for w in sys.argv[1:]):continue
    ref=OWNER+'/'+r.name
    try:
        status=state(api,ref)
        print(r.name,status,flush=True)
        if status=='ERROR':
            page=next(output_pages(api,ref))
            import json
            items=json.loads(page.log)
            logs='\n'.join(item.get('data','') for item in items)
            for line in [s for s in logs.splitlines() if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError',s)][-9:]:
                if not re.search('kaggle_access|[Tt]oken|secret|[Kk]ey=|https?:|KGAT|password',line):print(line[:190])
    except Exception as e:print(r.name,type(e).__name__)

"""Report only completion status, saved result names and safe progress counters."""
from .remote import *
from .pull import get
from .inputs import receipt
if __name__=='__main__':
    check()
    api=authenticate(OWNER)
    for s in sys.argv[1:]:
        slug='sc203-v37-'+s
        ref=OWNER+'/'+slug
        st=state(api,ref)
        print(now(),s,st,flush=True)
        p=next(output_pages(api,ref))
        print(len(p.files),'first page', [t.file_name for t in p.files[:3]])
        print(re.findall(r'Validation references: [0-9/]+ Parquet files, [0-9/]+ FLACs|Precompute \w+: [\d/]+|[A-Za-z0-9_]+ Ep [0-9/]+|Render [01] [0-9]+ of 560|OOF [0-9/]+|PQ [a-z0-9_]+ [0-9/]+|[a-zA-Z]+Error\b',str(p.log))[-3:])
        if st=='COMPLETE':
            files=get(api,slug,r'(c3b_references|parity[01]|receipt|trained|audit|smoke|control_summary|outcome|c3b_A1_selection|summary|manifest|protocol|validation|source_stats|folds|pareto|decision|diagnostics|signals|risk|env_trace|seed|result|codec_parity|corruptions|c5|env_result|blind_result|failed_parity)\.json$|\.csv$|\.png$|clips.jsonl$')
            for f in files:
                if f.name=='c3b_references.json':
                    assert json.loads(f.read_bytes())==json.loads(receipt())
                    print('reference matches all locked files')
                if f.name in ['parity0.json','parity1.json']:
                    print({k:(v['passed'],max(map(abs,v['guard_delta'].values())),v['mean_pq_delta']) for k,v in json.loads(f.read_text())['arms'].items()})

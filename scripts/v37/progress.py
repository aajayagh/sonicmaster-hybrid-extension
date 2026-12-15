"""Read bounded SDK log streams. Output only approved numeric counters or error types."""
from .remote import *
from threading import Thread
def progress(api,slug):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelSessionLogsStreamRequest
    q=ApiGetKernelSessionLogsStreamRequest()
    q.kernel_slug=slug
    q.user_name=OWNER
    q.wait_for_logs_url_seconds=2
    found=[]
    regex=r'PCM16 loss [0-9]+|M1 loss r[0-9.]+ [0-9]+|M2 loss [0-9]+|Seed render [0-9]+|Verified 1200 Val files and all score dependencies|Verified (?:audiobox_checkpoint.pt|630k-audioset-best.pt|roberta_config.json)|Independent render [0-9]+|ind_column_[0-3] spectral [0-9/]+|(?:EnvA0|M1|Blind|M3 features|O3|Full songs|codec) [0-9]+|Teacher (?:inputs|c5) [0-9]+ [0-9]+|M3 capture [0-9]+/560|C3b CLAP: [a-zA-Z0-9_.]+|Validation references: [0-9/]+ Parquet files, [0-9/]+ FLACs|Precompute \w+: [\d/]+|[a-zA-Z0-9_]+ Ep [0-9/]+|Render [01] [0-9]+ of 560|OOF [0-9/]+|PQ [a-zA-Z0-9_.]+ [0-9/]+|\w+ spectral [0-9/]+|[A-Za-z]+Error\b|Clean radar complete|Verified all C3 hashes|[0-9]+ files|[0-9]+/[0-9]+|[0-9]+\.parquet|[0-9]+s elapsed'
    if slug=='sc203-v37-seedeval3-r2':
        regex+=r'|\b(?:all|reverb|non_reverb|single|double|triple) [0-9]{1,3}\b'
    if slug=='sc203-v37-c5-r1':
        regex+=r'|Verified full input cohort c5 50|\bc5 (?:20|40)\b'
    def get():
        try:
            with api.build_kaggle_client() as client:
                r=client.kernels.kernels_api_client.get_kernel_session_logs_stream(q)
                for line in r.iter_lines(chunk_size=128):
                    found.extend(re.findall(regex,line.decode(errors='ignore')))
        except Exception as e:found.append(type(e).__name__)
    worker=Thread(target=get,daemon=True)
    worker.start()
    worker.join(5)
    print(slug,found[-6:],flush=True)
if __name__=='__main__':
    check()
    api=authenticate(OWNER)
    for slug in sys.argv[1:]:
        assert re.fullmatch(r'[a-z0-9-]+',slug)
        progress(api,'sc203-v37-'+slug)

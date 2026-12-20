AIR_SPEC={'AIR_1_4/air_binaural_lecture_0_1_4.mat': {'partition': 'calibration', 'legacy_id': '18d1e2b8eb0a71e58ae9d54ac656b04da52585b0d9e662c10f8b48da2c7ff5f8'}, 'AIR_1_4/air_binaural_lecture_1_1_6.mat': {'partition': 'calibration', 'legacy_id': '1adb1adf74e6d16445e41d1afd1a808e7da93b8c170a34d1c69effb25bf18cb6'}, 'AIR_1_4/air_binaural_meeting_1_1_2.mat': {'partition': 'calibration', 'legacy_id': '11cb4324c6e49c54a64f8d1f742b6e4c4333550e505a93e5b4e2ff7be4012e95'}, 'AIR_1_4/air_binaural_aula_carolina_0_1_6_90_3.mat': {'partition': 'fit', 'legacy_id': '0121dc775da4c3a4866aa601829ccf69284094757ef3d9b14ead26112eed4add'}, 'AIR_1_4/air_binaural_stairway_1_1_2_0.mat': {'partition': 'fit', 'legacy_id': '0395a669b49df69517e82f2516c12e7be7ae3fd56c0a87f04e54464a5ab2acaf'}, 'AIR_1_4/air_binaural_booth_0_1_2.mat': {'partition': 'fit', 'legacy_id': '084006c2d5ccd543ff512279c3f4d368d58c8fbec81912934d104e8a60d8170b'}, 'AIR_1_4/air_binaural_office_0_0_3.mat': {'partition': 'fit', 'legacy_id': '07ecdc5f1de91dff5419342e4005f56892ad2c20f510ddb729bcf6a5f4d54574'}, 'AIR_1_4/air_binaural_booth_1_0_3.mat': {'partition': 'fit', 'legacy_id': '0a1f7b075d156ecda8ac2b0dde431491a628cbd1d63805e11251c4e4e6770ced'}, 'AIR_1_4/air_binaural_lecture_1_1_2.mat': {'partition': 'fit', 'legacy_id': '0de297487ccbf84c6fd72f5e7781a205b505fc1b061faa03c4fb7eacec6c7257'}, 'AIR_1_4/air_binaural_meeting_1_0_1.mat': {'partition': 'validation', 'legacy_id': '1f6dc521a571ef1e2bed824b26db4425e5530a155ffa81e9afd49641aaf29c05'}, 'AIR_1_4/air_binaural_stairway_0_1_2_45.mat': {'partition': 'validation', 'legacy_id': '1d1270bf547e96c537c1561301e2d7ec80522d003e75b48545b72011938b1b75'}, 'AIR_1_4/air_binaural_aula_carolina_1_1_7_90_3.mat': {'partition': 'validation', 'legacy_id': '205ea02722021356c9b3b4fcecfb7aaf8b5ff1acccea3348f62acbf0e440ed4a'}}
# Rebuild the named measured IRs used by the actual source run. WAV container metadata is not a selection key.
print('[AIR START] importing decoder',flush=True)
import urllib.request, numpy as np, soundfile as sf, io, time
from scipy.io import loadmat
def decode_air_mat(data):
    doc=loadmat(io.BytesIO(data),squeeze_me=True,struct_as_record=False)
    assert 'h_air' in doc
    a=np.asarray(doc['h_air'])
    if a.ndim==1:a=a[:,None]
    elif a.ndim==2 and a.shape[0] in (1,2) and a.shape[1]>=64:a=a.T
    a=np.ascontiguousarray(a,np.float64)
    assert a.ndim==2 and a.shape[1] in (1,2) and len(a)>=64 and np.isfinite(a).all() and np.any(a!=0)
    found=[]
    for obj in (doc,doc.get('air_info'),doc.get('AIR_info')):
        if obj is None:continue
        for k in ('fs','Fs','FS','fs_air','Fs_air','samplerate','sample_rate','sampling_rate','SamplingRate'):
            v=obj.get(k) if isinstance(obj,dict) else getattr(obj,k,None)
            if v is None:continue
            q=np.asarray(v)
            if q.size==1 and q.dtype.kind in 'iuf':
                u=float(q.item());assert np.isfinite(u) and u==int(u)
                found.append(int(u))
    assert len(set(found))<=1
    fs=found[0] if found else 48000
    assert 44100<=fs<=384000
    return a,fs
def prepare_air_pinned(spec,archive_override):
    folder=work/'D029_AIR';folder.mkdir(exist_ok=True)
    target=folder/'pinned_measured_rirs.json'
    sig=sha_bytes(json.dumps(spec,sort_keys=True).encode())
    if target.exists():
        m=json.loads(target.read_bytes())
        if m['contract']==sig and len(m['rirs'])==len(spec) and {r['source'] for r in m['rirs']}==set(spec) and all((folder/r['path']).is_file() and sha_bytes((folder/r['path']).read_bytes())==r['sha256'] for r in m['rirs']):
            print('[AIR LOCAL REUSE]',len(m['rirs']));return str(target)
    base=Path(archive_override) if archive_override else root
    raw={}
    # One walk, not 12 recursive glob scans. Default discovery is deliberately bounded;
    # explicit AIR_ARCHIVE_OVERRIDE may point to any nested unpacked AIR folder or ZIP.
    wanted={Path(tag).name:tag for tag in spec}
    assert len(wanted)==len(spec)
    archives=[]
    if archive_override and not base.exists():
        raise FileNotFoundError(f"AIR_ARCHIVE_OVERRIDE does not exist: {base}")
    if base.is_dir():
        print('[AIR DISCOVERY] scanning once:',base,flush=True)
        scanned=0
        skip={'cache','cases','runtime','ground_truth','models','weights','checkpoints','score_audio','score_parts','units','listening','__pycache__','.git'}
        for folder_path,dirs,files in os.walk(base,followlinks=False):
            scanned+=1
            here=Path(folder_path)
            if not archive_override:
                # ResearchBank and Restoration64 contain large trees unrelated to AIR.
                if 'RESEARCHBANK_COMPLETE.json' in files or 'restoration64_manifest.json' in files:
                    dirs[:]=[]
                elif len(here.relative_to(base).parts)>=7:
                    dirs[:]=[]
                else:
                    dirs[:]=[d for d in dirs if d.lower() not in skip]
            for name in files:
                p=here/name
                if name in wanted:
                    tag=wanted[name]
                    assert p.stat().st_size<32*1024**2
                    b=p.read_bytes()
                    if tag in raw:assert raw[tag]==b,'Multiple conflicting AIR files'
                    raw[tag]=b
                elif name.lower().startswith('air_database_release_1_4') and name.lower().endswith('.zip'):
                    archives.append(p)
            if scanned%250==0:print('[AIR DISCOVERY]',scanned,'directories,',len(raw),'MAT matches',flush=True)
        print('[AIR DISCOVERY DONE]',scanned,'directories,',len(raw),'MAT matches,',len(archives),'archives',flush=True)
    elif base.is_file():
        archives=[base]
    if set(raw)!=set(spec):
        def ingest(zp):
            with zipfile.ZipFile(zp) as z:
                for e in z.infolist():
                    if e.is_dir() or Path(e.filename).name.startswith('._'):continue
                    for tag in spec:
                        if Path(e.filename).name==Path(tag).name:
                            assert e.file_size<32*1024**2
                            b=z.read(e)
                            if tag in raw:assert raw[tag]==b
                            raw[tag]=b
        paths=sorted(set(archives))
        for p in paths:ingest(p)
        if set(raw)!=set(spec) and not archive_override:
            zpath=folder/'air_database_release_1_4.zip'
            if not zpath.exists() or not zipfile.is_zipfile(zpath):
                tmp=zpath.with_suffix('.part')
                print('[AIR] OpenSLR 20 • v1.4 • original MATLAB files',flush=True)
                for retry in range(3):
                    try:
                        with urllib.request.urlopen('https://www.openslr.org/resources/20/air_database_release_1_4.zip',timeout=45) as stream,tmp.open('wb') as dst:
                            total=int(stream.headers.get('Content-Length') or 0)
                            started=time.monotonic();last=started;n=0
                            while True:
                                data=stream.read(1024*1024)
                                if not data:break
                                dst.write(data);n+=len(data);now=time.monotonic()
                                if now-last>=10:
                                    print('[AIR DOWNLOAD]',round(n/2**20,1),'MiB',f'{100*n/total:.1f}%' if total else '',flush=True);last=now
                                if now-started>600:raise TimeoutError('AIR download exceeded 10 min')
                            if total and n!=total:raise IOError('Truncated AIR download')
                            print('[AIR DOWNLOAD COMPLETE]',round(n/2**20,1),'MiB',flush=True)
                        assert zipfile.is_zipfile(tmp)
                        os.replace(tmp,zpath);break
                    except Exception as e:
                        tmp.unlink(missing_ok=True)
                        print('[AIR DOWNLOAD ERROR]',retry+1,repr(e),flush=True)
                        if retry==2:raise
                        time.sleep(3)
            ingest(zpath)
    assert set(raw)==set(spec),('Missing measured IRs. Use the original AIR archive or MAT folder.',sorted(set(spec)-set(raw)))
    items=[];seen=set()
    for tag,b in sorted(raw.items()):
        print('[AIR DECODE]',tag,flush=True)
        row=spec[tag];a,rate=decode_air_mat(b)
        signal_hash=sha_bytes(a.astype('<f8').tobytes()+str(rate).encode()+str(a.shape).encode())
        assert signal_hash not in seen;seen.add(signal_hash)
        fn=signal_hash+'.wav'
        tmp=folder/(fn+'.part')
        sf.write(tmp,a,rate,format='WAV',subtype='DOUBLE')
        data=bytearray(tmp.read_bytes())
        # Make the optional PEAK metadata timestamp invariant without changing sample data.
        offset=12
        assert data[:4]==b'RIFF' and data[8:12]==b'WAVE'
        while offset+8<=len(data):
            length=int.from_bytes(data[offset+4:offset+8],'little')
            if data[offset:offset+4]==b'PEAK' and length>=8:data[offset+12:offset+16]=bytes(4)
            offset+=8+length+length%2
        tmp.write_bytes(data);os.replace(tmp,folder/fn)
        q,rate2=sf.read(folder/fn,dtype='float64',always_2d=True)
        assert rate==rate2 and np.array_equal(q,a)
        items.append(dict(path=fn,sha256=sha_bytes(data),signal_sha256=signal_hash,source_sha256=sha_bytes(b),source=tag,partition=row['partition'],legacy_id=row['legacy_id'],license='AIR project license as recorded in source report',measured=True,samplerate=rate))
    tmp=target.with_suffix('.part');tmp.write_text(json.dumps(dict(contract=sig,rirs=items),indent=2));os.replace(tmp,target)
    return str(target)
RIR_MANIFEST=prepare_air_pinned(AIR_SPEC,AIR_ARCHIVE_OVERRIDE)
print('[AIR VERIFIED]',len(AIR_SPEC),'matches by historical member name. Workers verify input and reference waveforms.')

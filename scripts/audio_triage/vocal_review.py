"""Select six-second listening examples using YAMNet scores on the clean clip."""
import argparse
import ast
import hashlib
import html
import json
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from core import ROOT, OUT, db, load_audio, np, rms, save, sf, signal

DEST = ROOT / 'outputs/audio_vocal_review_20261111'
MODEL = OUT / 'yamnet.tflite'
DETECT = OUT / 'yamnet_vocal'
STEM_MODEL = OUT / 'Kim_Vocal_2.onnx'
STEM_CACHE = OUT / 'kim_vocal_confirmation'
BRANCHES = ('clean', 'input', 'sonicmaster')
RATE = 44100
STEP = 7680
WINDOW = 15600
COUNT = 11
THRESHOLD = 0.08
MIN_HITS = 4
MIN_PEAK = .14
MODEL_URL = 'https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite'
STEM_URL = 'https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/Kim_Vocal_2.onnx'


def groups():
    evaluator = ROOT / 'SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py'
    syntax = ast.parse(evaluator.read_text(encoding='utf-8'))
    return next(ast.literal_eval(node.value) for node in syntax.body
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                t.id == 'DEGRADATION_GROUPS' for t in node.targets))


def init_worker():
    from ai_edge_litert.interpreter import Interpreter
    global interpreter, input_info, output_info, voice_ids, model_hash
    interpreter = Interpreter(model_path=str(MODEL), num_threads=1)
    interpreter.allocate_tensors()
    input_info, = interpreter.get_input_details()
    output_info = next(x for x in interpreter.get_output_details() if x['shape'][-1] == 521)
    assert int(np.prod(input_info['shape'])) == WINDOW
    with zipfile.ZipFile(MODEL) as z:
        labels = z.read('yamnet_label_list.txt').decode().splitlines()
    voice_ids = [labels.index(x) for x in ('Singing', 'Choir', 'Yodeling', 'Chant', 'Mantra', 'Rapping')]
    model_hash = hashlib.sha256(MODEL.read_bytes()).hexdigest()


def init_stem_worker():
    import onnxruntime as ort
    init_worker()
    global separator, stem_hash
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    separator = ort.InferenceSession(str(STEM_MODEL), options, providers=['CPUExecutionProvider'])
    stem_hash = hashlib.sha256(STEM_MODEL.read_bytes()).hexdigest()


def separate_vocals(y):
    """MDX input is a centered Hann STFT with stereo real/imag channels."""
    n_fft, hop, bands, frames = 7680, 1024, 3072, 256
    length = hop * (frames - 1)
    taper = signal.windows.hann(n_fft, sym=False).astype('float32')
    padded = np.pad(y[:length].T, ((0,0),(n_fft//2,n_fft//2)), mode='reflect')
    blocks = np.lib.stride_tricks.sliding_window_view(padded,n_fft,axis=-1)[:,::hop]
    from scipy.fft import rfft, irfft
    spec = rfft(blocks*taper,axis=-1).transpose(0,2,1)
    reduced = spec[:,:bands]
    packed = np.stack([reduced.real,reduced.imag],axis=1).reshape(1,4,bands,frames).astype('float32')
    packed[:,:,:3] = 0
    result, = separator.run(None,{separator.get_inputs()[0].name:packed})
    result = result.reshape(2,2,bands,frames)
    spec = np.zeros((2,n_fft//2+1,frames),dtype=np.complex64)
    spec[:,:bands] = result[:,0] + 1j*result[:,1]
    blocks = irfft(spec.transpose(0,2,1),n=n_fft,axis=-1)*taper
    stem = np.zeros_like(padded)
    denom = np.zeros(padded.shape[-1],dtype='float32')
    for i in range(frames):
        a = i*hop
        stem[:,a:a+n_fft] += blocks[:,i]
        denom[a:a+n_fft] += taper*taper
    a = n_fft//2
    return (1.009 * stem[:,a:a+length] / denom[a:a+length]).T


def score_frames(mono):
    values = []
    for start in range(0, len(mono) - WINDOW + 1, STEP):
        frame = mono[start:start + WINDOW].reshape(input_info['shape'])
        interpreter.set_tensor(input_info['index'], frame.astype('float32'))
        interpreter.invoke()
        output = interpreter.get_tensor(output_info['index']).reshape(-1)
        values.append(float(max(output[voice_ids])))
    return values


def score(asset):
    key = asset['sha256']
    path = DETECT / (key + '.json')
    if path.is_file():
        old = json.loads(path.read_text())
        if old['model_sha256'] == model_hash:
            return key, old
    y, _ = load_audio(asset)
    mono = signal.resample_poly(y.mean(axis=1), 160, 441)
    result = {'scores':score_frames(mono), 'model_sha256': model_hash}
    save(path, result)
    return key, result


def verify_stem(job):
    asset, scores = job
    key = asset['sha256']
    path = STEM_CACHE/(key+'.json')
    if path.exists():
        old = json.loads(path.read_text())
        if old['stem_sha256']==stem_hash and old['model_sha256']==model_hash:
            return key,old
    y,_ = load_audio(asset)
    # Use the best mix-score window as a proposal, then independently check the vocal stem.
    starts = [i for i in range(len(scores)-COUNT+1) if i*STEP/16000+6<=len(y)/RATE-.06]
    i = max(starts,key=lambda i:sum(scores[i:i+COUNT]))
    a = round(i*STEP*RATE/16000)
    snippet = y[a:a+6*RATE]
    stem = separate_vocals(snippet)
    mix_rms = rms(snippet[:len(stem)])
    vocal_rms = rms(stem)
    mono = signal.resample_poly(stem.mean(axis=1),160,441)
    # Bring a candidate stem to a usable level while keeping the original energy ratio separately.
    mono = mono*min(.10/max(rms(mono),1e-9),.98/max(float(np.max(np.abs(mono))),1e-9))
    values = score_frames(mono)[:COUNT]
    result = {'start':a/RATE,'frame_scores':values,
              'stem_to_mix_db':float(db(vocal_rms)-db(mix_rms)),
              'stem_sha256':stem_hash,'model_sha256':model_hash}
    save(path,result)
    return key,result


def allocate(pool, quotas):
    # Assign scarce metrics first and prefer examples with only the target degradation.
    # The same variant is used once and a source is used at most once per metric.
    used_ids, used_sources, chosen = set(), Counter(), []
    for metric in sorted(quotas, key=lambda m: len({x[0]['source_id'] for x in pool[m]}) / quotas[m]):
        sources = set()
        for _ in range(quotas[metric]):
            eligible = [(r, w) for r, w in pool[metric]
                        if r['sample_id'] not in used_ids and r['source_id'] not in sources]
            if not eligible:
                raise RuntimeError(f'Not enough vocal examples for {metric}: {len(sources)}/{quotas[metric]}')
            r, window = min(eligible, key=lambda rw: (
                len(rw[0]['degradations_specifics']), used_sources[rw[0]['source_id']],
                -rw[1]['hits'], -rw[1]['mean'], rw[0]['sample_id']))
            used_ids.add(r['sample_id'])
            sources.add(r['source_id'])
            used_sources[r['source_id']] += 1
            chosen.append((metric, r, window))
    return chosen


def render(metric, meta, window, row, eq):
    sid = meta['sample_id']
    a = round(window['start'] * RATE)
    b = a + RATE * 6
    wav = {branch:load_audio(row['assets'][branch])[0][a:b] for branch in BRANCHES}
    assert all(len(y) == RATE * 6 for y in wav.values())
    levels = {k:float(db(rms(y))) for k,y in wav.items()}
    gains = {k:10**((-23-level)/20) for k,level in levels.items()}
    peak = max(float(np.max(np.abs(y)))*gains[k] for k,y in wav.items())
    headroom = min(1,10**(-3/20)/max(peak,1e-9))
    for k,y in wav.items():
        sf.write(DEST/'audio'/f'{sid}_{k}_raw.wav',y,RATE,subtype='PCM_16')
        sf.write(DEST/'audio'/f'{sid}_{k}_matched.wav',y*gains[k]*headroom,RATE,subtype='PCM_16')
    tracking = meta['degradation_tracking']
    effects = [f'{k} ({v[0]})' + (f' ×{v[1][0]:g} sau chuẩn hóa peak' if v[0]=='volume' else '')
               for k,v in tracking.items() if v]
    if meta.get('hidden_clipping',[False])[0]:
        effects.append(f"Clipping bổ sung ×{meta['hidden_clipping'][1]}")
    return {
        'sample_id':sid,'source_id':row['source_id'],'cohort':'EQ' if metric in eq else metric,
        'metric':metric,'genre':row['genre'],'start':a/RATE,'end':b/RATE,'pq':row['pq'],
        'event':{'kind':'singing','start':a/RATE,'end':b/RATE},
        'degradation_text':'Input: '+', '.join(effects)+'.','degradation_tracking':tracking,
        'prompt':meta['prompt'],'vocal_detection':window,
        'selection_note':f'Metric chọn mẫu: {metric}. Sau khi tách stem từ clean, {window["hits"]}/{COUNT} cửa sổ con vượt ngưỡng YAMNet. RMS stem so với clean: {window["stem_to_mix_db"]:.1f} dB.',
        'levels':{'rms_dbfs':levels,'input_delta_db':levels['input']-levels['clean'],
                  'output_delta_db':levels['sonicmaster']-levels['clean']},
        'gain_db':{k:float(db(g*headroom)) for k,g in gains.items()},
    }


def publish_batch(chosen, inventory, eq, metrics, checked, total, parent, number, receipts):
    global DEST
    DEST = parent/f'bo_{number:02d}'
    (DEST/'audio').mkdir(parents=True,exist_ok=True)
    cards = []
    for metric,meta,window in chosen:
        card = render(metric,meta,window,inventory[meta['sample_id']],eq)
        card['metrics'] = meta['degradations_specifics']
        cards.append(card)
        if len(cards)%50==0 or len(cards)==len(chosen):
            print(f'Pack {number:02d}: WAV {len(cards)}/{len(chosen)}',flush=True)
    counts = {k:sum(k in c['metrics'] for c in cards) for k in metrics if k not in eq}
    counts = {'EQ':sum(any(m in eq for m in c['metrics']) for c in cards),**counts}
    payload = {
        'deck':'vocal','review_id':f'vocal-extra-{number:02d}','cards':cards,
        'eq_metrics':eq,'scanned':checked,'expected':total,
        'filters':[[k,f'{k} ({v})'] for k,v in counts.items() if v],
        'description':f'Bộ bổ sung {number:02d} gồm {len(cards)} input, mỗi input một đoạn 6 giây. '
                      'Các thẻ ghi suy hao của input và kết quả phát hiện giọng hát trên bản clean.',
    }
    save(DEST/'review_data.json',{**payload,'selection':{
        'scanned':checked,'expected':total,'model_url':MODEL_URL,'stem_model_url':STEM_URL,
        'threshold':THRESHOLD,'min_peak':MIN_PEAK,'min_hits':MIN_HITS,
        'min_stem_to_mix_db':-24,'requires_adjacent_hits':True,
    }})
    template = (Path(__file__).parent/'review_template.html').read_text(encoding='utf-8')
    (DEST/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    receipts.append({'directory':DEST.name,'count':len(cards),'ids':[c['sample_id'] for c in cards]})
    print(f'Pack {number:02d} ready: {len(cards)} clips',flush=True)


def publish_catalog(parent, receipts, checked, total, complete=False):
    save(parent/'catalog.json',{'checked':checked,'expected':total,'complete':complete,'packs':receipts})
    count = sum(p['count'] for p in receipts)
    entries = ''.join(f'<li><a href="{html.escape(p["directory"])}/index.html">Bộ {i:02d} · {p["count"]} đoạn</a></li>'
                      for i,p in enumerate(receipts,1))
    status = 'Đã hoàn tất' if complete else 'Đang bổ sung'
    page = ('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Các bộ nghe giọng hát</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>body{font:17px system-ui;max-width:700px;margin:3rem auto;padding:0 1rem}li{margin:1rem 0}</style>'
            '<h1>Các bộ nghe giọng hát bổ sung</h1>'
            f'<p>{status}. {count} đoạn đã xuất. Đã xét {checked}/{total} bản clean.</p>'
            f'<ul>{entries}</ul></html>')
    temp = parent/'index.html.tmp'
    temp.write_text(page,encoding='utf-8')
    temp.replace(parent/'index.html')


def main():
    global DEST
    p = argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--stem-pilot',type=int)
    p.add_argument('--all-candidates',action='store_true')
    p.add_argument('--batch-size',type=int)
    args = p.parse_args()
    if args.all_candidates:
        DEST = DEST.with_name('audio_vocal_review_expanded_20261112')
    if args.batch_size:
        args.all_candidates = True
        parent = DEST.with_name('audio_vocal_review_batches_20261112')
        prior = json.loads((ROOT/'outputs/audio_vocal_review_20261111/review_data.json').read_text(encoding='utf-8'))
        seen = {c['sample_id'] for c in prior['cards']}
        receipts = []
        pending = []
        receipt_path = parent/'catalog.json'
        if receipt_path.exists():
            receipts = json.loads(receipt_path.read_text(encoding='utf-8'))['packs']
            seen.update(sid for pack in receipts for sid in pack['ids'])
    by_group = groups()
    eq = by_group['EQ']
    quotas = {metric:(10 if name=='EQ' else 30) for name,metrics in by_group.items() for metric in metrics}
    inventory = {r['sample_id']:r for r in json.loads((OUT/'inventory.json').read_text())}
    manifest = ROOT/'artifacts/14_run7000/manifest7000.jsonl'
    metadata = [r for r in map(json.loads,manifest.read_text(encoding='utf-8').splitlines())
                if r['vocalinstrumental']=='vocal']
    clean = {inventory[r['sample_id']]['assets']['clean']['sha256']:inventory[r['sample_id']]['assets']['clean']
             for r in metadata}
    print(f'Scoring {len(clean)} distinct clean WAVs',flush=True)
    scores = {}
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init_worker) as executor:
        for i,(key,result) in enumerate(executor.map(score,clean.values(),chunksize=4),1):
            scores[key] = result['scores']
            if i%50==0 or i==len(clean):
                print(f'YAMNet {i}/{len(clean)}',flush=True)
    jobs = [(asset,scores[key]) for key,asset in clean.items()]
    jobs.sort(key=lambda job:max(np.convolve(job[1],np.ones(COUNT),mode='valid')),reverse=True)
    if args.stem_pilot:
        jobs = [jobs[i*len(jobs)//args.stem_pilot] for i in range(args.stem_pilot)]
    print(f'Checking {len(jobs)} vocal stems',flush=True)
    variants = defaultdict(list)
    for r in metadata:
        variants[inventory[r['sample_id']]['assets']['clean']['sha256']].append(r)
    pool = defaultdict(list)
    chosen = None
    checked = 0
    with ProcessPoolExecutor(max_workers=args.workers,initializer=init_stem_worker) as executor:
        for offset in range(0,len(jobs),32):
            for key,w in executor.map(verify_stem,jobs[offset:offset+32]):
                checked += 1
                if args.stem_pilot:
                    print(f'{checked}: {w["stem_to_mix_db"]:.1f} dB; stem scores {w["frame_scores"]}',flush=True)
                    continue
                hits = [x>=THRESHOLD for x in w['frame_scores']]
                w['hits'] = sum(hits)
                w['mean'] = float(np.mean(w['frame_scores']))
                adjacent = any(a and b for a,b in zip(hits,hits[1:]))
                if (w['hits']<MIN_HITS or not adjacent or max(w['frame_scores'])<MIN_PEAK
                        or w['stem_to_mix_db']< -24):
                    continue
                for r in variants[key]:
                    scan = json.loads((OUT/'samples'/f'{r["sample_id"]}.json').read_text())
                    if w['start']+6<=scan['comparison']['common_duration']:
                        if args.batch_size and r['sample_id'] not in seen:
                            pending.append((r['degradations_specifics'][0],r,w))
                            seen.add(r['sample_id'])
                        for metric in r['degradations_specifics']:
                            pool[metric].append((r,w))
            if not args.stem_pilot:
                print(f'Vocal stems {checked}/{len(jobs)}; eligible: '+str({m:len(pool[m]) for m in quotas}),flush=True)
                if args.batch_size:
                    while len(pending)>=args.batch_size:
                        publish_batch(pending[:args.batch_size],inventory,eq,quotas,checked,len(jobs),parent,len(receipts)+1,receipts)
                        del pending[:args.batch_size]
                        publish_catalog(parent,receipts,checked,len(jobs))
                if args.all_candidates:
                    continue
                try:
                    chosen = allocate(pool,quotas)
                except RuntimeError:
                    continue
                break
    if args.stem_pilot:
        return
    if args.batch_size:
        if pending:
            publish_batch(pending,inventory,eq,quotas,checked,len(jobs),parent,len(receipts)+1,receipts)
        publish_catalog(parent,receipts,checked,len(jobs),complete=True)
        print(f'Published {len(receipts)} packs with {sum(x["count"] for x in receipts)} extra clips',flush=True)
        return
    if args.all_candidates:
        by_id = {}
        for metric, candidates in pool.items():
            for meta, window in candidates:
                by_id.setdefault(meta['sample_id'],(metric,meta,window))
        chosen = list(by_id.values())
    elif chosen is None:
        chosen = allocate(pool,quotas)
    order = {m:i for i,m in enumerate(quotas)}
    chosen.sort(key=lambda x:order[x[0]])
    (DEST/'audio').mkdir(parents=True,exist_ok=True)
    cards = []
    for metric,r,w in chosen:
        card = render(metric,r,w,inventory[r['sample_id']],eq)
        if args.all_candidates:
            card['metrics'] = r['degradations_specifics']
        cards.append(card)
        if len(cards)%25==0 or len(cards)==len(chosen):
            print(f'WAV export {len(cards)}/{len(chosen)}',flush=True)
    counts = Counter(c['cohort'] for c in cards)
    if args.all_candidates:
        counts = {k:sum(k in c['metrics'] for c in cards) for k in quotas if k not in eq}
        counts = {'EQ':sum(bool(set(eq).intersection(c['metrics'])) for c in cards),**counts}
    filters = [[k,f'{k} ({v})'] for k,v in counts.items()]
    payload = {
        'deck':'vocal','cards':cards,'scanned':len(clean),'expected':len(clean),'filters':filters,
        'description':f'{len(cards)} đoạn 6 giây được chọn bằng tách giọng hát và YAMNet trên bản clean. '
                      '100 đoạn EQ (10 đoạn mỗi loại) và 30 đoạn cho mỗi metric ngoài EQ. '
                      'Mỗi thẻ ghi loại suy hao của input và điểm phát hiện giọng hát.',
    }
    if args.all_candidates:
        payload.update(review_id='vocal-expanded',eq_metrics=eq,
            description=f'{len(cards)} input, mỗi input một đoạn 6 giây. '
                        f'Đã kiểm tra {checked} bản clean bằng tách stem và YAMNet. '
                        'Input có nhiều suy hao xuất hiện dưới nhiều bộ lọc.')
    save(DEST/'review_data.json',{**payload,'selection':{
        'scanned':len(clean),'quotas':None if args.all_candidates else quotas,'model_url':MODEL_URL,'stem_model_url':STEM_URL,
        'stems_checked':checked,'threshold':THRESHOLD,'min_stem_to_mix_db':-24,
        'min_hits':MIN_HITS,'min_peak':MIN_PEAK,'requires_adjacent_hits':True,
        'frames_per_clip':COUNT,'sample_rate':16000,'frame_seconds':WINDOW/16000,
        'hop_seconds':STEP/16000,'prefer_single_effect':True}})
    template = (Path(__file__).parent/'review_template.html').read_text(encoding='utf-8')
    (DEST/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    print(f'Finished {len(cards)} cards from {len({c["source_id"] for c in cards})} sources',flush=True)


if __name__ == '__main__':
    main()

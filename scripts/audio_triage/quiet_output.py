"""Summarize paired RMS gaps from the 7,000-case audit and export listening examples."""
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

from instrumental_pilot import ART, ROOT, RATE, FRAMES, load, read, write

OUT = ROOT/'outputs/quiet_output_audit'
BRANCHES = ('clean','input','sonicmaster')


def summarize(label, rows):
    n = len(rows)
    quiet = [r for r in rows if r['output']<=-3]
    return [label,n,len(quiet),sum(r['output']<=-6 for r in rows),
            sum(r['input']>-3 for r in quiet),sum(r['input']<=-3 for r in quiet),
            sum(r['output']<=r['input']-3 for r in quiet),
            float(np.median([r['output'] for r in rows]))]


def main():
    audit = ART/'15_audio_triage_20261111'
    inv = {r['sample_id']:r for r in load(audit/'inventory.json')}
    manifest = ART/'14_run7000/manifest7000.jsonl'
    rows = []
    for line in manifest.read_text(encoding='utf8').splitlines():
        meta = json.loads(line)
        sid = meta['sample_id']
        r = load(audit/'samples'/f'{sid}.json')
        assert all(r['hashes'][k]==inv[sid]['assets'][k]['sha256'] for k in BRANCHES)
        gains = r['comparison']['diagnostic_gain_db']
        rows.append(dict(meta=meta,id=sid,input=-gains['input'],output=-gains['sonicmaster']))
    assert len(rows)==len({r['id'] for r in rows})==7000
    rows.sort(key=lambda r:r['output'])
    by_effect, by_group, single, by_vocal = (defaultdict(list) for _ in range(4))
    for r in rows:
        m = r['meta']
        for x in set(m['degradations_specifics']):
            by_effect[x].append(r)
        for x in set(m['degradations']):
            by_group[x].append(r)
        if len(m['degradations_specifics'])==1 and not m.get('hidden_clipping',[False])[0]:
            single[m['degradations_specifics'][0]].append(r)
        by_vocal[m['vocalinstrumental']].append(r)
    summary = {'Toàn tập':[summarize('Tất cả',rows)],
               **{name:sorted((summarize(k,v) for k,v in groups.items()),key=lambda x:-x[2]/x[1])
                  for name,groups in [('Loại suy hao',by_effect),('Nhóm suy hao',by_group),
                                      ('Chỉ một suy hao',single),('Nhãn vocal',by_vocal)]}}
    quiet = [r for r in rows if r['output']<=-3]
    (OUT/'audio').mkdir(parents=True,exist_ok=True)
    cards = []
    sources = set()
    # Put the strongest examples with an input within or above the -3 dB cutoff first.
    instrumental = [r for r in quiet if r['meta']['vocalinstrumental']=='instrumental']
    for r in sorted(instrumental,key=lambda r:(r['input']<=-3,r['output'])):
        m,sid = r['meta'],r['id']
        if m['source_id'] in sources:
            continue
        row = inv[sid]
        wav = {k:read(row['assets'][k]) for k in BRANCHES}
        n = min(map(len,wav.values()))
        clean = wav['clean'][:n].astype('float64')
        # Pick the loudest clean window on a 0.1-second grid, independent of output.
        starts = np.arange(0,n-FRAMES+1,RATE//10)
        integral = np.r_[0,np.cumsum(np.sum(clean**2,axis=1))]
        a = int(starts[np.argmax(integral[starts+FRAMES]-integral[starts])])
        b = a+FRAMES
        clips = {k:y[a:b] for k,y in wav.items()}
        energy = {k:np.mean(y.astype('float64')**2) for k,y in clips.items()}
        delta = {k:float(10*np.log10(max(v,1e-12)/energy['clean'])) for k,v in energy.items()}
        if delta['sonicmaster']>-3:
            continue
        for k,y in clips.items():
            write(OUT/'audio'/f'{sid}_{k}_raw.wav',y)
        cards.append(dict(sample_id=sid,source_id=m['source_id'],cohort='instrumental',
            start=a/RATE,end=b/RATE,genre=row['genre'],pq=row['pq'],
            event=dict(kind='quiet',start=a/RATE,end=b/RATE),
            degradation_text='Input: '+', '.join(m['degradations_specifics']),
            degradation_tracking=m['degradation_tracking'],prompt=m['prompt'],
            selection_note=f"RMS cả clip so với Clean: Input {r['input']:+.2f} dB, SonicMaster {r['output']:+.2f} dB.",
            levels=dict(input_delta_db=delta['input'],output_delta_db=delta['sonicmaster'])))
        sources.add(m['source_id'])
        if len(cards)==15:
            break
    details = [[r['id'],str(r['meta']['source_id']),r['meta']['vocalinstrumental'],
                ', '.join(r['meta']['degradations_specifics']),r['input'],r['output'],
                r['output']-r['input'],r['input']<=-3] for r in quiet]
    payload = dict(deck='quiet',review_id='quiet-output-audit',scanned=7000,expected=7000,cards=cards,
        description=f'{len(cards)} ví dụ instrumental, mỗi đoạn 6 giây ở âm lượng gốc. '
                    'Số RMS trên thẻ đo trong đoạn nghe. Mở phân tích để xem số cả clip.')
    template=Path(__file__).with_name('review_template.html').read_text(encoding='utf8')
    (OUT/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
    (OUT/'audit.json').write_text(json.dumps(dict(summary=summary,details=details,cards=cards),
                                             ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(json.dumps({'total':summary['Toàn tập'],'groups':summary['Nhóm suy hao'],
                      'effects':summary['Loại suy hao'],'cards':len(cards)},ensure_ascii=True))


if __name__=='__main__':
    main()

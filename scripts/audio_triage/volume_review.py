"""Build a listening deck balanced across attenuation settings and effect combinations."""
import json
from collections import defaultdict
from pathlib import Path

from core import ROOT, OUT, db, envelope, load_audio, np, rms, save
import report

DEST = ROOT / 'outputs/audio_volume_review_20261111'
TRACKS = {'EQ':'EQ', 'Dynamics':'Dynamics', 'Reverb':'Reverb', 'Stereo':'Stereo'}
BRANCHES = ('clean','input','sonicmaster')

def main():
    inventory, results = report.load_results()
    manifest = ROOT/'artifacts/14_run7000/manifest7000.jsonl'
    pool = defaultdict(list)
    for line in manifest.read_text(encoding='utf-8').splitlines():
        meta = json.loads(line)
        if 'volume' not in meta['degradations_specifics']:
            continue
        sid = meta['sample_id']
        factor = meta['degradation_tracking']['Amplitude'][1][0]
        mixed = len(meta['degradations_specifics'])>1
        row = inventory[sid]
        if sid in results:
            rec = results[sid]
            levels = {k:rec['reference_technical'][k]['rms_dbfs'] for k in ('clean','input')}
            levels['sonicmaster'] = rec['technical']['rms_dbfs']
        else:
            levels = {k:float(db(rms(load_audio(row['assets'][k])[0]))) for k in BRANCHES}
        if levels['input'] < levels['clean']:
            pool[mixed,factor].append((levels['sonicmaster']-levels['clean'],meta))
    source_ids = set()
    chosen = []
    for (mixed,factor), entries in sorted(pool.items()):
        available = sorted((x for x in entries if str(x[1]['source_id']) not in source_ids),key=lambda x:(x[0],x[1]['sample_id']))
        low, middle = available[0], available[len(available)//2]
        for note, (_,meta) in [('Output còn nhỏ nhất trong nhóm ứng viên',low),('Output có chênh lệch mức gần trung vị nhóm',middle)]:
            if str(meta['source_id']) in source_ids:
                meta = next(x[1] for x in available if str(x[1]['source_id']) not in source_ids)
                note = 'Mẫu bổ sung để tránh trùng bản nhạc nguồn'
            source_ids.add(str(meta['source_id']))
            chosen.append((meta,mixed,factor,note))
    report.REVIEW=DEST
    for d in ('audio','images'):
        (DEST/d).mkdir(parents=True,exist_ok=True)
    cards=[]
    for meta,mixed,factor,note in chosen:
        sid=meta['sample_id'];row=inventory[sid]
        wav={k:load_audio(row['assets'][k])[0] for k in BRANCHES}
        n=min(map(len,wav.values()))
        power=envelope(wav['clean'][:n])**2
        start=int(np.argmax(np.convolve(power,np.ones(600),mode='valid')))*.01
        end=start+6
        center=start+3
        event={'kind':'volume_attenuation','start':center-.5,'end':center+.5,'value':factor}
        item={'sample_id':sid,'cohort':'volume_mixed' if mixed else 'volume_only','event':event}
        hashes={k:a['sha256'] for k,a in row['assets'].items()}
        card=report.render_card(item,row,{'hashes':hashes},False)
        a,b=round(card['start']*44100),round(card['end']*44100)
        levels={k:float(db(rms(y[a:b]))) for k,y in wav.items()}
        extras=[f'{TRACKS[k]} ({v[0]})' for k,v in meta['degradation_tracking'].items() if k in TRACKS and v]
        description=f'Input: giảm volume, hệ số {factor:g} sau chuẩn hóa peak.'
        description+=f' Kèm {", ".join(extras)}.' if extras else ' Chỉ có degradation volume.'
        card.update(degradation_text=description,degradation_tracking=meta['degradation_tracking'],
                    prompt=meta['prompt'],volume_factor=factor,selection_note=note,
                    levels={'rms_dbfs':levels,'input_delta_db':levels['input']-levels['clean'],
                            'output_delta_db':levels['sonicmaster']-levels['clean']})
        cards.append(card)
        print(f'{len(cards)}/{len(chosen)} {sid} volume={factor:g} input={card["levels"]["input_delta_db"]:.1f} dB',flush=True)
    total=sum(map(len,pool.values()))
    description=f'{len(cards)} đoạn từ {total} input có nhãn giảm volume và RMS thấp hơn clean. Mỗi mức 0,001 / 0,003 / 0,01 / 0,05 có mẫu giảm volume riêng và mẫu kèm degradation khác. Mặc định phát ở âm lượng gốc.'
    payload={'deck':'volume','scanned':total,'expected':total,'cards':cards,'description':description}
    template=(Path(__file__).parent/'review_template.html').read_text(encoding='utf-8')
    (DEST/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    save(DEST/'review_data.json',{'selection':{'scanned':total},**payload})

if __name__=='__main__':
    main()

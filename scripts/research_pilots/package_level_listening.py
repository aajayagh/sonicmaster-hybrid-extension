"""Blinded two-arm listening contrasts, selected before new PQ outcomes."""
from pathlib import Path
import json,hashlib,random,csv
import numpy as np,soundfile as sf
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/11_level_export_controls';L=O/'listening';(L/'audio').mkdir(parents=True,exist_ok=True)
lock=json.loads((O/'gain_lock.json').read_text());mapping=[];trials=[];SR=44100
for sid in sorted(lock['gains']):
    refs={r['branch']:r for r in lock['source_receipts'] if r['source_id']==sid}
    n=refs['input']['frames'];lo=20*SR;hi=n-40*SR;assert hi>lo
    fraction=int(hashlib.sha256(('level-listen-20261108'+sid).encode()).hexdigest()[:16],16)/2**64
    start=lo+int(fraction*(hi-lo));end=start+20*SR
    audio={}
    for b in ['input','sonicmaster']:
        with sf.SoundFile(refs[b]['source_path']) as f:f.seek(start);audio[b]=f.read(20*SR,always_2d=True)
        assert audio[b].shape==(20*SR,2)
    sets=[('export',{'sm_common':.25*audio['sonicmaster'],'sm_clip_common':.25*np.clip(audio['sonicmaster'],-1,1)}),('target',{'input_target':lock['gains'][sid]['input']*audio['input'],'sm_target':lock['gains'][sid]['sonicmaster']*audio['sonicmaster']})]
    for contrast,signals in sets:
        trial=f'C{len(trials)+1:02d}';arms=list(signals);random.Random('level-listen-20261108'+trial).shuffle(arms)
        trials.append(trial)
        for label,arm in zip('AB',arms):
            y=signals[arm];assert abs(y).max()<=.980001
            p=L/'audio'/f'{trial}_{label}.wav';sf.write(p,y,SR,subtype='PCM_16')
            mapping.append(dict(trial=trial,label=label,source_id=sid,contrast=contrast,arm=arm,start_seconds=start/SR,duration_seconds=20,whole_song_target_lufs=-18 if contrast=='target' else None,common_gain=.25 if contrast=='export' else None,original_sm_out_of_range_fraction_in_clip=float(np.mean(abs(audio['sonicmaster'])>1)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(L/'PRIVATE_MAPPING.json').write_text(json.dumps(mapping,indent=2))
body=['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nghe đối chứng âm lượng và xuất WAV</title><style>body{font:17px Arial;max-width:850px;margin:30px auto;line-height:1.6;color:#182333}section{padding:16px;margin:18px 0;border:1px solid #ddd;border-radius:10px}audio,textarea{width:95%}textarea{height:70px}</style><h1>Nghe đối chứng — 12 bài</h1><p>Mỗi nhóm có hai bản của cùng đoạn20 giây, ẩn danh A/B. Giữ âm lượng thiết bị cố định trong nhóm. Ghi bản nào nghe rè, gắt, mất chi tiết, hoặc không nhận thấy khác biệt; thêm mức chắc chắn. Không cần đoán tên phương pháp.</p><p>Bộ nghe gồm hai phép so sánh khác nhau, nên không so âm lượng giữa các nhóm. Một số nhóm giữ cùng gain; một số dùng mức loudness toàn bài giống nhau. Mức âm lượng riêng của đoạn20 giây vẫn có thể khác. Các đoạn được chọn bằng hash trước khi xem PQ, không chọn riêng vùng có điểm xấu.</p><p>Nhận xét không tự lưu. Gửi mã C01–C24 và A/B trong chat; có thể ghi “không chắc” hoặc “không nghe thấy khác biệt”. Đây là nghe thăm dò, không phải đánh giá MOS chính thức.</p>']
for trial in trials:
    body.append(f'<section><h2>{trial}</h2>')
    for label in 'AB':body.append(f'<p>Bản {label}</p><audio controls preload="none" src="audio/{trial}_{label}.wav"></audio>')
    body.append('<p>Nhận xét và mức chắc chắn:</p><textarea></textarea></section>')
(L/'LISTEN.html').write_text(''.join(body)+'</html>',encoding='utf-8')
csvpath=L/'listening_responses.csv'
if not csvpath.exists():
    with csvpath.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['trial','listener','preferred','volume_difference','distortion','detail','confidence','notes']);w.writerows([[t,'','','','','','',''] for t in trials])
(L/'status.json').write_text(json.dumps(dict(status='ready',trials=24,files=48,seconds_each=20,responses='pending',selection='hash before PQ results; no outcome selection'),indent=2))
print('LISTEN READY',len(trials),len(mapping))

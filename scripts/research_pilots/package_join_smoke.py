import os
from pathlib import Path
import json,csv,hashlib,random,html
import numpy as np,soundfile as sf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';A=Path(os.environ.get('SONIC_JOIN_ANALYSIS',str(O/'analysis')));D=Path(os.environ.get('SONIC_JOIN_DATA',str(O/'download/join_smoke')));P=A/'plots';P.mkdir(exist_ok=True)
rows=list(csv.DictReader((A/'matched_window_scores.csv').open()));summary=json.loads((A/'matched_summary.json').read_text())
maps=json.loads((D/'chunk_map.json').read_text());sids=sorted({r['source_id'] for r in maps})
for sid in sids:
    fig,axs=plt.subplots(2,1,figsize=(12,6),sharex=True)
    for ax,shift in zip(axs,[0,5]):
        for branch,color in [('input','gray'),('vae','#D97706'),('sonicmaster','#2563EB')]:
            rs=[r for r in rows if r['source_id']==sid and int(r['shift'])==shift and r['branch']==branch]
            ax.plot([float(r['time_seconds']) for r in rs],[float(r['loudness_error_lu']) for r in rs],label=branch,color=color,lw=1)
        ms=[m for m in maps if m['source_id']==sid and m['shift']==shift]
        for prev,m in zip(ms[:-1],ms[1:]):ax.axvspan(m['input_start']/44100-shift,(prev['input_start']+prev['decoded_frames'])/44100-shift,color='purple',alpha=.07)
        ax.axhline(0,color='black',ls='--',lw=.7);ax.set_ylabel('Output - clean (LU)');ax.set_title(f'{sid} | schedule shift {shift}s | shaded = actual overlap');ax.legend(loc='upper right');ax.grid(alpha=.15)
    axs[-1].set_xlabel('Original song timeline (seconds)');fig.suptitle('Anchored diagnostic variant; no fitted alignment or gain');fig.tight_layout();fig.savefig(P/f'{sid}_loudness.png',dpi=160);plt.close(fig)
listen=Path(os.environ.get('SONIC_JOIN_LISTEN',str(O/'listening_smoke')));(listen/'audio').mkdir(parents=True,exist_ok=True)
pairs=list(csv.DictReader((A/'matched_pairs.csv').open()))
trials=[];mapping=[];waveforms={}
for sid in sids:
    choices=[r for r in pairs if r['source_id']==sid and r['shift']=='0']
    picked=min(choices,key=lambda r:hashlib.sha256(('join-listen-20261108'+sid+r['overlap_center_seconds']).encode()).hexdigest())
    for key,region in [('overlap_center_seconds','overlap'),('control_center_seconds','control')]:
        center=float(picked[key]);start=round((center-10)*44100);end=start+20*44100
        ident='T'+str(len(trials)+1).zfill(2);branches=['clean','input','vae','sonicmaster']
        random.Random('join-listen-20261108'+ident).shuffle(branches)
        for label,branch in zip('ABCD',branches):
            source=D/'audio'/f'{sid}_{branch}.wav' if branch in ['clean','input'] else A/f'{sid}_shift0_{branch}_anchored.wav'
            with sf.SoundFile(source) as f:f.seek(start);y=f.read(end-start,always_2d=True)
            assert len(y)==20*44100
            waveforms[(ident,label)]=y
            mapping.append(dict(trial=ident,label=label,source_id=sid,region=region,branch=branch,center_seconds=center,start_seconds=start/44100,scored_interval_in_clip=[8.5,11.5]))
        trials.append(ident)
# One common attenuation across the entire pack preserves every relative level and
# prevents creating additional PCM clipping. This is a playback aid, not metric audio.
peak=max(abs(y).max() for y in waveforms.values());gain=min(1,.98/peak)
for (ident,label),y in waveforms.items():sf.write(listen/'audio'/f'{ident}_{label}.wav',y*gain,44100,subtype='PCM_16')
(listen/'PRIVATE_MAPPING.json').write_text(json.dumps(dict(common_playback_gain=gain,gain_db=float(20*np.log10(gain)),selection='hash-selected overlap and its matched control; normal schedule only',mapping=mapping),indent=2))
intro="""<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nghe thử pilot nối đoạn</title><style>body{font:17px Arial;max-width:850px;margin:35px auto;line-height:1.6;background:#fafafa;color:#182333}section{background:white;padding:20px;margin:20px 0;border:1px solid #ddd;border-radius:12px}audio{width:95%}textarea{width:95%;height:75px}small{color:#526070}</style><h1>Nghe thử — 2 bài pilot</h1><p>Mỗi nhóm là cùng một đoạn 20 giây qua bốn cách xử lý, được ẩn tên và xáo thứ tự. Chú ý đoạn <b>8,5–11,5 giây</b>; phần còn lại giúp nghe ngữ cảnh. Có cả vùng nối và vùng đối chứng; đoạn ngữ cảnh có thể chứa vùng nối khác.</p><p>Giữ âm lượng thiết bị cố định. Tất cả file cùng được giảm một mức để tránh phát sinh méo khi phát; chênh âm lượng giữa các bản vẫn giữ nguyên. Đây là bộ nghe hỗ trợ, không thay audio dùng chấm metric. Không cần kiến thức âm nhạc: hãy ghi bản nào nhỏ/to hơn, có nhảy âm lượng hoặc đổi màu tiếng không, có khựng/rè không. Có thể trả lời “không nhận thấy” hoặc “không chắc”.</p>"""
body=[]
for ident in trials:
    body.append('<section><h2>'+ident+'</h2>')
    for label in 'ABCD':body.append(f'<p><b>Bản {label}</b><br><audio controls preload="none" src="audio/{ident}_{label}.wav"></audio></p>')
    body.append(f'<label>Nhận xét {ident} (chưa tự lưu):</label><textarea placeholder="Ví dụ: Không nhận thấy thay đổi tại giữa đoạn; mức chắc chắn thấp."></textarea></section>')
intro=intro.replace('2 bài pilot',str(len(sids))+' bài pilot')
(listen/'LISTEN.html').write_text(intro+''.join(body)+f'<p>Gửi nhận xét kèm mã T01–T{len(trials):02d} và A–D trong chat. Đây là bộ nghe mới; không tự gán phản hồi tổng quát của bộ smoke cho từng đoạn.</p></html>',encoding='utf-8')
with (listen/'listening_responses.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.writer(f);writer.writerow(['trial','listener','volume_change','timbre_change','smoothness','confidence','notes']);writer.writerows([[i,'','','','','',''] for i in trials])
assert max(abs(r['D_song_lu']) for r in summary if r['branch']=='input')<1e-4,'Gain-only input sanity check failed'
(A/'verification.json').write_text(json.dumps(dict(input_constant_gain_D_max_abs=max(abs(r['D_song_lu']) for r in summary if r['branch']=='input'),listen_trials=len(trials),files=len(waveforms),seconds_each=20,common_playback_gain=gain,primary_audio_unchanged=True,listening='pending'),indent=2))
print('PACKAGED',len(trials),'trials;',len(waveforms),'audio files; shared playback gain',gain)

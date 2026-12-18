"""Report verified paired controls without attribution beyond the tested contrasts."""
from pathlib import Path
from datetime import datetime,timezone
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/11_level_export_controls';A=O/'analysis';P=O/'download/level_export_controls'
def read(p):return json.loads(p.read_text())
verification=read(A/'verification.json');assert verification['status']=='complete'
pq=read(P/'per_song.json');measure=read(A/'local_measurements.json');sources=sorted({r['source_id'] for r in pq})
arms=['clean_common','input_common','sm_common','sm_clip_common','clean_target','input_target','vae_target','sm_target']
means=[]
for arm in arms:
    q=[r for r in pq if r['arm']==arm];m=[r for r in measure if r['arm']==arm]
    means.append(dict(arm=arm,PQ=float(np.mean([r['scores']['PQ'] for r in q])),lufs=float(np.mean([r['pcm_lufs'] for r in m])),lra=float(np.mean([r['lra_lu'] for r in m])),max_true_peak_dbtp=max(r['true_peak_dbtp'] for r in m)))
rng=np.random.default_rng(20261108)
contrasts=[]
def value(sid,arm):return next(r['scores']['PQ'] for r in pq if r['source_id']==sid and r['arm']==arm)
for left,right in [('sm_common','sm_clip_common'),('sm_target','input_target'),('sm_target','vae_target'),('input_target','clean_target')]:
    ds=np.array([value(s,left)-value(s,right) for s in sources]);boot=ds[rng.integers(0,12,(2000,12))].mean(1);ci=np.percentile(boot,[2.5,97.5])
    contrasts.append(dict(left=left,right=right,delta_PQ=float(ds.mean()),ci95_source_bootstrap=ci.tolist(),positive_sources=int((ds>0).sum()),per_source=[dict(source_id=s,delta_PQ=float(d)) for s,d in zip(sources,ds)]))
result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),status='complete_quantitative_listening_pending',sources=12,arms=means,contrasts=contrasts,verification=verification,limitations='post-observation diagnostic on amplitude-only author-demo cohort; not independent confirmation, audible preference or general superiority')
(A/'summary.json').write_text(json.dumps(result,indent=2))
labels={'clean_common':'Clean ×0,25','input_common':'Input ×0,25','sm_common':'SonicMaster ×0,25, giữ đỉnh','sm_clip_common':'SonicMaster cắt đỉnh rồi ×0,25','clean_target':'Clean → −18 LUFS','input_target':'Input → −18 LUFS (gain-only)','vae_target':'VAE → −18 LUFS','sm_target':'SonicMaster → −18 LUFS'}
lines=['# Đối chứng âm lượng và xuất WAV — 12 bài','',
       'Ngày08/11/2026. Đã hoàn tất96 stream/816 cửa sổ PQ; toàn bộ816 hash PCM khớp đối chiếu độc lập tại máy. Bộ nghe24 trial đã sẵn sàng, chưa có phản hồi.',
       '',
       '## Mục đích và cách kiểm soát',
       '',
       'Bản SonicMaster cũ lớn hơn clean khoảng4,9LU và có đỉnh vượt biên. Hai thí nghiệm bổ sung kiểm tra việc cắt đỉnh khi xuất và so với chỉnh volume đơn giản. Dùng lại12 bài synthetic amplitude-only, lịch chia0, không chạy lại SonicMaster hoặc sửa kết quả cũ.',
       '',
       '**Khối A:** cùng output float s, so 0,25×s với 0,25×clip(s,−1,1). Hai nhánh dùng đúng cùng gain và cùng PCM16 cuối cùng; khác nhau ở thao tác cắt đỉnh được chèn trước gain. Không so bản to/clipped với bản nhỏ/unclipped rồi quy mọi khác biệt cho clipping.',
       '',
       '**Khối B:** dùng một gain cố định trên cả bài để đưa từng bản clean/input/VAE/SonicMaster tới−18LUFS, được chọn trước khi chấm. Gain chỉ dựa trên loudness của chính bản đó, không fit với clean. Đây là một điểm vận hành thí nghiệm, không phải chuẩn hay mức tối ưu. Input→−18 là đối chứng chỉ chỉnh volume; SM→−18 là SonicMaster kèm bước gain sau xử lý.',
       '',
       f'Tất cả48 bản ở khối B đạt mục tiêu mà không chạm giới hạn peak0,98; sai số loudness sau PCM16 tối đa {verification["max_target_lufs_error"]:.6f}LU. Gain làm bằng scalar cả bài, không limiter hay gain theo đoạn. Vì prompt inference gốc không nêu LUFS đích, không dùng phép đo này để kết luận mô hình vi phạm một yêu cầu số cụ thể.',
       '',
       '## Kết quả trung bình theo bài',
       '',
       '| Nhánh | PQ ↑ | Loudness sau PCM (LUFS) | LRA (LU) | True peak lớn nhất (dBTP) |',
       '|---|---:|---:|---:|---:|']
for r in means:lines.append(f'| {labels[r["arm"]]} | {r["PQ"]:.6f} | {r["lufs"]:.4f} | {r["lra"]:.3f} | {r["max_true_peak_dbtp"]:+.1f} |')
lines+=['','## So sánh trực tiếp','',
        'Mỗi số chênh được tính trong cùng bài rồi trung bình đều theo12 nguồn. CI95% thăm dò:2.000 bootstrap theo source, seed20261108; không coi816 cửa sổ là816 nguồn độc lập.',
        '',
        '| Phép so sánh (trái − phải) | Chênh PQ | CI95% nguồn | Số bài chênh dương |',
        '|---|---:|---|---:|']
for r in contrasts:
    lo,hi=r['ci95_source_bootstrap']
    lines.append(f'| {labels[r["left"]]} − {labels[r["right"]]} | {r["delta_PQ"]:+.6f} | [{lo:+.6f}; {hi:+.6f}] | {r["positive_sources"]}/12 |')
lines+=['',
       '## Diễn giải',
       '',
       f'1. Tránh hard clipping ở cùng gain cho chênh PQ trung bình {contrasts[0]["delta_PQ"]:+.6f}. Đây là tác động của thao tác cắt đỉnh trong đối chứng đã khóa. Không suy nó giải thích toàn bộ chênh PQ cũ, không lấy tỷ lệ phần trăm đóng góp giữa các phép so có mức âm lượng khác nhau, và không khẳng định mức chênh này nghe được.',
       '',
       f'2. Khi đưa về cùng mức đích, SonicMaster vẫn có PQ thấp hơn gain-only: chênh {contrasts[1]["delta_PQ"]:+.6f}. Do đó chênh mức loudness toàn bài và cắt đỉnh lúc xuất không giải thích hết khoảng cách điểm ở pilot này. Chưa quy phần còn lại cho VAE, backbone hay joins; VAE roundtrip cũng có thay đổi và khác waveform clean.',
       '',
       '3. Input chỉ bị giảm gain, nên cách chỉ tăng/giảm gain được kỳ vọng giữ gần nguyên nội dung. Kết quả này ủng hộ việc dùng DSP đơn giản làm baseline bắt buộc cho bài toán volume, không chứng minh DSP giải quyết EQ/reverb hoặc thay thế toàn bộ SonicMaster.',
       '',
       '4. Điểm PQ cũng thay đổi giữa các mức gain trên cùng nội dung. Không dùng PQ làm phép đo đúng mức âm lượng hay dùng một mình để suy ra chất lượng cảm nhận. Giữ kết quả loudness, peak, PQ và nghe riêng.',
       '',
       '5. Đây là kiểm tra sau quan sát trên nguồn demo tác giả đã tiếp xúc; không có tập xác nhận độc lập hoặc kiểm định nghe chính thức. Mục tiêu−18 chỉ được thử một mức, không quét để chọn mức cho điểm đẹp.',
       '',
       '## Bộ nghe và dữ liệu',
       '',
       '- listening/LISTEN.html:24 nhóm/48 WAV, mỗi nhóm hai bản cùng20 giây, ẩn danh. Có12 nhóm cắt đỉnh và12 nhóm gain-only so SM; vị trí cắt bằng hash trước khi xem PQ.',
       '- loudness toàn bài giống nhau không bảo đảm từng đoạn20 giây cùng loudness. Không gán phản hồi nghe smoke trước đây cho bộ mới.',
       '- PROTOCOL.md và gain_lock.json: quy tắc và48 source hash/gain đã khóa.',
       '- analysis/verification.json:816 hash, coverage và điểm tổng hợp đã kiểm.',
       '- analysis/summary.json, local_measurements.json, local_window_hashes.json: số đầy đủ; ebu_receipts/: logFFmpeg.',
       '- download/level_export_controls/:7 artifact Kaggle; notebook143360498 v1, thời gian script633,88s. Không chạy inference SonicMaster mới.',
       '',
       'Đường dẫn tương đối nằm trong artifacts/11_level_export_controls. Không đổi baseline1.400 mẫu hoặc báo cáo joins12 gốc.']
report='\n'.join(lines)+'\n'
(O/'REPORT_VI.md').write_text(report,encoding='utf-8')
(R/'docs/investigations/LEVEL_EXPORT_CONTROLS_REPORT.md').write_text(report,encoding='utf-8')
fig,axes=plt.subplots(1,2,figsize=(12,5))
for ax,r,title in zip(axes,contrasts[:2],['Avoid clipping vs clip (same gain)','SonicMaster vs gain-only (-18 LUFS)']):
    v=[x['delta_PQ'] for x in r['per_source']]
    ax.barh(sources,v,color=['#2563eb' if x>0 else '#dc6b20' for x in v]);ax.axvline(0,color='black',lw=.8)
    ax.set_title(title);ax.set_xlabel('Paired PQ difference');ax.grid(axis='x',alpha=.15)
fig.suptitle('12-source amplitude-only controls | model scores, listening pending')
fig.tight_layout();fig.savefig(A/'paired_PQ_controls.png',dpi=160);plt.close(fig)
(O/'status.json').write_text(json.dumps(dict(updated_utc=datetime.now(timezone.utc).isoformat(),status='complete_quantitative_listening_pending',kernel='aajayagh/sonicmaster-level-export-controls',remote='complete',sources=12,streams=96,windows=816,verification='all_pcm_hashes_match',listening='ready24trials48files_no_ratings',report='LEVEL_EXPORT_CONTROLS_REPORT.md'),indent=2))
print(json.dumps(contrasts,indent=2))

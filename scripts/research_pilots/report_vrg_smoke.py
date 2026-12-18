from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,shutil
import numpy as np
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'smoke_analysis'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
rows=read(A/'grid_scores.json');summary=read(A/'grid_summary.json');guard=read(A/'target_guard_diagnostics.json');resolution=read(A/'timing_resolution.json')
assert len(rows)==364 and len({(r['sample_id'],r['branch'],r['coefficient']) for r in rows})==364
assert len({r['source_id'] for r in rows})==4
for r in rows:
    assert all(np.isfinite(r[k]) for k in ['ssim','raw_ssim','kl_x1000','out_of_range_fraction','SDR_unaligned','SI_SDR_unaligned'])
    assert all(np.isfinite(v) for v in r['target_errors'].values())
ids={r['sample_id'] for r in rows}
for sid in ids:
    x=next(r for r in rows if r['sample_id']==sid and r['branch']=='input')
    b=next(r for r in rows if r['sample_id']==sid and r['branch']=='blend' and r['coefficient']==1)
    for metric in ['ssim','kl_x1000','out_of_range_fraction','target_errors']:assert x[metric]==b[metric]
verification=dict(verified_utc=datetime.now(timezone.utc).isoformat(),samples=28,sources=4,unique_rows=364,finite_primary_metrics=True,blend1_equals_input=True,zero_coefficient_identity='cache_audit.json',original_correlation_gate=False,clock_resolution='timing_resolution.json',coefficient_selected=False,PQ='not_run',confirmation='not_run',grid_scores_sha256=hashlib.sha256((A/'grid_scores.json').read_bytes()).hexdigest())
(A/'grid_verification.json').write_text(json.dumps(verification,indent=2))
lines=['# VRG pilot — smoke đã chấm xong, chưa chọn hệ số','',
       'Cập nhật08/11/2026. Đã chấm28 mẫu/4 nguồn trên13 nhánh (364 kết quả), kiểm đủ và hữu hạn. Đang chuẩn bị cache cho252 mẫu còn lại để hoàn thiện validation40 nguồn/280 mẫu. Confirmation20 nguồn/140 mẫu chưa mở.',
       '',
       '## Đã thử gì?',
       '',
       'Giữ input x, bản VAE r và SonicMaster s. So SonicMaster gốc với blend=(1−a)s+a×x và VRG residual=s+λ×(x−r), hệ số0/0,1/0,25/0,5/0,75/1. Hệ số0 dùng chung baseline; blend1 tái tạo input. Không huấn luyện, không đổi checkpoint, không fit lag/gain theo clean.',
       '',
       'Cache28 đã kiểm112 WAV+28 float hash. Dùng support chung cố định, chấm PCM16 sau clamp; lưu SSIM float, peak và tỷ lệ vượt biên riêng. Function bodies thuộc tính/KL/SSIM giữ upstream; clip upstream và power1 tách riêng, không dùng clip chưa giải quyết vào task guard chính.',
       '',
       '## Giải quyết vấn đề timing như thế nào?',
       '',
       'Hai gate correlation ban đầu vẫn false:26/28 có coverage fullband đáng tin. Kiểm756 cửa sổ cho686 cửa sổ tin cậy lag−2..+3 sample; hai mẫu1406227_deg5/deg6 ít tương đồng ở cảL/R, không chỉ do mono. Envelope10ms tương quan trung bình khoảng0,962/0,973, còn phần lớn năng lượng ở1–8kHz có coherence thấp. Residual có cả khác biệt waveform và degradation, không đồng nhất với chi tiết sạch.',
       '',
       'Amendment03 khóa trước khi thử hệ số: chạy VAE-only trên hai mẫu đó và hai đối chứng cùng nguồn.16 decode hoàn tất152,37s. Repeat so cache có relativeRMS khoảng4e-7..1,23e-6; TF32-off trùng repeat; dịch input ±1encoder hop tạo output dịch tương ứng chính xác ở vùng nội bộ. Đã tải và kiểm hash/array độc lập. Code không có resample/gain/đổi kênh ẩn giữa input và VAE.',
       '',
       'Sau bằng chứng đó, timing_resolution.json cho phép smoke thăm dò không alignment trên đủ28 mẫu, giữ hai mẫu khó và gate cũ. Known-hop test riêng lẻ không chứng minh absolute latency hoặc phase identity. Đây là refinement sau quan sát, không phải tuyên bố gate correlation gốc đã pass, không thay cache và không bảo đảm residual có ích.',
       '',
       '## Kết quả smoke',
       '',
       '| Nhánh | Hệ số | SSIM ↑ | ΔSSIM so SM | KL×1000 ↓ | Vượt biên float (%) | Suy giảm target chuẩn hóa trung bình* |',
       '|---|---:|---:|---:|---:|---:|---:|']
for r in summary:
    g=next((q for q in guard if q['branch']==r['branch'] and q['coefficient']==r['coefficient']),None)
    gd='—' if g is None else f'{g["average_nonclip_deterioration"]:.5f}'
    k='—' if r['coefficient'] is None else str(r['coefficient'])
    lines.append(f'| {r["branch"]} | {k} | {r["ssim"]:.6f} | {r["delta_ssim"]:+.6f} | {r["kl_x1000"]:.6f} | {100*r["out_of_range_fraction"]:.5f} | {gd} |')
lines+=['',
       '*Diagnostic trên các thuộc tính có mặt, loại clip, tính theo recipe đã khóa. Không thuộc tính nào đạt đủ≥5 nguồn ở smoke4 nguồn; còn thiếu bright/vocal trong các nhãn hiện có. Không áp dụng ngưỡng smoke như kiểm định toàn bộ19 thuộc tính. PQ chưa chấm cho candidate, nên chưa candidate nào được công nhận đạt điều kiện hoặc chọn.',
       '',
       '## Quan sát có thể rút ra',
       '',
       '- Cảblend vàresidual có thể tăng SSIM. Ví dụ hệ số nhỏ nhất0,1: residual từ0,589917 lên0,606170 (+0,016253); blend lên0,608625 (+0,018708). Đây không đủ để gọi phương pháp mới tốt hơn.',
       '- Blend kéo output gần input, nên SSIM có thể tăng trong khi khả năng sửa lỗi giảm. Ở0,1, mean deterioration diagnostic của blend khoảng0,02161, residual0,00489; ở0,25 là0,05984 và0,00742. Các nhóm rất ít mẫu, chưa kết luận tổng quát hoặc chọn hệ số.',
       '- Residual hệ số lớn có tăng vượt biên:λ0,75/1 tăng lần lượt khoảng0,11624/0,35740 điểm phần trăm so baseline trong smoke. Phải kiểm guard clipping và PQ trên validation, không chỉ nhìn SSIM.',
       '- Input có SSIM0,825117, cao hơn baseline dù vẫn bị degradation. Vì vậy chỉ chọn bản có SSIM cao nhất sẽ có nguy cơ chọn lại input chưa được sửa.',
       '- SDR/SI-SDR lưu như diagnostic không alignment, không phải đánh giá cảm nhận; hai mẫu low-correlation vẫn giữ đủ trong bảng.',
       '',
       '## Hai mẫu low-correlation, minh họa hệ số0,1',
       '',
       '| Mẫu | SSIM SM | SSIM blend0,1 | SSIM residual0,1 |',
       '|---|---:|---:|---:|']
for sid in ['1406227_deg5','1406227_deg6']:
    def val(branch,k):return next(r['ssim'] for r in rows if r['sample_id']==sid and r['branch']==branch and r['coefficient']==k)
    lines.append(f'| {sid} | {val("sonicmaster",0):.6f} | {val("blend",.1):.6f} | {val("residual",.1):.6f} |')
lines+=['',
       'Đây là subgroup kỹ thuật đã ghi trước grid, không dùng chọn hệ số hay suy ra tỷ lệ lỗi toàn tập.',
       '',
       '## Công việc tiếp theo đang thực hiện',
       '',
       'Theo amendment04, giữ cohort validation40 nguồn đã khóa và tái dùng28 mẫu smoke. Chia252 mẫu còn lại thành3 batch, mỗi batch12 nguồn×7 variants. B1/B2 đã gửi; B3 ban đầu bị Kaggle từ chối do giới hạn2 batchGPU đồng thời, được giữ pending và chỉ gửi sau khi quan sát slot trống. Không có lỗi inference được suy từ lỗi giới hạn slot.',
       '',
       'Sau cache: kiểm đủ hash/support/timing, ghi quyết định kỹ thuật trước khi chấm validation. Chọn hệ số chỉ trên đủ280 mẫu và các ràng buộc target/PQ/clipping; nếu không candidate đạt thì báo không có lợi ích phù hợp, không tự mở training hoặc confirmation.',
       '',
       'Confirmation20 nguồn vẫn chưa mở, lịch sử exposure ngoài workspace chưa xác minh hết nên tính độc lập của confirmation vẫn provisional. Không đổi những ngưỡng đã khóa sau khi xem kết quả.',
       '',
       '## Dữ liệu',
       '',
       '- smoke_analysis/grid_scores.json, grid_summary.json:364 điểm/13 nhánh.',
       '- smoke_analysis/target_guard_diagnostics.json vàgrid_verification.json: diagnostic và kiểm tra.',
       '- smoke_analysis/timing_resolution.json, waveform_forensics/, download_vae_probe/: bằng chứng VAE.',
       '- AMENDMENT_02_DENSE_TIMING.md, AMENDMENT_03_CLOCK_PROBE.md, AMENDMENT_04_VALIDATION_CACHE.md: lịch sử thay đổi.',
       '- validation_cache/batch_lock.json, budget.json, status.json: nhóm nguồn, ngân sách và tiến độ.',
       '- SCORING_PROTOCOL_V1.md: ngưỡng chọn trên40 nguồn, không trên smoke.',
       '',
       'Đường dẫn tương đối trong báo cáo này ở artifacts/10_vrg_pilot. Báo cáo cache trước grid được giữ riêng.']
report='\n'.join(lines)+'\n'
archive=O/'REPORT_PRE_GRID.md'
if not archive.exists():shutil.copyfile(R/'docs/investigations/VRG_PILOT_REPORT.md',archive)
(R/'docs/investigations/VRG_PILOT_REPORT.md').write_text(report,encoding='utf-8');(O/'REPORT_VI.md').write_text(report,encoding='utf-8')
p=O/'status.json';s=read(p);s.update(updated_utc=datetime.now(timezone.utc).isoformat(),status='running',candidate_scoring='complete_smoke364_rows_no_selection',remaining252_inference='b1_b2_submitted_b3_waiting_slot',validation_cache_status='validation_cache/status.json',confirmation='not_run');p.write_text(json.dumps(s,indent=2))
print('VRG SMOKE REPORT VERIFIED',len(rows),'rows; no coefficient selected')

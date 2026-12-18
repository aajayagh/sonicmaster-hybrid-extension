"""Close the authorized checks, retaining every original pilot decision."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def CI(v):return f'[{v[0]:+.6f}; {v[1]:+.6f}]'
def main():
    st=read(O/'statistics.json');pq=read(O/'pq_analysis.json');level=read(O/'level_lock.json')
    assert st['status']==pq['status']=='complete_verified'
    assert pq['level_lock_sha256']==sha(O/'level_lock.json')
    assert pq['remote_rows_sha256']==sha(O/'pq/download/vrg_followup_pq/per_sample.json')
    assert level['confirmation_result_sha256']==sha(V/'confirmation_analysis/confirmation_result.json')
    assert level['original_pq_verification_sha256']==sha(V/'confirmation_analysis/pq_verification.json')
    now=datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M');s=pq['summary']
    kernel=read(O/'pq/submission.json');remote=read(O/'pq/download/vrg_followup_pq/status.json')
    a=next(r for r in st['export'] if r['partition']=='confirmation')['summary']
    lines=['# Kiểm chứng bổ sung cho pilot VRG và blend','',f'Cập nhật {now}. Hoàn tất các phép kiểm bằng máy trong protocol bổ sung. Nghe thật và các giới hạn dữ liệu vẫn được ghi riêng.','',
        'Đây là phân tích thăm dò sau khi đã xem confirmation. Giữ blend0,1; không chọn lại hệ số, không đổi ngưỡng hoặc thay quyết định pilot. Các đối chứng mới không phải một tập test độc lập mới.','',
        '## Kết quả chính','',
        f'- SSIM vẫn tăng trước xuất WAV: {a["delta_raw_ssim"]["mean"]:+.6f}, CI95% {CI(a["delta_raw_ssim"]["CI95"])}. Sau PCM16, mức tăng {a["delta_pcm_ssim"]["mean"]:+.6f}. Bước xuất làm thay đổi delta {a["export_effect_on_delta"]["mean"]:+.6f}; không giải thích toàn bộ lợi ích SSIM.',
        '- CI của delta FAD toàn nhóm chứa0 ở cả validation và confirmation. Chưa có bằng chứng ổn định về lợi ích FAD tổng thể; bootstrap chỉ xét thành phần nguồn khi crop/embedding đã cố định.',
        f'- KL×1000 trên confirmation tăng {a["delta_kl_x1000"]["mean"]:+.6f}, CI95% {CI(a["delta_kl_x1000"]["CI95"])}: xấu hơn theo metric này.',
        f'- Sau cân loudness, delta PQ blend−SM = {s["matched_delta"]["mean"]:+.6f}, CI95% {CI(s["matched_delta"]["CI95"])}. Delta gốc = {s["original_delta"]["mean"]:+.6f}. Chi tiết và giới hạn bên dưới.','',
        '## 1. FAD và độ nhạy theo nguồn','',
        'Mỗi replicate lấy lại nguồn có hoàn lại, giữ toàn bộ biến thể/cặp clean–SM–blend, tính FAD toàn nhóm. 2.000 replicate/nhóm, seed20261108. Kiểm weighted low-rank khớp expanded SVD và FAD gốc; không lấy trung bình FAD theo clip/shard. Giá trị âm nghĩa blend tốt hơn theo FAD.','',
        '| Tập | Nhóm | ΔFAD | CI95% nguồn | Khoảng leave-one-source-out |','|---|---|---:|---|---|']
    for r in st['FAD']:
        vals=[x['delta'] for x in r['leave_one_source_out']]
        lines.append(f'| {r["partition"]} | {r["group"]} | {r["delta"]:+.6f} | {CI(r["CI95_source_bootstrap"])} | {CI([min(vals),max(vals)])} |')
    lines+=['','Bỏ lần lượt một nguồn chỉ là sensitivity diagnostic, không loại nguồn trong kết quả gốc. CI thăm dò không khắc phục bias FAD ít mẫu, không đánh giá crop randomness hoặc xác nhận audibility. Các nhóm được báo cùng nhau; không chọn riêng nhóm đẹp để nhận phương pháp.','',
        '## 2. SSIM trước và sau xuất WAV','',
        '| Tập | ΔSSIM float trước xuất | ΔSSIM PCM16 | Phần thay đổi delta do đường xuất |','|---|---:|---:|---:|']
    for r in st['export']:
        t=r['summary'];lines.append(f'| {r["partition"]} | {t["delta_raw_ssim"]["mean"]:+.6f} | {t["delta_pcm_ssim"]["mean"]:+.6f} | {t["export_effect_on_delta"]["mean"]:+.6f} |')
    lines+=['','Điểm đã có được gộp lại theo nguồn; không chạy hoặc sửa evaluator để làm đẹp điểm. Đường xuất gồm cả clamp và lượng tử hóa. SSIM tăng không chứng minh chi tiết hữu ích được khôi phục hoặc nghe tốt hơn.','',
        '## 3. PQ sau cân cùng loudness','',
        'Tái dựng đúng PCM16 gốc rồi áp dụng một gain cố định cho cả đoạn. Hai nhánh cùng target tối đa−18LUFS; nếu cần giảm thêm thì giảm target chung theo peak để không tạo hard clipping mới. Không chỉnh theo clean, không limiter và không cân từng cửa sổ. Cắt đỉnh đã có trong PCM gốc được giữ.','',
        f'Đủ 140 cặp/280 file, {level["peak_lowered_samples"]} cặp cần hạ target dưới−18. Chênh loudness sau PCM lớn nhất {level["max_pair_loudness_difference"]:.6f} LU. FFmpeg EBU R128 kiểm chéo 12 mẫu đã chọn trước.','',
        '| Điều kiện | SonicMaster PQ | Blend PQ | Δblend−SM | CI95% ΔPQ |','|---|---:|---:|---:|---|']
    for name,label in [('original','PCM gốc'),('matched','Cùng loudness')]:
        lines.append(f'| {label} | {s[name+"_sonicmaster"]["mean"]:.6f} | {s[name+"_blend"]["mean"]:.6f} | {s[name+"_delta"]["mean"]:+.6f} | {CI(s[name+"_delta"]["CI95"])} |')
    difference=s['difference_of_differences']
    lines+=['',f'Chênh giữa hai delta (cùng loudness trừ gốc): {difference["mean"]:+.6f}, CI95% {CI(difference["CI95"])}. Mỗi nguồn được trung bình 7 biến thể rồi gộp đều 20 nguồn. Không lấy tỷ lệ thành phần trăm giải thích và không dùng ngưỡng pilot cũ để tuyển một candidate mới.']
    if s['matched_delta']['CI95'][0]<=0<=s['matched_delta']['CI95'][1]:
        lines+=['','Sau cân loudness, CI vẫn chứa0: chưa có bằng chứng rõ blend tăng hoặc giảm PQ. Không đồng nhất “chưa phát hiện khác biệt” với hai bản tương đương hoặc nghe hay như nhau.']
    elif s['matched_delta']['CI95'][1]<0:
        lines+=['','Sau cân loudness, PQ blend vẫn thấp hơn và CI nằm dưới0. Chênh loudness toàn đoạn chưa giải thích hết khoảng cách PQ trong đối chứng này; chưa quy phần còn lại cho một cơ chế cụ thể.']
    else:
        lines+=['','Sau cân loudness, PQ blend cao hơn với CI trên0 trong đối chứng thăm dò này. Không suy ra chất lượng nghe tốt hơn hoặc thay kết luận ở điều kiện xuất gốc.']
    lines+=['','Đối chứng có một lần lượng tử hóa PCM16 bổ sung; mức−18 chỉ là một mức đã chốt. Cùng loudness toàn đoạn không loại hết khác biệt loudness ngắn hạn. PQ vẫn là dự đoán mô hình, không là phiếu người nghe.',
        '',f'Kaggle job `{kernel["kernelId"]}` v{kernel["versionNumber"]}: {kernel["url"]}. Thời gian script {remote["seconds"]:.2f}s. Đã đối chiếu đủ280 hash mới và280 hash PCM gốc, pin Audiobox0.0.4/revision/weight/precision như trước. Không inference SonicMaster lại.','',
        '## 4. Những gì đã khép lại và những gì còn thiếu','',
        '| Hạng mục | Trạng thái và giới hạn |','|---|---|',
        '| Công thức clipping, dữ liệu và export | Audit đã xong; chưa có evaluator/environment tạo số paper nên chênh còn chưa giải thích hết. |',
        '| Full-song/joins12 và đối chứng xuất WAV | Metric đã kiểm chứng; cohort synthetic amplitude-only, không mở rộng theo endpoint đã khóa. |',
        '| Residual VRG / blend | Validation và confirmation đã hoàn tất. Residual không qua validation; blend chỉ có sự đánh đổi, không xác nhận chất lượng tổng thể. |',
        '| FAD, SSIM-export, PQ-loudness bổ sung | Đã chạy và kiểm chứng trong báo cáo này; phân tích sau quan sát, không test độc lập mới. |',
        '| Nhận xét nghe | Chưa có phiếu thật; không thể tự điền bằng metric. |',
        '| 11 thuộc tính confirmation ít mẫu | Không được coi là qua guard riêng; đặc biệt mud vẫn là quan sát cần thận trọng. Muốn kết luận thêm cần thiết kế cohort mới. |',
        '| Exposure/near-duplicates ngoài các kiểm đã có | Chưa xác minh đầy đủ; chạy lại cùng cache không giải quyết được. |','',
        'Bộ nghe bổ sung: `artifacts/12_vrg_followup_checks/listening_level/LISTEN.html`. Giữ cùng12 mẫu và mapping A/B, chỉ cân loudness cho A/B. Clean/input/VAE tham chiếu giữ gain gốc. Phiếu bổ sung tách khỏi phiếu gốc, không coi hai bộ là người nghe độc lập. File/hash/thời lượng và cú pháp JS được kiểm; giao diện/phát âm thanh chưa kiểm vì trình duyệt công cụ chặn file cục bộ.','',
        'Bằng chứng: PROTOCOL.md, statistics.json, level_lock.json, level_receipts/, pq/{pq_lock,submission,budget}.json, pq_analysis.json và listening_level/verification.json, đều trong artifacts/12_vrg_followup_checks.']
    report='\n'.join(lines)+'\n'
    (O/'REPORT_VI.md').write_text(report,encoding='utf-8');(R/'docs/investigations/VERIFICATION_FOLLOWUP_REPORT.md').write_text(report,encoding='utf-8')
    status=dict(status='complete_computational_checks_listening_pending',updated_utc=datetime.now(timezone.utc).isoformat(),statistics='complete_verified',level_exports='complete_verified',PQ='complete_verified',retuning=False,listening='pending_human',report_sha256=sha(O/'REPORT_VI.md'))
    (O/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    marker='<!-- vrg-followup-complete:'+sha(O/'pq_analysis.json')+' -->'
    diary=R/'SONICMASTER_DIARY.md';text=diary.read_text(encoding='utf-8')
    if marker not in text:
        text+=f'\n\n### Hoàn tất kiểm chứng bổ sung sau pilot — {now}\n\n{marker}\n\n'
        text+='Theo yêu cầu chạy nốt phần cần kiểm chứng, khóa protocol bổ sung trước các phép đo mới, giữ quyết định/hệ số/cohort gốc. Bootstrap FAD2.000 theo nguồn trên cả hai cohort, kiểm weighted SVD với expanded SVD; CI FAD all chứa0 ở cả hai. '
        text+=f'SSIM confirmation trước xuất tăng {a["delta_raw_ssim"]["mean"]:+.6f}, sau PCM {a["delta_pcm_ssim"]["mean"]:+.6f}; KL×1000 tăng {a["delta_kl_x1000"]["mean"]:+.6f}.\n\n'
        text+=f'Job PQ cùng loudness ID{kernel["kernelId"]} đã complete; kiểm280 hash file mới và PCM gốc. Delta PQ sau cân loudness {s["matched_delta"]["mean"]:+.6f}, CI{CI(s["matched_delta"]["CI95"])}; delta gốc {s["original_delta"]["mean"]:+.6f}. Không fit clean, không limiter, giữ clipping cũ, không inferenceSM mới. Lần chuẩn bị sửa lỗi cú pháp/chuyển NumPy bool sang JSON rồi resume receipts, không đổi phép đo.\n\n'
        text+='Bộ nghe bổ sung12 mẫu có24 WAV A/B cùng loudness, giữ mapping/36 link tham chiếu gốc, phiếu riêng và chưa có nhận xét. Báo cáo VERIFICATION_FOLLOWUP_REPORT.md; đây là phân tích sau quan sát, không confirmation mới. Các giới hạn về người nghe, nhóm ít mẫu, exposure bên ngoài và evaluator của tác giả vẫn được giữ. Không mở rộng grid/cohort hoặc học mask.\n'
        diary.write_text(text,encoding='utf-8')
    for path in [R/'docs/investigations/VRG_PILOT_REPORT.md',V/'REPORT_VI.md',R/'docs/investigations/OBSERVATIONS_REPRODUCE_SONICMASTER.md',R/'docs/investigations/PLAN_CLIP_JOINS_VRG.md']:
        text=path.read_text(encoding='utf-8');linkmarker='<!-- vrg-followup-report-link -->'
        if linkmarker not in text:
            text+='\n\n## Kiểm chứng bổ sung sau pilot\n\n'+linkmarker+'\n\nĐã hoàn tất bootstrap FAD, kiểm SSIM trước/sau xuất WAV và PQ cùng loudness. Xem `D:/SonicMaster_Reproducing/docs/investigations/VERIFICATION_FOLLOWUP_REPORT.md`. Đây là phân tích thăm dò sau quan sát; không thay điểm hoặc quyết định pilot gốc. Nghe thật còn pending.\n'
            path.write_text(text,encoding='utf-8')
    print('FOLLOWUP REPORT COMPLETE',now,flush=True)
if __name__=='__main__':main()

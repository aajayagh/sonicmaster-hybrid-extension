from pathlib import Path
from datetime import datetime,timezone
import json
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'
assert json.loads((A/'cpu_verification.json').read_text())['status']=='passed'
marker='### Hoàn tất CPU selection; chỉ blend0,1 vào vòng PQ — 08/11/2026'
entry=f'''

{marker}

14:15 hoàn tất3640 dòng điểm/280 mẫu/40 nguồn. Kiểm độc lập coverage, tính hữu hạn, endpointblend1=input, tổng hợp nguồn và guard;364 dòng smoke tái chấm trùng kết quả cũ (maxdifference0). Tập selection có đủ19 nhãn; boom chỉ5 mẫu/5 nguồn, không đủ điều kiện subgroup≥10 mẫu. Không có trùngsourceID hoặc exactcleanWAVhash với200 nguồn reproduction cũ; không đồng nhất kiểm hash với near-duplicate detection hoặc lịch sử exposure ngoài workspace.

SSIM input0,780772; VAE0,537950; SM0,598225. Residualλ0,1 đạt0,607984 (Δ0,009759), dưới ngưỡngΔ≥0,01 đã khóa. Residualλ0,25 đạt0,624890 (Δ0,026665), mean task deterioration0,011223 nhưng nhómdark xấu đi chuẩn hóa0,122998 (>0,05), nên không qua. Các hệ sốresidual còn lại cũng không qua đủguard. Không nới ngưỡng hoặc đổi grid sau khi xem kết quả.

Chỉ blendα0,1 quaCPU: SSIM0,611215 (Δ+0,012990), mean task deterioration0,009061, các guardCPU còn lại đạt. Chưa được chấp nhận vì PQ chưa đo. Đây là đối chứng90%SM+10%input, khác residuals+λ(x−VAE).

Đã kiểm tính nhất quán xuấtPCM giữa NumPy2.4 của scorer và NumPy1.26/SoundFile0.14 củaPQ:26/26 hash của2 smoke×13nhánh khớp. Gửi notebookprivate aajayagh/sonicmaster-vrg-selection-pq v1 ID143375848 lúc14:16. Gồmclean/input/VAE/SM/blend0,1 trên280mẫu:1400dòngPQ, clean được tái dùng khi PCMidentical; không inferenceSonicMaster lại. ModelAudiobox revision9b1dd8e5df9af7216e836a98974fe3b82c56ded6 vàSHAweight được khóa. Dự toán1472s, scriptcap3600s; confirmation vẫn chưa mở.

Báo cáoVRG_PILOT_REPORT.md cập nhật sốCPU, bảngguard/CI, giới hạntiming và PQpending; lưu báo cáosmoke riêngREPORT_SMOKE28.md, snapshotCPU ởREPORT_CPU_SELECTION.md. Đồ thịvalidation_tradeoffs.png đã kiểm hình. JobPQ đang được theo dõi trong lượt làm việc.
'''
p=R/'SONICMASTER_DIARY.md'
text=p.read_text(encoding='utf-8')
if marker not in text:
    p.write_text(text+entry,encoding='utf-8')
v=O/'validation_cache/status.json'
s=json.loads(v.read_text());s.update(updated_utc=datetime.now(timezone.utc).isoformat(),
    candidate_scoring='complete_3640_rows_verified',selection_CPU_shortlist='../selection_analysis/cpu_shortlist.json')
v.write_text(json.dumps(s,indent=2))
print('CPU result and PQ submission recorded')

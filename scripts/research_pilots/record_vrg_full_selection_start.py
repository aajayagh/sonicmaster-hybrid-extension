from pathlib import Path
from datetime import datetime,timezone
import json
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'
audit=json.loads((A/'cache_audit.json').read_text())
assert audit['samples']==280 and json.loads((A/'grid_status.json').read_text())['status']=='running'
v=O/'validation_cache/status.json'
status=json.loads(v.read_text())
status.update(updated_utc=datetime.now(timezone.utc).isoformat(),status='complete_integrity_verified',
    audit='../selection_analysis/cache_audit.json',samples_verified=280,candidate_scoring='running_full_selection',
    timing_resolution='../selection_analysis/timing_resolution.json')
v.write_text(json.dumps(status,indent=2))
marker='### Đủ cache validation, bắt đầu chấm 280 mẫu — 08/11/2026'
entry=f'''

{marker}

Ba batch Kaggle complete và tải đủ 509 artifact mỗi batch. Tái dùng cache28; toàn tập đủ280 mẫu/40 nguồn. Kiểm1120 hashWAV+280 hashfloat, support, cấu hình, endpointλ0 vàblend1 đều khớp; không có clean hash trùng giữa các nguồn. Audit7560 cửa sổ có7180 đủ tin cậy, lag[-4,+4]sample, không có reliable lag ngoài±10.

Gate coverage tương quan gốc vẫn false ở1406227_deg5,1406227_deg6,1582649_deg1. Forensics đủ tập cho thấy mẫu mới có waveform correlation khoảng0,336/0,411 theoL/R và envelope10ms khoảng0,979; không bỏ hoặc dịch mẫu. Ghi AMENDMENT_05_SELECTION_TIMING.md và timing_resolution.json trước full-selection scores, chỉ cho phép đánh giá thăm dò công thức không alignment dựa trên clock/code/provenance và probe cũ. Không khẳng định absolute latency hay phase identity.

Scorer mới tái hiện đúng26 dòng điểm của2 smoke cố định (sai khác0 trên các metric kiểm), identity19 thuộc tính và guard boundary controls đều pass. Lần chạy kiểm đầu bị lệch KL rất nhỏ do importNumPy trước cấu hình thread; đã sửa thứ tự import, không nới tolerance hay đổi metric. Bắt đầu score_vrg_selection.py lúc13:55,4worker,13nhánh×280=3640điểm; mỗi receipt khóa code/version/cache. Chưa chọn hệ số và chưa mở confirmation.

Chuẩn bị pipelinePQ cho shortlist, dùng Audiobox0.0.4 cùng revision model khóa trước đo; sẽ đối chiếu SHA256 của WAV giữa máy và Kaggle. Đây là mã chuẩn bị, chưa có jobPQ validation được gửi hoặc điểmPQ mới. Giữ toàn bộ báo cáo/điểm reproduction và smoke gốc.
'''
p=R/'SONICMASTER_DIARY.md'
text=p.read_text(encoding='utf-8')
if marker not in text:
    p.write_text(text+entry,encoding='utf-8')
p=R/'docs/investigations/PLAN_CLIP_JOINS_VRG.md'
lines=p.read_text(encoding='utf-8').splitlines()
for i,line in enumerate(lines):
    if line.startswith('Ngày:'):
        lines[i]='Ngày: 08/11/2026 (giờ Việt Nam). Trạng thái: IN_PROGRESS. A audit/supplement hoàn tất. B full12 và đối chứng âm lượng/xuất WAV hoàn tất; nghe chi tiết còn pending, không mở rộng joins. C cache280/40 nguồn đã kiểm1120WAV+280float; chấm selection3640 điểm đang chạy theo AMENDMENT_05, giữ nguyên3 mẫu low-correlation và gate cũ=false. Chưa chọn hệ số, chưa có PQ selection, confirmation20 chưa mở. Kế hoạch gốc dưới đây được giữ; thay đổi ghi trong amendments và SELECTION_IMPLEMENTATION_LOCK.md. Xem artifacts/10_vrg_pilot/status.json và SONICMASTER_DIARY.md.'
        break
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('RECORDED full selection scoring start')

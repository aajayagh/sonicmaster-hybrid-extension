# Kết quả thực hiện plan Hybrid V5

Ngày 09/12/2026. Nhánh `codex/v5-plan` tiếp nối bàn giao V36 tại `aac5149`. Pilot Train dùng để fit, Pilot Val để chọn epoch hoặc ngưỡng và Dev 280 để so biến thể. Các phép W1, W2 và W5 trên Locked Confirm chỉ phân tích ứng viên đã khóa. [Plan của nhóm](../../PLAN_HYBRID_V5_FINAL.md) · [Bàn giao thí nghiệm W4 và hai bộ A0](../v36/HANDOFF_FOR_THAO_ANH.md)

## W2 · Khoảng tin cậy của FAD-CLAP

Tập Confirm gồm 280 nguồn, mỗi nguồn bảy clip. Phép so đã đăng ký là FAD của v3 trừ FAD của A0, cùng tham chiếu clean. Kết quả gốc có Δ = −0,03525194 và khoảng percentile 95% [−0,04759916, −0,03616179]. Kết quả này được lưu riêng để đối chiếu khi chấm lại. [Kết quả gốc](../../artifacts/10_extension/v5/confirm_1960/bootstrap_ci.json) · [SHA-256 của ba ma trận](../../artifacts/10_extension/v5/confirm_1960/fad_bootstrap_cache.json)

Scorer lấy lại mẫu ghép theo nguồn 2.000 lần với seed 20261119. Mỗi lần tính hai FAD trên các embedding gộp. Khoảng BCa hiệu chỉnh độ chệch và dùng jackknife bỏ từng nguồn để tính gia tốc. Quy tắc dự phòng đã chốt trước khi xem kết quả mới. Khi mẫu bootstrap thiếu phần đuôi để ước lượng điểm cuối BCa, scorer báo rõ chẩn đoán và dùng jackknife chia 20 nhóm cân bằng, mỗi nhóm gồm 14 nguồn. Bảng kết quả phân biệt Δ trên toàn tập với tâm ước lượng jackknife. Phép thử hồi quy đối chiếu với SciPy dùng dữ liệu mô phỏng và kiểm tra rằng cache percentile cũ không bị dùng lại. [Scorer](../../scripts/extension/v5_confirm_score.py) · [Phép thử](../../scripts/extension/test_v5_confirm_fad.py)

Kaggle còn giữ danh sách mẫu, audio đầu vào/A0 và các bản render Base-CTF/v3 trong bốn shard. Trong các đầu ra V5 tìm được, notebook render xuất FLAC và thông tin suy luận, còn notebook baseline PQ xuất điểm PQ. Chưa tìm thấy ba ma trận CLAP lịch sử khớp SHA. Chạy lại chính xác W2 từ tệp gộp bằng `python -m scripts.extension.v5_confirm_score w2 --clap-cache /path/to/clap_embeddings.npz`. Dạng tách đôi dùng `baseline_scores/clap_embeddings.npz` (hoặc `gpu_baseline_scores`) và `v5_scores/clap_embeddings.npz` trong thư mục Confirm. [Dataset Confirm](https://www.kaggle.com/datasets/tietietie/sonicmaster-v5-confirm-1960-inputs)

## W1 · Âm lượng Base-CTF

Trên Dev, 280 audio input, 280 A0 và 40 clean có sẵn theo manifest của V36. Bản render Base-CTF Dev được dựng lại từ checkpoint đóng băng. Phép đối chứng lấy PCM16 trước, nhân với tỉ số RMS của A0 đã căn thời gian và Base-CTF, rồi lượng tử hóa như khi xuất WAV. Guard volume dùng RMS của tín hiệu mono so với clean trên các clip có nhãn volume. Trung bình input, A0 và Base-CTF trước xử lý phải tái lập số đã công bố. [Mã W1](../../scripts/extension/v5_w1_rms.py)

**Dev hoàn tất.** Cả 280 clip từ 40 nguồn đã qua phép cân RMS. Trên 22 clip mang nhãn volume, chênh lệch chuẩn hóa so với A0 giảm từ +0,154414 xuống +0,004153. Base-CTF chuyển sang đạt ngưỡng +0,05. Sai khác lớn nhất so với ba trung bình gốc trước cân là 6,91×10⁻⁹. Kết luận này chỉ áp dụng cho guard volume. [Số liệu Dev](../../artifacts/10_extension/v5/plan_followup/w1_dev.json) · [Hệ số RMS của từng clip](../../artifacts/10_extension/v5/plan_followup/w1_dev.csv)

## W5 · Hai nguồn ngoại lai

Danh sách khóa gồm bốn clip của nguồn 1134121 và hai clip của nguồn 1484137. Chẩn đoán dùng checkpoint v3, audio input/A0 lưu trữ và quy trình ghép đoạn 8 giây của phép đo gốc. [Mã W5](../../scripts/extension/v5_w5_outliers.py)

| Clip | u_loc | u_eff | Δ sai số clip | ΔPQ |
|---|---:|---:|---:|---:|
| 1134121_deg2 | 0.0276 | 0.0000 | +0.02850 | +0.05467 |
| 1134121_deg5 | 0.2791 | 0.3732 | +0.01297 | +0.08786 |
| 1134121_deg6 | 0.1316 | 0.0278 | +0.03074 | +0.01293 |
| 1134121_deg7 | 0.2426 | 0.2062 | +0.02055 | -0.03121 |
| 1484137_deg4 | 0.1335 | 0.0607 | +0.02302 | +0.07319 |
| 1484137_deg7 | 0.1739 | 0.1228 | +0.01081 | +0.15224 |

Các hiệu số lấy v3 trừ A0. Guard clip đo sai số độ phẳng phổ so với clean. Sáu clip đóng góp 100,17% tổng chênh lệch có dấu trên 335 clip mang nhãn clip. Các clip còn lại bù nhẹ theo chiều ngược lại. Năm trong sáu clip vẫn tăng PQ. Clip 1134121_deg2 có u_eff bằng 0 dù sai số clip tăng. [Số liệu và mã SHA](../../artifacts/10_extension/v5/plan_followup/w5.json)


## W3/W4 · Bản thảo và chi phí

Hai bản thảo đã cập nhật phạm vi nhãn và prompt, diễn giải γ/bright, kết quả B1/B2, Iter1, W4 và Confirm. Bảng Dev có thêm Reverb MSD của A0 (0,3853) và các số Non-Reverb của A0 (SSIM 0,6299, KL×1000 0,8812, PQ 7,6761). Trên Tesla T4, nhóm chạy một clip làm nóng rồi đo riêng mỗi hệ thống trên cùng ba clip Dev dài 29,95 giây, batch size 1. RTF bằng thời gian thực thi chia cho thời lượng audio. VRAM là đỉnh cấp phát của PyTorch trong ba lượt đo. V5 chạy riêng nhận A0 đã lưu. Phép đo A0+V5 bao gồm cả hai bước và chuyển đổi PCM giữa chúng.

| Hệ thống | Số tham số | VRAM cấp phát cực đại (GiB) | RTF | Giây/clip |
|---|---:|---:|---:|---:|
| A0 | 1,019,099,842 | 7.628 | 0.1733 | 5.191 |
| V5 | 2,045,567 | 0.694 | 0.0676 | 2.023 |
| A0+V5 | 1,021,145,409 | 7.604 | 0.2565 | 7.682 |

[Số đo từng clip](../../artifacts/10_extension/v5/plan_followup/cost.json) · [Job Kaggle](https://www.kaggle.com/code/maitvng/sc203-v5-plan-cost-r1) · [Mã đo](../../scripts/extension/v5_profile_inference.py)

## Các mốc sau P0

B3 đánh giá predictor chỉ nhận audio suy giảm. B4 so các target cho radar. B5 so radar global và local cùng dung lượng. Thảo Anh chốt cấu hình và γ trước khi train sạch và chấm Official Test 7.000.

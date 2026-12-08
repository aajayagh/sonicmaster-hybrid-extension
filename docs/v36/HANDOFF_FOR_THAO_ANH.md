# Bàn giao V36 cho Thảo Anh

**BLIND_PROMPT_ALERT.** Trên Dev 280, khi cả v3 và A0 dùng prompt chung, toàn bộ CI95 của ΔPQ nằm dưới ngưỡng −0,05 của nhóm. Cảnh báo đăng ký kích hoạt vì v3 trượt thêm hai guard, `dark` (14 clip) và `vocal` (12 clip). Ba tiêu chí về mức thay đổi PQ, Mel-SSIM và AUROC khi đổi prompt đều nằm trong giới hạn đăng ký. [Báo cáo W4 và các guard](REPORT_V36.md#w4--blind-prompt-trên-dev-280)

## Dataset A0 cho official val

**Thảo Anh có thể dùng bản prompt gốc v1 ngay bằng tài khoản `aajayagh`.** Lượt đọc lại từ dataset đã xác minh đủ 3.500 FLAC của 500 nguồn, gồm SHA tệp, SHA PCM16 và 1.320.960 frame stereo 44,1 kHz mỗi clip. Cả 3.500 clip đều có tín hiệu. SHA-256 manifest là `19cd3eeea62e10835ca0520e6e88c4e9186d513c1a8f53dba637f0dfb40728ff`. [Dataset private v1](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-gt/versions/1) · [Manifest gốc](../../artifacts/v36/val/gt_a0_manifest.csv) · [Biên nhận đọc lại](../../artifacts/v36/val/gt_dataset_receipt.json)

Tài khoản `aajayagh` có quyền Reader và đã tải đúng manifest cùng FLAC ví dụ bên dưới. Bản prompt chung đã thu và kiểm SHA của cả 3.500 FLAC. Dataset private v1 đã ready. Kaggle đang kiểm lại nội dung trước khi cấp quyền đọc. [Kiểm quyền đọc](../../artifacts/v36/val/gt_reader_access.json) · [Các lượt sinh prompt chung](../../artifacts/v36/val/blind_generation_jobs.json)

Trong dataset, mở `a0_manifest.csv`, tìm dòng theo `sample_id` rồi ghép cột `path` với thư mục chứa CSV. Ví dụ, ID `1004606_deg1` trỏ tới `a0_gt_s0/1004606_deg1.flac`. Cột `sha256` dùng kiểm byte FLAC, `pcm_sha256` dùng kiểm PCM16 sau giải mã. Val có 275 nguồn từng dùng ở IAD. Giao nguồn với train và test đều rỗng. [Manifest val chính thức](../../artifacts/v36/val/val_manifest.csv) · [Audit theo nguồn](../../artifacts/v36/val/clean_splits_audit.json)

## Kết quả để quyết định γ

| Tập và phép so | Nguồn / clip | ΔPQ | CI95 theo nguồn | So với ngưỡng −0,05 của nhóm |
|---|---:|---:|---|---|
| Dev, v3 − A0, cùng prompt chung | 40 / 280 | −0,09457 | [−0,14375 đến −0,05029] | Cả khoảng dưới ngưỡng |
| Dev, v3 − A0, cùng prompt gốc | 40 / 280 | −0,07155 | [−0,11847 đến −0,03095] | Điểm dưới ngưỡng |
| Dev, v3 prompt chung − v3 prompt gốc | 40 / 280 | −0,00940 | [−0,02535 đến +0,00647] | So giữa hai prompt |
| Dev, A0 prompt chung − A0 prompt gốc | 40 / 280 | +0,01362 | [−0,00376 đến +0,03685] | So giữa hai prompt |
| Dev, γ=1 − A0, cùng prompt gốc | 40 / 280 | −0,04703 | [−0,09524 đến −0,00695] | Điểm đạt, CI trải qua ngưỡng |
| MedleyDB Sample, v3 − A0 | 2 / 16 | −0,07506 | [−0,37922 đến +0,22911] | Điểm dưới ngưỡng |
| MedleyDB Sample, γ=1 − A0 | 2 / 16 | −0,06848 | [−0,36476 đến +0,22780] | Điểm dưới ngưỡng |

γ=1 tái lập PQ 7,598208 và Mel-SSIM 0,791036 trên Dev. Trên `LizNelson_Rainfall` và `Phoenix_ScotchMorris`, γ=1 trừ v3 có ΔPQ +0,00658 [−0,00130 đến +0,01446]. CI95 BCa ghép theo nguồn, 2.000 lần, seed 20261119. Với hai bài, CI chỉ mang tính mô tả. Thảo Anh quyết định γ. [Đo γ=1 trên Dev](../../artifacts/v36/medley/gamma_vs_a0.json) · [MedleyDB theo từng bài](../../artifacts/v36/medley/summary.json)

Để hoàn tất bộ MedleyDB 5 bài/40 clip, cần đúng ba đoạn 30 giây của Falling Sparks (*Improvisation 2*), Fennel Cartwright (*Dear Tessie*) và Little Tybee (*The Alchemist*), kèm mốc cắt hoặc manifest của lượt cũ. Bảng đo mới dùng hai bài Sample, với A0 PQ 8,0076 và nhãn “regenerated, không so trực tiếp với số cũ”. [Tư liệu cần bổ sung](BLOCKED_FOR_BAO.md)

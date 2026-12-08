# Bàn giao V36 cho Thảo Anh

**BLIND_PROMPT_ALERT.** Trên Dev 280, khi cả v3 và A0 dùng prompt chung, toàn bộ CI95 của ΔPQ nằm dưới ngưỡng −0,05 của nhóm. Trong cùng phép so, Mel-SSIM tăng 0,20285 và FAD-CLAP giảm 0,06030. Cảnh báo kích hoạt vì số guard v3 trượt tăng từ 0 lên 2, ở `dark` (14 clip) và `vocal` (12 clip). [Báo cáo W4 và các guard](REPORT_V36.md#w4--blind-prompt-trên-dev-280)

## Hai bộ A0 cho official val

Tài khoản `aajayagh` có quyền Reader trên cả hai dataset private. Mỗi bản có 3.500 FLAC cho cùng 500 nguồn. Kaggle đã giải mã từng tệp, đối chiếu SHA-256 của tệp và PCM16, xác nhận mọi clip có tín hiệu và đủ 1.320.960 frame stereo ở 44,1 kHz. [Biên nhận prompt gốc](../../artifacts/v36/val/gt_dataset_receipt.json) · [Biên nhận prompt chung](../../artifacts/v36/val/blind_dataset_receipt.json)

| Prompt của A0 | SHA-256 của `a0_manifest.csv` | Dataset và manifest |
|---|---|---|
| Gốc của từng clip | `19cd3eeea62e10835ca0520e6e88c4e9186d513c1a8f53dba637f0dfb40728ff` | [Kaggle v1](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-gt/versions/1) · [CSV](../../artifacts/v36/val/gt_a0_manifest.csv) |
| `Restore and master this music track` | `cc2bef5aac4b9cd19e6893510c6d6fd257deb7ca4d0b790949a093b5d37f9b5c` | [Kaggle v1](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-blind/versions/1) · [CSV](../../artifacts/v36/val/blind_a0_manifest.csv) |

Tìm `sample_id` trong CSV, rồi mở đường dẫn ở cột `path` tính từ thư mục chứa CSV. Với `1004606_deg1`, Thảo Anh có thể mở `a0_gt_s0/1004606_deg1.flac` trong bản gốc và `a0_blind_s0/1004606_deg1.flac` trong bản prompt chung. Đã thử tải cả hai bằng tài khoản của Thảo Anh. [Kiểm quyền đọc bản gốc](../../artifacts/v36/val/gt_reader_access.json) · [Kiểm quyền đọc bản prompt chung](../../artifacts/v36/val/blind_reader_access.json)

Ghép hai CSV bằng `sample_id`. Cả 3.500 cặp trùng nguồn, shard, SHA input và số frame. Val có 275 nguồn từng dùng ở IAD. Giao nguồn với train và test đều rỗng. [Đối chiếu hai manifest](../../artifacts/v36/val/prompt_input_pairing.json) · [Audit theo nguồn](../../artifacts/v36/val/clean_splits_audit.json)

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

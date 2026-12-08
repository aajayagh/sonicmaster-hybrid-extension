BLIND_PROMPT_ALERT

# Báo cáo V36

## C1 — A0 cho official val

**Thảo Anh đã có quyền đọc bản prompt gốc v1. Kaggle đã mở và giải mã đủ 3.500 FLAC thuộc 500 nguồn từ chính dataset private.** SHA-256 của từng FLAC và từng mảng PCM16 đều khớp manifest của bộ sinh. Mỗi tệp có 1.320.960 frame stereo ở 44,1 kHz. Đỉnh PCM nhỏ nhất là 2.405. Tài khoản `aajayagh` đã tải lại manifest và FLAC `1004606_deg1` với SHA đúng. [Dataset private v1](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-gt/versions/1) · [Biên nhận đọc lại](../../artifacts/v36/val/gt_dataset_receipt.json) · [Biên nhận quyền đọc](../../artifacts/v36/val/gt_reader_access.json)

| Phép kiểm | Nguồn | Clip | Phạm vi | Ngưỡng ΔPQ ≥ −0,05 |
|---|---:|---:|---|---|
| Official val | 500 | 3.500 | Toàn bộ split | C1 sinh dữ liệu |
| Giao nguồn giữa val và train / test | 0 / 0 | — | Toàn bộ nguồn | — |
| Phần val mà IAD đã dùng | 275 | 1.562 | Biến thể focus_union | — |
| Mỗi shard trong năm shard | 100 | 700 | Bảy biến thể mỗi nguồn | — |
| FLAC prompt gốc đã đối chiếu trên dataset v1 | 500 | 3.500 | SHA của FLAC, PCM, số frame và đỉnh PCM | — |
| Tệp im lặng / tệp có mẫu không hữu hạn | — | 0 / 0 | Toàn bộ 3.500 FLAC | — |

SHA-256 của manifest input là `ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b`. SHA-256 của `a0_manifest.csv` trong dataset gốc là `19cd3eeea62e10835ca0520e6e88c4e9186d513c1a8f53dba637f0dfb40728ff`. Bản trong nhánh Git giữ nguyên byte từ Kaggle. [Manifest input](../../artifacts/v36/val/val_manifest.csv) · [Manifest FLAC prompt gốc](../../artifacts/v36/val/gt_a0_manifest.csv) · [Audit trùng nguồn](../../artifacts/v36/val/clean_splits_audit.json)

Bản prompt chung `Restore and master this music track` đã thu đủ 3.500 FLAC của 500 nguồn. Từng tệp khớp SHA ở đầu ra GPU. Cả 3.500 cặp khớp với bộ gốc về ID, nguồn, shard, SHA input và số frame. Dataset private v1 (ID 14149245) đã ready. Kaggle liệt kê đúng 3.500 đường dẫn với tổng 9.693.623.949 byte FLAC. Manifest v1 khớp byte gói upload, SHA-256 `cc2bef5aac4b9cd19e6893510c6d6fd257deb7ca4d0b790949a093b5d37f9b5c`. Lượt CPU `maitvng/sc203-v36-val-verify-blind-r1` đang đọc lại nội dung. [Dataset v1](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-blind/versions/1) · [Năm lượt GPU](../../artifacts/v36/val/blind_generation_jobs.json) · [Shard 0](../../artifacts/v36/val/blind_download_s0.json) · [Shard 1](../../artifacts/v36/val/blind_download_s1.json) · [Shard 2](../../artifacts/v36/val/blind_download_s2.json) · [Shard 3](../../artifacts/v36/val/blind_download_s3.json) · [Shard 4](../../artifacts/v36/val/blind_download_s4.json)

**Đã đối soát trên Kaggle đủ 3.500 input private của 500 nguồn.** Danh mục thực tế của năm dataset FLAC riêng và năm kernel Parquet khớp toàn bộ ID đã đăng ký. Trong 1.678 input Parquet, 611 ID val có khối nén chung với test và được lọc theo ID val trước khi giải mã waveform. Runner GPU đã đạt parity trên đủ 10 clip Dev trước bước sinh A0 val. [Receipt gộp cùng ref và phiên bản từng shard](../../artifacts/v36/val/input_readiness.json)

Cả năm job GPU private đã hoàn tất, mỗi job sinh đúng 700 clip từ cùng biên nhận parity và hai nguồn input đã đăng ký cho shard. [Năm job, phiên bản và SHA mã chạy](../../artifacts/v36/val/gt_generation_jobs.json)

| Shard | Nguồn | FLAC riêng | FLAC từ Parquet | Tổng input |
|---:|---:|---:|---:|---:|
| 0 | 100 | 398 | 302 | 700 |
| 1 | 100 | 324 | 376 | 700 |
| 2 | 100 | 353 | 347 | 700 |
| 3 | 100 | 372 | 328 | 700 |
| 4 | 100 | 375 | 325 | 700 |
| **Tổng** | **500** | **1.822** | **1.678** | **3.500** |

Đã thử trực tiếp bước chuẩn bị input của runner trên Kaggle CPU ở shard 3. Worker đọc đúng manifest khóa và đưa đủ 700 clip của 100 nguồn qua bước PCM16, gồm 372 FLAC riêng và 328 FLAC từ Parquet. Cả 700 đầu vào có 1.323.000 frame stereo ở 44,1 kHz. Số lượt suy luận A0 trong phép kiểm này bằng 0. [Receipt trên Kaggle](../../artifacts/v36/val/mount_s3.json)

## Parity, W4 và MedleyDB

Hai checkpoint khớp SHA-256. Danh sách 10 clip và giao thức W4 đã khóa trước khi suy luận. W4 dùng cùng backend CPU đã đối chiếu với A0 lưu trữ trên 10 clip. [Chọn clip](../../artifacts/v36/parity/selection.json) · [Giao thức W4](../../artifacts/v36/blind_prompt/protocol.json)

Đã xác thực WAV clean và input cho 40 nguồn/280 clip, cùng 280 WAV A0 gốc. Hai bài MedleyDB Sample có đủ 16 clip trên tám CASES. Hai scorer đã chấm mới cả bốn arm trên cùng 16 clip. [Manifest Sample](../../artifacts/v36/medley/sample_manifest.json)

### Kiểm tra scorer trên WAV A0 lưu trữ

Trên 10 clip đầu của hai nguồn Dev, sai khác PQ tuyệt đối lớn nhất giữa lần chấm mới và cột `pq_A0` là 0,0000047684. Cả 10 clip đều nằm trong biên ±0,01. Phép kiểm này dùng WAV A0 gốc đã xác minh byte. [10 hiệu PQ theo ID](../../artifacts/v36/parity/archived_a0_pq.json)

| Phép đo mới | Nguồn | Clip | Sai khác tối đa | So với ngưỡng −0,05 PQ |
|---|---:|---:|---:|---|
| Chấm lại WAV A0 lưu trữ trên Kaggle CPU | 2 | 10 | 0,0000047684 | Biên 0,05 lớn gấp 10.486 lần sai khác scorer |

Checkpoint PQ thực chấm có SHA-256 `a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32`. Cùng bộ tài nguyên này đã khóa hash CLAP và cấu hình RoBERTa. [Provenance scorer](../../artifacts/v36/blind_prompt/scorer_assets.json)

Trên `1029127_deg1`, CLAP đã xuất một embedding hữu hạn gồm 512 giá trị từ cửa sổ 441.000 frame, bắt đầu ở frame 439.980. [Receipt CLAP](../../artifacts/v36/blind_prompt/clap_check.json)

### Đối chiếu scorer phổ trên input và A0 lưu trữ

Trên 10 clip của hai nguồn, scorer phổ dùng cho W4 tái lập Mel-SSIM lịch sử với sai khác tuyệt đối tối đa 3,38 × 10⁻⁸. Bảy guard xuất hiện ở cùng các hàng như lần chấm cũ. Bảng dùng toàn bộ hàng trong tập parity cố định. Ngưỡng −0,05 PQ và CI so sánh hệ áp dụng ở phép đo W4 trên 40 nguồn. [Đối chiếu với bản lưu](../../artifacts/v36/parity/spectral_check/comparison.json) · [Điểm đo mới theo clip và arm](../../artifacts/v36/parity/spectral_check/spectral.json)

| Đại lượng | Số cặp đo mới / lưu trữ | Sai khác tuyệt đối lớn nhất |
|---|---:|---:|
| Mel-SSIM | 20 | 3,38 × 10⁻⁸ |
| Mel-KL×1000 | 20 | 0,00013871 |
| Reverb MSD | 10 | 0 |
| Sai số thuộc tính của 7 guard hiện diện | 18 | 8,67 × 10⁻⁸ |

### Parity v3 trên CPU Kaggle

Trên clip 1029127_deg1, hai đường suy luận cho cùng một chunk 8 s trùng nhau đến max abs bằng 0. Với cả đoạn đã căn teacher và xuất PCM16, Mel-SSIM bằng 0,76003850, chênh −0,000000089 so với điểm v3 đã lưu. Đây là phép kiểm kỹ thuật trên một clip và một nguồn. Biên chấp nhận cho chunk là 0,0001. [Receipt CPU](../../artifacts/v36/parity/v3_cpu_check.json)

Kiểm toán thống kê trên dữ liệu tổng hợp, B = 2.000, cho sai khác lớn nhất giữa hai cận BCa và SciPy là 5,55 × 10⁻¹⁶. FAD tính từ số lần nguồn được rút và từ danh sách embedding có lặp khác nhau 3,38 × 10⁻¹⁴. [Kiểm tra phương pháp](../../artifacts/v36/blind_prompt/statistics_check.json)

### A0 tái sinh trên CPU Kaggle

Trên `1029127_deg1`, A0 tái sinh bằng fp32 từ 1.323.000 frame đầu vào cho 1.320.960 frame đầu ra, cùng độ dài với A0 gốc. Hash WAV khác, sai khác PCM tuyệt đối lớn nhất là 0,00091553. PQ mới bằng 6,81619024, thấp hơn điểm lưu trữ 0,00001335 và nằm trong biên ±0,01 cho clip này. Phép kiểm 10 clip cho đường CPU của MedleyDB dùng lại waveform trên. [Receipt một clip](../../artifacts/v36/parity/a0_cpu_waveform.json)

**Cả 10 clip thuộc hai nguồn đều đạt dung sai A0 ±0,01 PQ và chunk v3 có sai khác tuyệt đối bằng 0.** Cả 10 WAV tái sinh có hash khác bản lưu. Sai khác tuyệt đối lớn nhất về PQ là 0,00011826. Tám clip nằm trong mốc kiểm nhanh 0,00005, bằng 1/1.000 biên khoa học 0,05. [Receipt parity 10 clip](../../artifacts/v36/parity/medley_cpu_result.json)

Hai clip vượt mốc kiểm nhanh là `1033260_deg1` (ΔPQ +0,00008726) và `1033260_deg3` (−0,00011826). Sai khác đỉnh trên PCM16 lần lượt là 1 và 63 đơn vị lượng tử. Cả 10 cặp đầu ra đều là PCM16 stereo 44,1 kHz, có 1.320.960 frame và độ trễ giữa hai bản bằng 0 mẫu. Bước căn teacher với input cũng chọn cùng độ trễ trên từng cặp. Sai khác Mel-SSIM tối đa là 0,00000237 và sai khác PQ do chấm lại chính WAV lưu trữ tối đa là 0,00000477. [PCM, độ trễ, prompt đăng ký và điểm từng clip](../../artifacts/v36/parity/cpu_audio_diagnostics.json)

Trên tập parity cố định, sai khác PQ tuyệt đối trung bình là 0,00002756, nhỏ hơn mốc 0,00005. Hiệu PQ trung bình có dấu là −0,00000839. Sau khi kiểm riêng hai clip trên, V36 dùng cùng backend CPU cho suy luận Dev và MedleyDB. Năm shard A0 val có cổng GPU riêng. [Tổng hợp số học trên Kaggle](../../artifacts/v36/parity/cpu_parity_summary.json)

### Đối chiếu GPU trên 10 clip Dev

Tesla T4 tái tạo đúng từng byte của cả 10 WAV A0 lưu trữ khi dùng prompt gốc. Mười clip thuộc hai nguồn Dev đã đăng ký. Mỗi đầu ra có 1.320.960 frame, khớp WAV gốc. Phép so chunk v3 cũng đạt trên cả 10 clip. [Biên nhận Kaggle và SHA từng WAV](../../artifacts/v36/parity/result.json)

| Phép kiểm | Nguồn / clip | Kết quả | Tiêu chí |
|---|---:|---:|---|
| SHA-256 của WAV A0 mới so với WAV gốc | 2 / 10 | 10/10 trùng | Khớp byte |
| Sai khác PCM tuyệt đối lớn nhất | 2 / 10 | 0 | Khớp mẫu |
| Sai khác tuyệt đối lớn nhất của chunk v3 | 2 / 10 | 0 | < 0,0001 |

## Tái lập γ=1 trên Dev 280

Arm `B2_gamma1` đạt hai dung sai đã đăng ký trên 40 nguồn và 280 clip với A0_gt gốc. Hai shard CPU dùng cùng checkpoint v3 và scorer Audiobox đã khóa. CI95 BCa dùng 2.000 lần lấy mẫu ghép theo nguồn, seed 20261119. [Receipt tổng hợp](../../artifacts/v36/medley/gamma_gate.json) · [Điểm và hiệu từng clip](../../artifacts/v36/medley/gamma_dev_scores.csv)

| Đại lượng | Nguồn / clip | Đo mới | CI95 | Mốc tái lập | Dung sai |
|---|---:|---:|---|---:|---:|
| All PQ | 40 / 280 | 7,598208 | [7,398042 đến 7,750062] | 7,5982 | ±0,01 |
| All Mel-SSIM | 40 / 280 | 0,791036 | [0,771852 đến 0,808467] | 0,7910 | ±0,002 |

Độ lệch tuyệt đối lớn nhất theo clip so với cùng arm lưu trữ là 0,00015021 PQ và 0,00001005 Mel-SSIM. Bảng lịch sử của nhóm ghi PQ 7,5982 cho γ=1 và 7,6452 cho A0. [Bảng Dev lịch sử](../../artifacts/10_extension/v5/oracle_b2_dev280/results_table.md)

**Theo ước lượng điểm trên Dev, γ=1 đạt ngưỡng của nhóm với khoảng cách 0,00297 PQ.** CI95 của ΔPQ trải qua hai phía của ngưỡng −0,05 và nằm hoàn toàn dưới 0. Hai lượt chấm CPU dùng cùng checkpoint Audiobox và cùng số frame cho từng ID. Phép bootstrap giữ cặp γ=1 và A0_gt trong mỗi nguồn. Thảo Anh quyết định γ. [Kết quả ghép](../../artifacts/v36/medley/gamma_vs_a0.json) · [280 cặp PQ](../../artifacts/v36/medley/gamma_vs_a0.csv)

| Phép đo mới | Nguồn / clip | PQ hoặc ΔPQ | CI95 BCa | So với ngưỡng −0,05 PQ |
|---|---:|---:|---|---|
| A0_gt | 40 / 280 | 7,64524 | [7,47492 đến 7,78358] | Mốc so |
| γ=1 trừ A0_gt | 40 / 280 | −0,04703 | [−0,09524 đến −0,00695] | Ước lượng điểm cao hơn ngưỡng 0,00297 |

## MedleyDB — Mốc nhóm báo ngày 30/11

Bảng tham khảo dưới đây dùng số Bảo cung cấp cho bộ cũ gồm 5 bài và 40 clip. Hàng A1 thấp hơn A0 0,0469 PQ trên toàn bộ bộ cũ. Bảng đo mới của V36 bên dưới dùng hai bài Sample và cùng lượt chấm cho cả bốn arm.

| Arm cũ | Nguồn / clip | All PQ | All Mel-SSIM | ΔPQ so với A0 cũ |
|---|---:|---:|---:|---:|
| A0 | 5 / 40 | 7,6707 | — | — |
| A1 | 5 / 40 | 7,6238 | 0,8625 | −0,0469 |

Bản ghi tóm tắt Bảo cung cấp chưa cho số V3 cũ. Scorer dùng Mel mono và chuẩn hóa theo đỉnh. Vì vậy input của hai trường hợp volume và stereo đã có thể gần 1 Mel-SSIM.

<!-- V36 medley BEGIN -->
## MedleyDB — Đo ngoài miền

Trên 2 bài và 16 clip, v3 **nằm dưới ngưỡng −0,05 PQ** của nhóm. ΔPQ ghép với A0 là −0,0751 [−0,3792 đến +0,2291].

Với γ=1, ΔPQ so với A0 là −0,0685 [−0,3648 đến +0,2278]. Ước lượng điểm **dưới ngưỡng**. Hiệu PQ ghép theo bài giữa γ=1 và v3 là +0,0066 [−0,0013 đến +0,0145]. Thảo Anh quyết định γ.

CI95 BCa lấy mẫu ghép theo bài 2.000 lần, seed 20261119. Với hai bài Sample, các khoảng chỉ mang tính mô tả. Ba đoạn 30 s còn thiếu để đo đủ bộ năm bài. [Nguồn đang thiếu](BLOCKED_FOR_BAO.md)

| Bài / tổng | Arm | Nguồn / clip | Mel-SSIM | Mel-KL×1000 | FAD-CLAP | PQ | Reverb MSD | ΔPQ với A0 | Ngưỡng −0,05 |
|---|---|---|---|---|---|---|---|---|---|
| all | input | 2 / 16 | 0,9471 [0,9415 đến 0,9527] | 0,4906 [0,4268 đến 0,5545] | 0,0321 [0,0267 đến 0,0376] | 7,8671 [7,4679 đến 8,2663] | 0,1593 [0,1570 đến 0,1616] | — | — |
| all | A0 | 2 / 16 | 0,6400 [0,6261 đến 0,6539] | 0,9771 [0,7209 đến 1,2334] | 0,2781 [0,2330 đến 0,3223] | 8,0076 [8,0070 đến 8,0082] | 0,2870 [0,2487 đến 0,3253] | — | — |
| all | v3 | 2 / 16 | 0,8996 [0,8810 đến 0,9181] | 0,8432 [0,5125 đến 1,1739] | 0,0871 [0,0554 đến 0,1199] | 7,9326 [7,6290 đến 8,2361] | 0,2356 [0,1970 đến 0,2743] | −0,0751 [−0,3792 đến +0,2291] | Dưới ngưỡng |
| all | v3_gamma1 | 2 / 16 | 0,8877 [0,8678 đến 0,9077] | 0,8280 [0,5152 đến 1,1409] | 0,0904 [0,0553 đến 0,1271] | 7,9391 [7,6435 đến 8,2348] | 0,2578 [0,2227 đến 0,2929] | −0,0685 [−0,3648 đến +0,2278] | Dưới ngưỡng |
| LizNelson_Rainfall | input | 1 / 8 | 0,9415 | 0,4268 | 0,0283 | 8,2663 | 0,1616 | — | — |
| LizNelson_Rainfall | A0 | 1 / 8 | 0,6261 | 0,7209 | 0,2386 | 8,0070 | 0,2487 | — | — |
| LizNelson_Rainfall | v3 | 1 / 8 | 0,9181 | 0,5125 | 0,0584 | 8,2361 | 0,1970 | +0,2291 | Đạt |
| LizNelson_Rainfall | v3_gamma1 | 1 / 8 | 0,9077 | 0,5152 | 0,0582 | 8,2348 | 0,2227 | +0,2278 | Đạt |
| Phoenix_ScotchMorris | input | 1 / 8 | 0,9527 | 0,5545 | 0,0399 | 7,4679 | 0,1570 | — | — |
| Phoenix_ScotchMorris | A0 | 1 / 8 | 0,6539 | 1,2334 | 0,3314 | 8,0082 | 0,3253 | — | — |
| Phoenix_ScotchMorris | v3 | 1 / 8 | 0,8810 | 1,1739 | 0,1260 | 7,6290 | 0,2743 | −0,3792 | Dưới ngưỡng |
| Phoenix_ScotchMorris | v3_gamma1 | 1 / 8 | 0,8678 | 1,1409 | 0,1336 | 7,6435 | 0,2929 | −0,3648 | Dưới ngưỡng |

Mel-SSIM ngay ở input là 1,0000 cho volume và 1,0000 cho stereo. Scorer cộng hai kênh thành mono và chuẩn hóa theo đỉnh, nên hai hàng này có thể gần 1 ngay trước phục hồi.

**regenerated, không so trực tiếp với số cũ**

[Điểm đo mới và CI](../../artifacts/v36/medley/summary.json) · [Từng clip](../../artifacts/v36/medley/per_clip.csv)
<!-- V36 medley END -->

<!-- V36 blind_prompt BEGIN -->
## W4 — Blind-Prompt trên Dev 280

Trên 40 nguồn và 280 clip, v3 với prompt chung trượt 2 guard. Với prompt gốc, v3 trượt 0 guard. Các guard trượt với prompt chung gồm `dark`, `vocal`.

Khi đổi từ prompt gốc sang prompt chung, PQ của v3 thay đổi −0,0094 [−0,0254 đến +0,0065]. Khi cả hai cùng dùng prompt chung, v3 trừ A0 có ΔPQ −0,0946 [−0,1437 đến −0,0503]. Toàn bộ CI95 nằm dưới ngưỡng −0,05 PQ. Cùng phép so này cho ΔMel-SSIM +0,2029 [+0,1849 đến +0,2231] và ΔFAD-CLAP −0,0603 [−0,0751 đến −0,0377].

### Bốn điều kiện cảnh báo trên All

| Chỉ số | Prompt chung so với prompt gốc của v3 | Điều kiện đã đăng ký | Kích hoạt |
|---|---|---|---|
| ΔPQ | −0,0094 [−0,0254 đến +0,0065] | ≤ −0,05 và cận trên CI95 < 0 | Không |
| ΔMel-SSIM | −0,0026 [−0,0064 đến −0,0002] | ≤ −0,02 và cận trên CI95 < 0 | Không |
| Số guard trượt | 0 → 2 | Tăng khi dùng prompt chung | Có |
| ΔAUROC reverb | −0,0100 [−0,0269 đến +0,0024] | < −0,05 | Không |

Các khoảng trong ngoặc vuông là CI95 BCa ghép cặp theo nguồn, B = 2.000, seed 20261119. Cột ngưỡng so ước lượng điểm ΔPQ với −0,05. Tất cả arm được chấm mới trong cùng lượt của từng scorer. Checkpoint Audiobox thực chấm có SHA-256 `a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32`.

### Điểm đo mới trên All

| Arm | Nguồn / clip | Mel-SSIM | Mel-KL×1000 | FAD-CLAP | PQ | Reverb MSD | ΔPQ so với A0 cùng prompt | Ngưỡng −0,05 |
|---|---|---|---|---|---|---|---|---|
| input | 40 / 280 | 0,7852 [0,7654 đến 0,8061] | 5,1335 [4,4299 đến 5,8878] | 0,2043 [0,1944 đến 0,1986] | 7,0311 [6,7806 đến 7,2414] | 0,5309 [0,4925 đến 0,5694] | — | — |
| A0_gt | 40 / 280 | 0,6064 [0,5904 đến 0,6229] | 1,1064 [0,9303 đến 1,5587] | 0,1674 [0,1585 đến 0,1593] | 7,6452 [7,4749 đến 7,7836] | 0,3853 [0,3554 đến 0,4133] | — | — |
| v3_gt | 40 / 280 | 0,8089 [0,7917 đến 0,8245] | 0,9932 [0,8204 đến 1,3974] | 0,1036 [0,1014 đến 0,1017] | 7,5737 [7,3786 đến 7,7256] | 0,3791 [0,3489 đến 0,4081] | −0,0716 [−0,1185 đến −0,0310] | Dưới ngưỡng |
| A0_blind | 40 / 280 | 0,6034 [0,5881 đến 0,6191] | 1,4048 [1,1725 đến 2,0299] | 0,1692 [0,1599 đến 0,1613] | 7,6589 [7,4886 đến 7,7937] | 0,3984 [0,3659 đến 0,4268] | — | — |
| v3_blind | 40 / 280 | 0,8063 [0,7899 đến 0,8217] | 1,3630 [1,1225 đến 1,9904] | 0,1089 [0,1059 đến 0,1061] | 7,5643 [7,3655 đến 7,7184] | 0,3933 [0,3600 đến 0,4233] | −0,0946 [−0,1437 đến −0,0503] | Dưới ngưỡng |

Trên All, ước lượng điểm FAD-CLAP tuyệt đối nằm ngoài khoảng BCa của chính nó ở 5/5 arm. Các khoảng cho ΔFAD-CLAP trong những bảng dưới lấy hiệu giữa hai arm ở từng lần rút lại nguồn.

### v3_blind trừ v3_gt

| Nhóm | Nguồn / clip | ΔPQ | ΔMel-SSIM | ΔMel-KL×1000 | ΔFAD-CLAP | ΔReverb MSD | Ngưỡng −0,05 PQ |
|---|---|---|---|---|---|---|---|
| All | 40 / 280 | −0,0094 [−0,0254 đến +0,0065] | −0,0026 [−0,0064 đến −0,0002] | +0,3698 [+0,2800 đến +0,5731] | +0,0053 [+0,0008 đến +0,0084] | +0,0142 [+0,0090 đến +0,0218] | — |
| Reverb | 38 / 106 | −0,0459 [−0,0805 đến −0,0209] | −0,0015 [−0,0066 đến +0,0017] | +0,3860 [+0,2701 đến +0,5176] | +0,0132 [+0,0031 đến +0,0232] | +0,0142 [+0,0090 đến +0,0218] | — |
| Non-Reverb | 40 / 174 | +0,0128 [−0,0006 đến +0,0322] | −0,0032 [−0,0075 đến −0,0004] | +0,3599 [+0,2430 đến +0,6602] | +0,0024 [−0,0009 đến +0,0049] | — | — |
| Clip | 31 / 48 | −0,0291 [−0,0963 đến +0,0250] | −0,0016 [−0,0071 đến +0,0040] | +0,1935 [+0,0968 đến +0,3079] | −0,0055 [−0,0139 đến +0,0024] | +0,0262 [+0,0060 đến +0,0568] | — |
| Single | 40 / 160 | +0,0115 [+0,0007 đến +0,0320] | −0,0018 [−0,0053 đến +0,0001] | +0,2047 [+0,1350 đến +0,3396] | +0,0032 [+0,0003 đến +0,0066] | +0,0051 [+0,0009 đến +0,0119] | — |
| Multiple | 40 / 120 | −0,0373 [−0,0717 đến −0,0090] | −0,0036 [−0,0088 đến +0,0007] | +0,5900 [+0,4232 đến +0,8811] | +0,0098 [+0,0012 đến +0,0189] | +0,0197 [+0,0127 đến +0,0292] | — |

### v3_blind trừ A0_blind

| Nhóm | Nguồn / clip | ΔPQ | ΔMel-SSIM | ΔMel-KL×1000 | ΔFAD-CLAP | ΔReverb MSD | Ngưỡng −0,05 PQ |
|---|---|---|---|---|---|---|---|
| All | 40 / 280 | −0,0946 [−0,1437 đến −0,0503] | +0,2029 [+0,1849 đến +0,2231] | −0,0419 [−0,1089 đến +0,0262] | −0,0603 [−0,0751 đến −0,0377] | −0,0052 [−0,0124 đến +0,0019] | Dưới ngưỡng |
| Reverb | 38 / 106 | −0,1969 [−0,2765 đến −0,1439] | +0,0860 [+0,0729 đến +0,1014] | −0,0278 [−0,1316 đến +0,0476] | +0,0408 [+0,0241 đến +0,0603] | −0,0052 [−0,0124 đến +0,0019] | Dưới ngưỡng |
| Non-Reverb | 40 / 174 | −0,0322 [−0,0819 đến +0,0335] | +0,2740 [+0,2546 đến +0,2960] | −0,0504 [−0,1240 đến +0,0350] | −0,1090 [−0,1174 đến −0,0915] | — | Đạt |
| Clip | 31 / 48 | −0,1340 [−0,2172 đến +0,0421] | +0,2094 [+0,1786 đến +0,2443] | −0,0755 [−0,2110 đến +0,1394] | −0,0851 [−0,1083 đến −0,0425] | −0,0194 [−0,0359 đến −0,0040] | Dưới ngưỡng |
| Single | 40 / 160 | −0,0451 [−0,0917 đến −0,0010] | +0,2478 [+0,2248 đến +0,2737] | −0,1170 [−0,2036 đến −0,0545] | −0,0883 [−0,1045 đến −0,0578] | −0,0053 [−0,0149 đến +0,0046] | Đạt |
| Multiple | 40 / 120 | −0,1605 [−0,2315 đến −0,1003] | +0,1429 [+0,1242 đến +0,1611] | +0,0583 [−0,0242 đến +0,1846] | −0,0174 [−0,0381 đến +0,0069] | −0,0051 [−0,0122 đến +0,0014] | Dưới ngưỡng |

### A0_blind trừ A0_gt

| Nhóm | Nguồn / clip | ΔPQ | ΔMel-SSIM | ΔMel-KL×1000 | ΔFAD-CLAP | ΔReverb MSD | Ngưỡng −0,05 PQ |
|---|---|---|---|---|---|---|---|
| All | 40 / 280 | +0,0136 [−0,0038 đến +0,0368] | −0,0030 [−0,0059 đến −0,0013] | +0,2984 [+0,2078 đến +0,4836] | +0,0018 [−0,0025 đến +0,0060] | +0,0132 [+0,0083 đến +0,0200] | — |
| Reverb | 38 / 106 | −0,0384 [−0,0682 đến −0,0143] | −0,0040 [−0,0082 đến −0,0014] | +0,3451 [+0,2197 đến +0,4739] | +0,0049 [−0,0038 đến +0,0140] | +0,0132 [+0,0083 đến +0,0200] | — |
| Non-Reverb | 40 / 174 | +0,0453 [+0,0261 đến +0,0728] | −0,0024 [−0,0055 đến −0,0002] | +0,2700 [+0,1591 đến +0,5197] | +0,0002 [−0,0045 đến +0,0043] | — | — |
| Clip | 31 / 48 | +0,0074 [−0,0562 đến +0,0703] | −0,0030 [−0,0079 đến −0,0001] | +0,2027 [+0,0931 đến +0,3320] | +0,0004 [−0,0162 đến +0,0093] | +0,0250 [+0,0023 đến +0,0531] | — |
| Single | 40 / 160 | +0,0355 [+0,0193 đến +0,0666] | −0,0011 [−0,0033 đến +0,0005] | +0,1485 [+0,0712 đến +0,2814] | −0,0004 [−0,0046 đến +0,0052] | +0,0037 [+0,0002 đến +0,0086] | — |
| Multiple | 40 / 120 | −0,0156 [−0,0453 đến +0,0118] | −0,0055 [−0,0094 đến −0,0025] | +0,4983 [+0,3533 đến +0,7509] | +0,0057 [−0,0017 đến +0,0141] | +0,0189 [+0,0120 đến +0,0285] | — |

### v3_gt trừ A0_gt

| Nhóm | Nguồn / clip | ΔPQ | ΔMel-SSIM | ΔMel-KL×1000 | ΔFAD-CLAP | ΔReverb MSD | Ngưỡng −0,05 PQ |
|---|---|---|---|---|---|---|---|
| All | 40 / 280 | −0,0716 [−0,1185 đến −0,0310] | +0,2025 [+0,1849 đến +0,2231] | −0,1133 [−0,1816 đến −0,0505] | −0,0638 [−0,0771 đến −0,0417] | −0,0062 [−0,0132 đến +0,0006] | Dưới ngưỡng |
| Reverb | 38 / 106 | −0,1895 [−0,2645 đến −0,1362] | +0,0836 [+0,0711 đến +0,0981] | −0,0687 [−0,1750 đến −0,0051] | +0,0325 [+0,0151 đến +0,0512] | −0,0062 [−0,0132 đến +0,0006] | Dưới ngưỡng |
| Non-Reverb | 40 / 174 | +0,0003 [−0,0494 đến +0,0630] | +0,2749 [+0,2562 đến +0,2969] | −0,1404 [−0,2161 đến −0,0569] | −0,1112 [−0,1183 đến −0,0949] | — | Đạt |
| Clip | 31 / 48 | −0,0976 [−0,1762 đến +0,0711] | +0,2080 [+0,1772 đến +0,2438] | −0,0663 [−0,1797 đến +0,1156] | −0,0792 [−0,1055 đến −0,0402] | −0,0206 [−0,0351 đến −0,0083] | Dưới ngưỡng |
| Single | 40 / 160 | −0,0212 [−0,0671 đến +0,0255] | +0,2486 [+0,2261 đến +0,2740] | −0,1732 [−0,2574 đến −0,1081] | −0,0919 [−0,1051 đến −0,0671] | −0,0068 [−0,0161 đến +0,0030] | Đạt |
| Multiple | 40 / 120 | −0,1387 [−0,2047 đến −0,0854] | +0,1410 [+0,1226 đến +0,1597] | −0,0334 [−0,1082 đến +0,0752] | −0,0215 [−0,0411 đến +0,0023] | −0,0058 [−0,0124 đến +0,0009] | Dưới ngưỡng |

MSD chỉ dùng các clip có reverb trong từng hàng. FAD của mỗi nhóm và mỗi lần bootstrap đều tính từ embedding gộp.

### Radar và 15 guard

AUROC reverb từ u_loc là 0,9504 [0,9211 đến 0,9711] khi dùng prompt gốc và 0,9404 [0,9022 đến 0,9658] khi dùng prompt chung. Hiệu là −0,0100 [−0,0269 đến +0,0024].

| Nhóm | Nguồn / clip | u_eff v3_gt | u_eff v3_blind | Guard trượt gt | Guard trượt blind |
|---|---|---|---|---|---|
| All | 40 / 280 | 0,2861 [0,2450 đến 0,3304] | 0,2734 [0,2359 đến 0,3164] | 0 | 2 |
| Reverb | 38 / 106 | 0,6071 [0,5401 đến 0,6744] | 0,5802 [0,5033 đến 0,6509] | 0 | 0 |
| Non-Reverb | 40 / 174 | 0,0905 [0,0684 đến 0,1258] | 0,0866 [0,0621 đến 0,1205] | 0 | 0 |
| Clip | 31 / 48 | 0,2818 [0,2012 đến 0,3613] | 0,2567 [0,1793 đến 0,3378] | 0 | 0 |
| Single | 40 / 160 | 0,1714 [0,1303 đến 0,2263] | 0,1587 [0,1182 đến 0,2129] | 1 | 0 |
| Multiple | 40 / 120 | 0,4390 [0,3793 đến 0,4942] | 0,4264 [0,3728 đến 0,4792] | 0 | 1 |

| Guard All | Clip | Đủ điều kiện | Hiệu chuẩn hóa v3_gt | Hiệu chuẩn hóa v3_blind | Arm v3 trượt |
|---|---|---|---|---|---|
| airy | 6 | Không | −0,0782 | −0,0697 | — |
| boom | 13 | Có | +0,0138 | +0,0171 | — |
| bright | 19 | Có | −0,0028 | −0,0021 | — |
| clarity | 8 | Không | −0,1243 | +0,0735 | — |
| clip | 48 | Có | −0,0061 | +0,0064 | — |
| comp | 51 | Có | −0,0668 | +0,0048 | — |
| dark | 14 | Có | +0,0161 | +0,0854 | v3_blind |
| mic | 26 | Có | +0,0040 | +0,0254 | — |
| mud | 14 | Có | +0,0093 | −0,0004 | — |
| punch | 20 | Có | −0,0918 | −0,0682 | — |
| stereo | 40 | Có | +0,0273 | +0,0073 | — |
| vocal | 12 | Có | −0,0166 | +0,0655 | v3_blind |
| volume | 22 | Có | +0,0004 | +0,0002 | — |
| warm | 9 | Không | −0,0022 | +0,0288 | — |
| xband | 32 | Có | +0,0032 | −0,0117 | — |

Bảng guard dùng A0 cùng prompt làm mốc. Trong phép kiểm phụ lấy A0_gt làm mốc chung, v3_gt trượt 0 guard, v3_blind trượt 8 và A0_blind trượt 8. [Điểm và CI theo nhóm](../../artifacts/v36/blind_prompt/summary.json) · [Từng clip](../../artifacts/v36/blind_prompt/per_clip.csv)

[Phổ và lỗi guard từng clip](../../artifacts/v36/blind_prompt/spectral_r1/spectral.json) · [Radar từng clip](../../artifacts/v36/blind_prompt/spectral_r1/radar.json)
<!-- V36 blind_prompt END -->

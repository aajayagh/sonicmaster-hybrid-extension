# Báo cáo V36

## C1 — Manifest val

Val có đủ 500 nguồn và 3.500 clip, giao theo source_id với train và test đều rỗng. Kernel CPU private R2 tải metadata theo khoảng, đối chiếu SHA-256 của toàn bộ JSONL với Git LFS và xuất CSV từ đúng split. [Audit](../../artifacts/v36/val/clean_splits_audit.json) · [Manifest](../../artifacts/v36/val/val_manifest.csv)

| Đại lượng đo mới | Nguồn | Clip | CI95 | So với ngưỡng −0,05 PQ |
|---|---:|---:|---|---|
| Val chính thức | 500 | 3.500 | Đếm toàn bộ | Chưa có PQ |
| Giao val ∩ train | 0 | — | Đếm toàn bộ | — |
| Giao val ∩ test | 0 | — | Đếm toàn bộ | — |
| IAD cũ có mặt trong val | 275 | — | Đếm toàn bộ | — |
| Mỗi shard trong 5 shard | 100 | 700 | Đếm toàn bộ | — |
| A0 prompt gốc đã thu và khớp SHA (shard 0, 1, 3) | 300 | 2.100 | Đếm tệp | — |

SHA-256 của CSV là `ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b`. **Đã nhận và đối chiếu SHA-256 của 2.100/3.500 FLAC A0 prompt gốc.** Ba shard 0, 1 và 3 có đúng 300 nguồn, mỗi nguồn bảy clip. Từng tệp khớp output của worker. Các biên nhận ghi đủ 1.320.960 frame/clip và đỉnh PCM dương cho cả 2.100 clip. Bước đọc lại dataset riêng tư sẽ thực hiện khi đủ năm shard. [Shard 0](../../artifacts/v36/val/gt_download_s0.json) · [Shard 1](../../artifacts/v36/val/gt_download_s1.json) · [Shard 3](../../artifacts/v36/val/gt_download_s3.json)

**Đã đối soát trên Kaggle đủ 3.500 input private của 500 nguồn.** Danh mục thực tế của năm dataset FLAC riêng và năm kernel Parquet khớp toàn bộ ID đã đăng ký. Trong 1.678 input Parquet, 611 ID val có khối nén chung với test và được lọc theo ID val trước khi giải mã waveform. Runner GPU đã đạt parity trên đủ 10 clip Dev trước bước sinh A0 val. [Receipt gộp cùng ref và phiên bản từng shard](../../artifacts/v36/val/input_readiness.json)

Kaggle đã nhận đủ năm job GPU private để sinh A0 từ prompt gốc trên 500 nguồn, mỗi job phụ trách 700 clip. Từng job dùng cùng biên nhận parity và đúng hai nguồn input của shard. Số FLAC bàn giao sẽ được xác nhận khi đọc lại dataset private. [Năm job, phiên bản và SHA mã chạy](../../artifacts/v36/val/gt_generation_jobs.json)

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

Đã xác minh đủ 840 FLAC suy luận trên 40 nguồn và 280 clip Dev. Mỗi clip có ba đầu ra mới gồm `A0_blind`, `v3_gt` và `v3_blind`. Tất cả dùng cùng cấu hình CPU đã đạt parity. Prompt chung là `Restore and master this music track`. [Danh sách shard và SHA](../../artifacts/v36/blind_prompt/inference.json)

Scorer phổ đã chấm mới đủ 1.400 hàng trên năm arm. Cả 280 clip có Mel-SSIM và Mel-KL cho từng arm, 106 clip có reverb có thêm MSD. Tệp điểm chứa đủ 15 loại guard đã đăng ký. Cả 560 cặp giá trị radar `u_loc` và `u_eff` của hai arm v3 khớp biên nhận suy luận theo ID. [Phổ và lỗi từng guard](../../artifacts/v36/blind_prompt/spectral_r1/spectral.json) · [Radar theo clip](../../artifacts/v36/blind_prompt/spectral_r1/radar.json) · [Nguồn và khoảng frame](../../artifacts/v36/blind_prompt/spectral_r1/score_provenance.json)

Scorer PQ/CLAP đang chấm cùng năm arm. Lượt gộp trên Kaggle sẽ dùng cả hai bộ điểm để tính các hiệu ghép theo nguồn và xét bốn điều kiện cảnh báo. [Giao thức W4](../../artifacts/v36/blind_prompt/protocol.json)
<!-- V36 blind_prompt END -->

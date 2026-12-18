# Kết quả thực hiện plan Hybrid V5

Cập nhật 10/12/2026. Nhánh `codex/v5-plan` tiếp nối bàn giao V36 tại `aac5149`. Pilot Train dùng để fit, Pilot Val để chọn epoch hoặc ngưỡng và Dev 280 để so biến thể. Các phép W1, W2 và W5 trên Locked Confirm chỉ phân tích ứng viên đã khóa. [Plan của nhóm](../methods/v5/PLAN_HYBRID_V5_FINAL.md) · [Bàn giao thí nghiệm W4 và hai bộ A0](../v36/HANDOFF_FOR_THAO_ANH.md)

## C2. Chia 500 nguồn official validation

Đã khóa 420 nguồn cho huấn luyện và 80 nguồn cho validation. Cả bảy biến thể của mỗi `source_id` luôn thuộc cùng một tập. C2 lấy toàn bộ 500 nguồn từ official validation. Lượt pilot 400/80 trước đó lấy nguồn từ Official Test. Hàng Official Test trong bảng dùng thống kê nhãn suy hao từ metadata. [Danh sách nguồn C2](../../artifacts/10_extension/v5/clean_retrain/clean_splits.json) · [Nguồn dữ liệu pilot và C2](../methods/v5/PLAN_HYBRID_V5_FINAL.md)

| Tập | Nguồn | Clip | Một suy hao | Hai suy hao | Ba suy hao | Clip có reverb | Tỷ lệ reverb |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train_V5_Clean | 420 | 2.940 | 1.680 | 840 | 420 | 1.125 | 38,27% |
| Val_V5_Clean | 80 | 560 | 320 | 160 | 80 | 214 | 38,21% |
| Official validation | 500 | 3.500 | 2.000 | 1.000 | 500 | 1.339 | 38,26% |
| Official Test | 1.000 | 7.000 | 4.000 | 2.000 | 1.000 | 2.676 | 38,23% |

Mỗi nguồn có bốn clip với một suy hao, hai clip với hai suy hao và một clip với ba suy hao. Bộ chia phân 500 nguồn thành 17 tầng theo số clip có reverb trong nhóm một suy hao và nhóm nhiều suy hao. Mỗi tầng dành khoảng 80/500 số nguồn cho validation. Khi làm tròn lên hoặc xuống, bộ chia ưu tiên giảm độ lệch tỷ lệ reverb lớn nhất của hai tập so với Official Test. Trong mỗi tầng, nguồn được chọn theo thứ tự SHA-256 của chuỗi `seed:source_id` với seed `20261201`. [Mã tạo bản chia](../../scripts/extension/v5_clean_splits.py)

Kiểm tra độc lập trên metadata gốc cho **0 nguồn trùng** giữa train C2 và validation C2. Hợp của hai tập cũng có **0 nguồn trùng** với 1.000 nguồn Official Test và **0 nguồn trùng** với 23.500 nguồn train gốc của SonicMaster. Về lịch sử sử dụng, 275 nguồn từng xuất hiện trong IAD, gồm 227 nguồn ở train C2 và 48 nguồn ở validation C2. [Ba phép kiểm tra](../../artifacts/10_extension/v5/clean_retrain/clean_splits.json) · [Danh sách IAD từ C1](../../artifacts/v36/val/clean_splits_audit.json)

C3 dùng `train_sources` và `val_sources` để lọc `val_manifest.csv` theo `source_id`, rồi ghép A0 bằng cặp `(source_id, sample_id)`. Đối chiếu độc lập với cả A0 dùng prompt gốc và A0 dùng prompt blind đều khớp đủ 2.940 clip train và 560 clip validation. Tạo lại bản chia từ metadata đã đăng ký cho tệp giống từng byte, với SHA-256 `3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669`. [Manifest official validation](../../artifacts/v36/val/val_manifest.csv) · [Manifest A0 gốc](../../artifacts/v36/val/gt_a0_manifest.csv) · [Manifest A0 blind](../../artifacts/v36/val/blind_a0_manifest.csv)

## C3. Dữ liệu huấn luyện

Đã chuẩn bị đoạn stereo 5 giây ở 44,1 kHz cho đủ 2.940 clip huấn luyện từ 420 nguồn và 560 clip validation từ 80 nguồn theo C2. Mỗi clip ghép đầu vào suy hao với đầu ra SonicMaster A0 dùng prompt gốc của chính clip đó. Mỗi nguồn có một bản thu sạch dùng chung cho cả bảy biến thể. [Danh sách clip, vị trí cắt và SHA-256](../../artifacts/10_extension/v5/clean_retrain/clean_meta.json) · [Manifest A0 dùng prompt gốc](../../artifacts/v36/val/gt_a0_manifest.csv)

Đã đối chiếu SHA-256 của 3.500 đầu vào và 3.500 đầu ra A0 với C1. Trong 500 bản thu sạch, 303 bản lấy từ các lượt Kaggle đã lưu, 74 bản từ bản sao trên Mac có biên nhận và 123 bản đọc từ cột `gt_flac` của bản phát hành SonicMaster đã khóa. Đọc lại từ nhà phát hành một nguồn của mỗi nhóm lưu trữ trước đó cho kết quả trùng cả FLAC và PCM. [Nguồn gốc và mã kiểm tra của 500 bản sạch](../../artifacts/10_extension/v5/clean_retrain/clean_targets.json)

Cách cắt đoạn kế thừa giao thức pilot. Mã căn A0 với đầu vào trên 1.320.960 frame chung, rồi lấy cùng 220.500 frame cho bản sạch, đầu vào và A0. Chạy lại mã pilot gốc trên một nguồn train và một nguồn validation cho 16/16 tệp trùng từng byte. Trong `clean_meta.json`, chọn `train_rows` hoặc `val_rows`, rồi lấy số shard từ `sources[source_id].shard`. Tệp `s{shard}/clips/{sample_id}.npz` chứa `x`, `s` và hai giá trị RMS toàn đoạn. Tệp `s{shard}/clean/{source_id}.npy` chứa bản sạch. Nhánh đối chứng có nhãn có thể ghép nhãn riêng từ manifest C1 theo `source_id` và `sample_id`. [Mã chuẩn bị và kiểm tra dữ liệu](../../scripts/extension/v5_clean_data.py) · [Mã đọc bản sạch chính thức](../../scripts/extension/v5_clean_targets.py)

Đối chiếu độc lập từng mẫu với PCM của các FLAC gốc xác nhận đúng cả 500 đoạn sạch, 3.500 đoạn suy hao và 3.500 đoạn A0 sau căn thời gian. Sai lệch tuyệt đối lớn nhất khi tính lại hai giá trị RMS trên toàn đoạn là 0 ở độ chính xác float32. Cả 500 bản sạch có mã SHA-256 PCM khác nhau. Kiểm tra 4.000 tệp dữ liệu trên Mac ghi nhận 0 tệp thiếu, 0 đoạn im lặng và 0 đoạn chứa giá trị không hữu hạn. [Biên nhận kiểm tra C3](../../artifacts/10_extension/v5/clean_retrain/data_readiness.json)

Dataset riêng tư v1 trên tài khoản Kaggle `maitvng` có 4.000 tệp dữ liệu và một manifest. Job CPU đã đọc lại toàn bộ từ dataset này và cho cùng kết quả với Mac trên cả 7.500 đoạn âm thanh. SHA-256 của manifest là `f8eed7fae9d79554a1b1a8c624749d347b6e33d292d73e399e418db184a1f607`. [Dataset Kaggle v1](https://www.kaggle.com/datasets/maitvng/sc203-v5-c3-clean-5s/versions/1) · [Lượt kiểm tra CPU](https://www.kaggle.com/code/maitvng/sc203-v5-plan-c3-data-check-r1) · [Biên nhận trên nhánh V5](../../artifacts/10_extension/v5/clean_retrain/data_readiness.json)

Bước huấn luyện C3 chờ Thảo Anh chốt giữ γ học được theo từng dải tần của v3 hay cố định `γ = 1.0`. Sau khi chốt, dùng dữ liệu này để huấn luyện Stage1-U, hiệu chỉnh hai ngưỡng p50/p85 trên split sạch, rồi huấn luyện Base-CTF, BlindRoute và đối chứng có nhãn. [Giao thức C3](../methods/v5/PLAN_HYBRID_V5_FINAL.md)

<!-- results-pilot-comparison -->

## Kết quả B3–B5 sau huấn luyện

Đã chấm đủ bốn metric cho 14 cấu hình trên cùng 280 clip Dev từ 40 nguồn, gồm 4 mốc đối chiếu, 6 lượt thay radar trên Stage 2 đóng băng và 4 đối chứng huấn luyện đầy đủ. Bảng dưới đặt 4 đối chứng sau huấn luyện cạnh v3. FAD-CLAP dùng embedding gộp của cả tập. Khi tính lại FAD từ ma trận hiệp phương sai cho 4 đối chứng này, sai lệch tuyệt đối lớn nhất là 1,74×10⁻⁷. Cột PQ reverb dùng 106 clip có nhãn reverb. Mũi tên chỉ hướng tốt hơn.

| Hệ thống | SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | PQ ↑ | PQ reverb ↑ | Guard đạt/đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| V5 v3 · radar local | 0,8089 | 0,9932 | 0,1036 | 7,5737 | 7,4052 | 12/12 |
| B3 · chỉ dùng audio suy giảm | 0,7494 | 5,2645 | 0,2948 | 6,8277 | 6,2056 | 0/12 |
| B4 · hard | 0,8091 | 0,9920 | 0,1032 | 7,5629 | 7,3910 | 11/12 |
| B4 · predictor_teacher | 0,8074 | 0,9801 | 0,1031 | 7,5659 | 7,3916 | 11/12 |
| B5 · global | 0,8161 | 0,9727 | 0,1086 | 7,5517 | 7,3871 | 12/12 |

Radar local của v3 cho PQ cao hơn và FAD-CLAP thấp hơn B5 global trên toàn tập. B5 global cho SSIM cao hơn. Khoảng tin cậy của chênh lệch KL giữa hai hệ thống chứa 0. Cả hai qua 12 guard đủ mẫu. Hai nhánh B4 cùng vượt ngưỡng ở nhãn bright. [Chênh lệch từng metric so với v3, CI và mã SHA](../../artifacts/10_extension/v5/plan_followup/pilot_comparison.json)

Các số trên thuộc Pilot/Dev. B6 là đối chứng P2 nếu nhóm cần tách tác dụng của trọng số loss cục bộ và định tuyến. Trước khi huấn luyện sạch cho Official Test 7.000, Thảo Anh chốt cấu hình và γ. [Kế hoạch của nhóm](../methods/v5/PLAN_HYBRID_V5_FINAL.md)

<!-- /results-pilot-comparison -->

## W2 · Khoảng tin cậy của FAD-CLAP

Tập Confirm gồm 280 nguồn, mỗi nguồn bảy clip. Phép so đã đăng ký là FAD của v3 trừ FAD của A0, cùng tham chiếu clean. Kết quả gốc có Δ = −0,03525194 và khoảng percentile 95% [−0,04759916, −0,03616179]. Kết quả này được lưu riêng để đối chiếu khi chấm lại. [Kết quả gốc](../../artifacts/10_extension/v5/confirm_1960/bootstrap_ci.json) · [SHA-256 của ba ma trận](../../artifacts/10_extension/v5/confirm_1960/fad_bootstrap_cache.json)

Scorer lấy lại mẫu ghép theo nguồn 2.000 lần với seed 20261119. Mỗi lần tính hai FAD trên các embedding gộp. Khoảng BCa hiệu chỉnh độ chệch và dùng jackknife bỏ từng nguồn để tính gia tốc. Quy tắc dự phòng đã chốt trước khi xem kết quả mới. Khi mẫu bootstrap thiếu phần đuôi để ước lượng điểm cuối BCa, scorer báo rõ chẩn đoán và dùng jackknife chia 20 nhóm cân bằng, mỗi nhóm gồm 14 nguồn. Bảng kết quả phân biệt Δ trên toàn tập với tâm ước lượng jackknife. Phép thử hồi quy đối chiếu với SciPy dùng dữ liệu mô phỏng và kiểm tra rằng cache percentile cũ không bị dùng lại. [Scorer](../../scripts/extension/v5_confirm_score.py) · [Phép thử](../../scripts/extension/test_v5_confirm_fad.py)

**W2 hoàn tất bằng cách trích lại CLAP từ audio lưu trên Kaggle.** Ba ma trận có cùng thứ tự 1.960 ID và dùng đúng SHA-256 của scorer. FAD tính lại là 0,08546542 cho A0 và 0,05021490 cho v3. Sai lệch lớn nhất khi đối chiếu hai FAD, Δ và hai mút percentile cũ là 0,00000308, trong dung sai đăng ký 0,00001. Các ma trận tái trích có SHA khác bộ ma trận lịch sử. [Phiếu đối chiếu](../../artifacts/10_extension/v5/plan_followup/w2_confirm_replay.json) · [Nguồn audio Confirm](https://www.kaggle.com/datasets/tietietie/sonicmaster-v5-confirm-1960-inputs)

| Phép tính | Ước lượng Δ FAD (v3 − A0) | CI 95% | Diễn giải |
|---|---:|---:|---|
| Percentile lịch sử | −0,035252 | [−0,047599, −0,036162] | Giá trị đã công bố |
| Percentile tái lập, 2.000 lượt | −0,035251 | [−0,047597, −0,036160] | Đối chiếu cùng giao thức |
| Jackknife hiệu chỉnh độ chệch, 20 nhóm | **−0,026369** | **[−0,031160, −0,021579]** | Kết quả W2, mỗi lần bỏ 14 nguồn |

Có 1.973/2.000 lượt bootstrap cho Δ thấp hơn giá trị toàn tập. CI BCa có mút trên sát cực đại quan sát nên áp dụng quy tắc jackknife đã đăng ký. Khoảng cuối là khoảng cho ước lượng jackknife đã hiệu chỉnh. Một phép tính độc lập dùng SVD trên các tích chéo từ mẫu tái lập cả điểm và hai mút với sai lệch tuyệt đối tối đa 0,000000069. [Kiểm tra số học](../../artifacts/10_extension/v5/plan_followup/w2_numeric_check.json)

Lệnh tái lập từ audio và các phiếu trích xuất là `python -m scripts.extension.v5_confirm_score w2 --replay-dir /path/to/replay`. Nếu có tệp embedding lịch sử, dùng `--clap-cache /path/to/clap_embeddings.npz` để đối chiếu tới SHA của từng ma trận. [Mã trích CLAP](../../scripts/extension/v5_confirm_clap_replay.py)

## W1 · Âm lượng Base-CTF

Trên Dev, 280 audio input, 280 A0 và 40 clean có sẵn theo manifest của V36. Bản render Base-CTF Dev được dựng lại từ checkpoint đóng băng. Phép đối chứng lấy PCM16 trước, nhân với tỉ số RMS của A0 đã căn thời gian và Base-CTF, rồi lượng tử hóa như khi xuất WAV. Guard volume dùng RMS của tín hiệu mono so với clean trên các clip có nhãn volume. Trung bình input, A0 và Base-CTF trước xử lý phải tái lập số đã công bố. [Mã W1](../../scripts/extension/v5_w1_rms.py)

**Dev hoàn tất.** Cả 280 clip từ 40 nguồn đã qua phép cân RMS. Trên 22 clip mang nhãn volume, chênh lệch chuẩn hóa so với A0 giảm từ +0,154414 xuống +0,004153. Base-CTF chuyển sang đạt ngưỡng +0,05. Sai khác lớn nhất so với ba trung bình gốc trước cân là 6,91×10⁻⁹. Kết luận này chỉ áp dụng cho guard volume. [Số liệu Dev](../../artifacts/10_extension/v5/plan_followup/w1_dev.json) · [Hệ số RMS của từng clip](../../artifacts/10_extension/v5/plan_followup/w1_dev.csv)

**Confirm hoàn tất trên 1.960 bản render Base-CTF lưu từ lần chạy khóa.** Có 117 clip mang nhãn volume. Sai số trung bình giảm từ 0,067143 xuống 0,053107 sau cân RMS, so với A0 là 0,053317. Chênh lệch chuẩn hóa giảm từ +0,074252 xuống −0,001130 và đạt ngưỡng +0,05. Ba trung bình gốc trước xử lý khớp với bảng Confirm. [Số liệu Confirm](../../artifacts/10_extension/v5/plan_followup/w1_confirm.json) · [Hệ số RMS theo clip](../../artifacts/10_extension/v5/plan_followup/w1_confirm.csv)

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

## Giao thức pilot B3–B5

B3 huấn luyện predictor chỉ nhận audio suy giảm. Mô hình có 1.936.192 tham số, so với 1.953.094 tham số trainable của v3. Encoder, residual, hệ số chuẩn hóa và đường suy luận đều dùng x. Pilot Train gồm 400 nguồn, Pilot Val gồm 80 nguồn. Lượt train dùng 20 epoch, batch 12, crop 4 giây và seed 20261201. B3 và v3 đều chọn checkpoint trên Pilot Val từ epoch 6. Bảng Dev dùng cùng 280 clip, bốn metric và 15 guard cho đối chứng.

**Đính chính về cách chọn epoch.** Mã B3 đã gửi dùng điểm `STFT + 0,5 KL + 0,5 Mod + 0,25 EQ + 0,25 MS`. Trong v3, hai hệ số cuối là 0,40 và 0,75. Công thức v3 tái lập điểm từng epoch trong lịch sử gốc với sai số tối đa 2,3×10⁻¹⁶. Cả hai công thức chọn epoch 20 trên lịch sử v3 và epoch 19 trên lịch sử B3. Khi huấn luyện, hệ số EQ cũng khác nhau (B3 0,25 và v3 0,40). So sánh trên Dev vì vậy đo chênh lệch giữa hai hệ thống cụ thể. [Mã B3 tại thời điểm gửi](../../scripts/extension/v5_b3_predictive.py) · [Lịch sử v3](../../artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/history.json) · [Đối chiếu trên lịch sử B3](../../artifacts/10_extension/v5/plan_followup/b3/training.json)

B4 giữ 28 đặc trưng radar, cặp (x, S) và trọng số từng ô cố định để so hard winner, sigmoid của chênh lệch modulation chưa chuẩn hóa (nhiệt độ 0,08) và relative utility theo log-magnitude. So riêng tác động của cặp tạo target bằng modulation trên (x, S), (P, S) và (keepP, routeS). Mỗi radar học trong 40 epoch và chọn epoch có weighted BCE thấp nhất trên Pilot Val. B5 dùng target modulation gốc, cùng 92.473 tham số. Đầu global gộp đặc trưng trên toàn clip trước lớp dự đoán. Một logit duy nhất được dùng ở mọi cửa sổ khi suy luận bài dài.

Quy tắc chọn trước khi xem kết quả mới. Mỗi radar được gắn vào Stage 2 v3 đóng băng để đo trên Dev. Trong ba target thay thế và trong hai cặp tín hiệu thay thế, mỗi nhóm chọn một radar theo Spearman với lợi ích log-magnitude của hành động trên reverb ở Pilot Val. Nếu bằng nhau, dùng Spearman modulation rồi thứ tự tên. Hai radar đã chọn cùng radar global B5 được huấn luyện lại Stage 2 với lịch v3. Bảng kết quả ghi rõ lượt sàng lọc trên Stage 2 đóng băng và lượt huấn luyện đầy đủ. Thảo Anh chốt cấu hình và γ trước khi train sạch và chấm Official Test 7.000.

### Đối chiếu cửa sổ Pilot Val của B1

Bản B1 gốc đo đoạn 5–10 giây khi clip đủ dài. Lần đối chiếu đã dựng lại đúng cửa sổ và thứ tự của 560 clip từ 80 nguồn. Chênh lệch log-magnitude giữa hai cách render khớp trên cả 560 clip, sai lệch tuyệt đối lớn nhất 0,00000208 so với dung sai 0,0001. Điểm radar của `1150733_deg2`, `1150733_deg4` và chênh lệch modulation của `1698784_deg6` vượt dung sai, cao nhất 0,000120.

Khi đánh giá các radar mới, mục tiêu theo clip lấy nguyên từ bảng B1 đã lưu. Các giá trị modulation theo ô thời gian–tần số được tính lại từ audio. Phép kiểm tra độ nhạy B4 chọn lại radar sau khi bỏ ba clip nói trên. Nhóm reverb còn 213 clip và cho cùng hai lựa chọn. [Phiếu đối chiếu từng sai lệch](../../artifacts/10_extension/v5/plan_followup/b1_replay.json) · [Mã đánh giá](../../scripts/extension/v5_b1_radar_audit.py)

## B3 · Lượt huấn luyện

Kaggle đã nhận lượt B3 đầu tiên trên worker riêng của dự án. Gói train đọc x và RMS của x từ bộ pilot. Kiểm thử đã chạy được cả forward, backward và suy luận khi tệp mẫu chỉ chứa x và RMS của nó. [Lượt Kaggle](https://www.kaggle.com/code/maitvng/sc203-v5-plan-b3-r1) · [Đăng ký đầu vào và mã SHA](../../artifacts/10_extension/v5/plan_followup/b3/run.json) · [Mã huấn luyện](../../scripts/extension/v5_b3_predictive.py)

<!-- results-b3-dev -->

### Kết quả B3 trên Dev

B3 hoàn tất 20 epoch trên Tesla T4. Tiêu chí đã gửi chọn epoch 19. Trọng số chọn epoch của v3 áp lại trên cùng lịch sử B3 chọn epoch 19. Huấn luyện và validation mất 0,91 giờ. Chi phí suy luận A0 đo riêng ở mục W3/W4. [Phiếu kiểm tra checkpoint và dữ liệu](../../artifacts/10_extension/v5/plan_followup/b3/training.json) · [Lịch sử 20 epoch](../../artifacts/10_extension/v5/plan_followup/b3/history.json)

| Hệ thống | SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | PQ ↑ | PQ reverb ↑ | Guard đạt/đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| Input | 0,7852 | 5,1335 | 0,2043 | 7,0311 | 6,3466 | 0/12 |
| A0 | 0,6064 | 1,1064 | 0,1674 | 7,6452 | 7,5946 | 12/12 |
| Base-CTF | 0,8304 | 1,0802 | 0,1502 | 7,2657 | 6,7586 | 9/12 |
| V5 v3 | 0,8089 | 0,9932 | 0,1036 | 7,5737 | 7,4052 | 12/12 |
| B3 · chỉ nhận x | 0,7494 | 5,2645 | 0,2948 | 6,8277 | 6,2056 | 0/12 |

Guard dùng ngưỡng sai lệch chuẩn hóa +0,05 so với A0 và yêu cầu ít nhất 10 clip. Các nhãn chưa đủ mẫu gồm airy, clarity, warm. [Điểm theo nhóm, 15 guard và CI theo nguồn](../../artifacts/10_extension/v5/plan_followup/b3/dev/summary.json) · [Điểm từng clip](../../artifacts/10_extension/v5/plan_followup/b3/dev/per_clip.csv) · [Chênh lệch từng nguồn](../../artifacts/10_extension/v5/plan_followup/b3/dev/source_deltas.csv)

| B3 trừ v3 | Chênh lệch trên toàn tập | Tâm ước lượng của CI | CI 95% |
|---|---:|---:|---|
| SSIM | -0,05949 | -0,05949 | [-0,07506, -0,04714] |
| KL×1000 | 4,27131 | 4,27131 | [3,66096, 5,02596] |
| FAD-CLAP | 0,19122 | 0,15019 | [0,12082, 0,17956] |
| PQ | -0,74602 | -0,74602 | [-0,87593, -0,64188] |

Guard vượt ngưỡng của B3 gồm boom, bright, clip, comp, dark, mic, mud, punch, stereo, vocal, volume, xband.

Khoảng FAD dùng jackknife chia nhóm và thuộc về tâm đã hiệu chỉnh trong cột thứ ba.

Ở cả bốn metric toàn tập, B3 đạt kết quả kém hơn cả input suy giảm. PQ thấp hơn v3 0,7460 điểm, với khoảng tin cậy cho chênh lệch từ −0,8759 đến −0,6419. Trong hệ thống B3, RMS của x quyết định hệ số chuẩn hóa và khôi phục thang biên độ đầu ra. Kết quả ủng hộ việc giữ teacher cho cấu hình pilot đang dùng.

Bốn mốc đối chiếu cùng dùng CPU cho SSIM, KL, CLAP và GPU của Mac qua MPS cho AudioBox PQ. Sai lệch lớn nhất trong 16 số đo so với các bảng lịch sử là 0,00004677, ở FAD của v3 render lại. Các chênh lệch giữa biến thể trong báo cáo dùng điểm trên cùng lượt tái chấm. [Đối chiếu từng metric và mã SHA](../../artifacts/10_extension/v5/plan_followup/dev_reference_replay.json)

<!-- /results-b3-dev -->

<!-- results-b4-screen -->

## B4 · Radar và Stage 2 đóng băng

Mỗi radar mới học trên 400 nguồn và chọn epoch trên 80 nguồn Pilot Val. Bảng ghi sai số so với target modulation gốc và tương quan với lợi ích sau render trên 214 clip reverb của B1.

| Radar | Tham số | BCE có trọng số | MAE có trọng số | ρ log-magnitude | ρ modulation |
|---|---:|---:|---:|---:|---:|
| local | 92.473 | 0,4261 | 0,1732 | 0,4041 | 0,5687 |
| hard | 92.473 | 0,4392 | 0,1675 | 0,4169 | 0,5656 |
| raw_soft | 92.473 | 0,4329 | 0,1826 | 0,4103 | 0,5635 |
| spectral_relative | 92.473 | 0,8434 | 0,3185 | 0,3582 | 0,3764 |
| predictor_teacher | 92.473 | 0,4510 | 0,1836 | 0,4141 | 0,5661 |
| action_pair | 92.473 | 0,4436 | 0,1840 | 0,4006 | 0,5501 |

[Sai số theo từng target](../../artifacts/10_extension/v5/plan_followup/b4/radar.json) · [CI theo nguồn và tương quan B1](../../artifacts/10_extension/v5/plan_followup/b4/b1_action_audit.json) · [Điểm theo clip Pilot Val](../../artifacts/10_extension/v5/plan_followup/b4/pilot_val.csv)

Trên Dev, mỗi hàng dưới đây chỉ thay radar của Stage 2 v3 đã đóng băng.

| Hệ thống | SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | PQ ↑ | PQ reverb ↑ | Guard đạt/đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| V5 v3 | 0,8089 | 0,9932 | 0,1036 | 7,5737 | 7,4052 | 12/12 |
| hard | 0,8093 | 1,0033 | 0,1027 | 7,5652 | 7,3949 | 12/12 |
| raw_soft | 0,8080 | 0,9952 | 0,1043 | 7,5668 | 7,3967 | 12/12 |
| spectral_relative | 0,7836 | 1,0122 | 0,1205 | 7,5344 | 7,3145 | 11/12 |
| predictor_teacher | 0,8104 | 0,9952 | 0,1029 | 7,5685 | 7,3956 | 12/12 |
| action_pair | 0,8153 | 0,9947 | 0,1030 | 7,5673 | 7,3954 | 12/12 |

Guard dùng ngưỡng sai lệch chuẩn hóa +0,05 so với A0 và yêu cầu ít nhất 10 clip. Các nhãn chưa đủ mẫu gồm airy, clarity, warm. [Điểm theo nhóm, 15 guard và CI theo nguồn](../../artifacts/10_extension/v5/plan_followup/b4/screen/summary.json) · [Điểm từng clip](../../artifacts/10_extension/v5/plan_followup/b4/screen/per_clip.csv) · [Chênh lệch từng nguồn](../../artifacts/10_extension/v5/plan_followup/b4/screen/source_deltas.csv)

Pilot Val chọn **hard** cho định nghĩa target và **predictor_teacher** cho cặp tín hiệu. Khi loại các clip vượt dung sai tái lập B1, hai lựa chọn là **hard**, **predictor_teacher**.

Trên nhóm reverb của Pilot Val, ρ log-magnitude của hard cao hơn local 0,0128 và của predictor_teacher cao hơn 0,0100. Khoảng tin cậy ghép theo nguồn cho hai chênh lệch đều chứa 0. Khi giữ nguyên Stage 2 và chỉ thay radar trên Dev, PQ của hard giảm 0,0085 so với v3 (CI 95% từ −0,0148 đến −0,0038). Với predictor_teacher, chênh lệch là −0,0052 (từ −0,0183 đến +0,0051). Cả hai đạt 12/12 guard đủ mẫu.

Sau bước chuẩn bị đặc trưng dùng chung, thời gian từ kết quả của radar trước đến kết quả của radar tiếp theo là 7,77–13,15 giây, gồm fit 40 epoch, validation và ghi checkpoint. Từng lượt render 280 clip qua cả hệ thống 2.045.567 tham số mất 594–622 giây, gồm cả đọc và ghi audio. [Thời gian theo radar và bản render](../../artifacts/10_extension/v5/plan_followup/b4/screen_cost.json)

<!-- /results-b4-screen -->

### B4 hard sau khi huấn luyện lại

Nhóm chấm riêng 280 clip của hard trước khi nhận kết quả của predictor_teacher. Khi gộp hai nhánh B4, điểm từng nhóm và CI so với v3 của hard khớp với lần chấm riêng trên cả sáu nhóm Dev. Trên 106 clip reverb, PQ của hard giảm 0,01417 so với v3 (CI 95% từ −0,02919 đến −0,00321). [Điểm và CI của lượt chấm riêng](../../artifacts/10_extension/v5/plan_followup/b4/fit/hard/dev_check.json)

<!-- results-b4-fit -->

### B4 sau khi huấn luyện lại Stage 2

Mỗi dòng dùng radar đã chọn trên Pilot Val và Stage 2 huấn luyện đủ 20 epoch theo lịch v3.

| Hệ thống | SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | PQ ↑ | PQ reverb ↑ | Guard đạt/đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| A0 | 0,6064 | 1,1064 | 0,1674 | 7,6452 | 7,5946 | 12/12 |
| Base-CTF | 0,8304 | 1,0802 | 0,1502 | 7,2657 | 6,7586 | 9/12 |
| V5 v3 | 0,8089 | 0,9932 | 0,1036 | 7,5737 | 7,4052 | 12/12 |
| hard | 0,8091 | 0,9920 | 0,1032 | 7,5629 | 7,3910 | 11/12 |
| predictor_teacher | 0,8074 | 0,9801 | 0,1031 | 7,5659 | 7,3916 | 11/12 |

Guard dùng ngưỡng sai lệch chuẩn hóa +0,05 so với A0 và yêu cầu ít nhất 10 clip. Các nhãn chưa đủ mẫu gồm airy, clarity, warm. [Điểm theo nhóm, 15 guard và CI theo nguồn](../../artifacts/10_extension/v5/plan_followup/b4/retrained/summary.json) · [Điểm từng clip](../../artifacts/10_extension/v5/plan_followup/b4/retrained/per_clip.csv) · [Chênh lệch từng nguồn](../../artifacts/10_extension/v5/plan_followup/b4/retrained/source_deltas.csv)

- **hard** chọn epoch 20, train và validation mất 1,76 giờ. ΔPQ so với v3 là -0,0107, CI 95% [-0,0186, -0,0045]. [Phiếu xác minh Stage 2](../../artifacts/10_extension/v5/plan_followup/b4/fit/hard/run.json)
- **predictor_teacher** chọn epoch 20, train và validation mất 1,78 giờ. ΔPQ so với v3 là -0,0078, CI 95% [-0,0222, 0,0047]. [Phiếu xác minh Stage 2](../../artifacts/10_extension/v5/plan_followup/b4/fit/predictor_teacher/run.json)

<!-- /results-b4-fit -->

Cả hai nhánh B4 sau khi train lại đều vượt ngưỡng **bright** trên 19 clip. Chênh lệch chuẩn hóa của hard là +0,06250 và của predictor_teacher là +0,07467, so với ngưỡng +0,05. Khoảng tin cậy ghép theo nguồn của ΔSSIM, ΔKL và ΔFAD so với v3 đều chứa 0 ở cả hai nhánh. Bảng Dev cho thấy v3 duy trì đủ 12 guard trong phép so này. [Số đo và khoảng tin cậy B4](../../artifacts/10_extension/v5/plan_followup/b4/retrained/summary.json)

<!-- results-b5-screen -->

## B5 · Radar và Stage 2 đóng băng

Mỗi radar mới học trên 400 nguồn và chọn epoch trên 80 nguồn Pilot Val. Bảng ghi sai số so với target modulation gốc và tương quan với lợi ích sau render trên 214 clip reverb của B1.

| Radar | Tham số | BCE có trọng số | MAE có trọng số | ρ log-magnitude | ρ modulation |
|---|---:|---:|---:|---:|---:|
| local | 92.473 | 0,4261 | 0,1732 | 0,4041 | 0,5687 |
| global | 92.473 | 0,4693 | 0,2019 | 0,3920 | 0,5854 |

[Sai số theo từng target](../../artifacts/10_extension/v5/plan_followup/b5/radar.json) · [CI theo nguồn và tương quan B1](../../artifacts/10_extension/v5/plan_followup/b5/b1_action_audit.json) · [Điểm theo clip Pilot Val](../../artifacts/10_extension/v5/plan_followup/b5/pilot_val.csv)

Trên Dev, mỗi hàng dưới đây chỉ thay radar của Stage 2 v3 đã đóng băng.

| Hệ thống | SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | PQ ↑ | PQ reverb ↑ | Guard đạt/đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| V5 v3 | 0,8089 | 0,9932 | 0,1036 | 7,5737 | 7,4052 | 12/12 |
| global | 0,8132 | 1,0278 | 0,1076 | 7,5552 | 7,4092 | 12/12 |

Guard dùng ngưỡng sai lệch chuẩn hóa +0,05 so với A0 và yêu cầu ít nhất 10 clip. Các nhãn chưa đủ mẫu gồm airy, clarity, warm. [Điểm theo nhóm, 15 guard và CI theo nguồn](../../artifacts/10_extension/v5/plan_followup/b5/screen/summary.json) · [Điểm từng clip](../../artifacts/10_extension/v5/plan_followup/b5/screen/per_clip.csv) · [Chênh lệch từng nguồn](../../artifacts/10_extension/v5/plan_followup/b5/screen/source_deltas.csv)

Mốc global lịch sử có 3.825 tham số, BCE 0,4964 và MAE 0,2251 trên Pilot Val. Mốc local lịch sử có 92.473 tham số, BCE 0,4261 và MAE 0,1732. [Kết quả Stage 1 gốc](../../artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/summary.json)

<!-- /results-b5-screen -->

Trên 8.560 ô thời gian–tần số tái dựng của 214 clip reverb Pilot Val, tương quan Spearman với lợi ích modulation sau render là 0,2842 cho local và 0,2247 cho global. Chênh lệch global trừ local là −0,0595, CI 95% từ −0,0893 đến −0,0323. Khi gộp lên cấp clip và xét lợi ích log-magnitude, chênh lệch là −0,0121, CI 95% từ −0,0448 đến +0,0164. [Kết quả B1 theo ô và theo clip](../../artifacts/10_extension/v5/plan_followup/b5/b1_action_audit.json)

Kiểm tra trực tiếp radar global đã chọn ở epoch 35 cho cùng một xác suất trên cả 10 cửa sổ và 4 dải tần trong từng crop B1. Giữa 560 crop, xác suất thay đổi từ 0,00551 đến 0,90766. Trên hai clip Dev dài 29,95 giây, mỗi clip dùng lại đúng một điểm cho cả chín đoạn render chồng lấn. Lượt huấn luyện lại Stage 2 nạp đúng radar này, xác minh bằng SHA-256 của trọng số nhúng trong mã Kaggle. [Kiểm tra theo clip](../../artifacts/10_extension/v5/plan_followup/b5/global_scope.json) · [Phiếu gửi Stage 2](../../artifacts/10_extension/v5/plan_followup/b5/fit/global/submission.json)

<!-- results-b5-fit -->

### B5 sau khi huấn luyện lại Stage 2

Radar global có 92.473 tham số, bằng radar local của v3. Stage 1 chọn radar ở epoch 35. Stage 2 chạy đủ 20 epoch và chọn epoch 19 trên Pilot Val. Trọng số radar trong checkpoint xuất audio khớp với radar đã đăng ký. [Phiếu xác minh checkpoint](../../artifacts/10_extension/v5/plan_followup/b5/fit/global/run.json) · [Lịch sử 20 epoch](../../artifacts/10_extension/v5/plan_followup/b5/fit/global/history.json) · [Lượt Kaggle](https://www.kaggle.com/code/maitvng/sc203-v5-plan-b5-fit-global-r1)

| Phép đo | B5 global trừ v3 local | CI 95% ghép theo nguồn |
|---|---:|---|
| SSIM | +0,00729 | +0,00508 đến +0,00954 |
| KL×1000 | −0,02044 | −0,06947 đến +0,01100 |
| FAD-CLAP | +0,00496 | +0,00115 đến +0,00816 |
| PQ | −0,02202 | −0,03952 đến −0,00576 |
| PQ trên reverb | −0,01801 | −0,04446 đến +0,01354 |

Các khoảng BCa dùng 2.000 lượt lấy mẫu ghép theo nguồn. Trên toàn tập, khoảng của ΔPQ nằm hoàn toàn dưới 0. Trên riêng nhóm reverb, khoảng này đi qua 0. Cả hai mô hình đạt ngưỡng trên 12 thuộc tính đủ mẫu. Ba nhãn airy, clarity và warm có lần lượt 6, 8 và 9 clip, dưới ngưỡng 10 clip để xét guard. [Số đo của sáu nhóm Dev](../../artifacts/10_extension/v5/plan_followup/b5/retrained/summary.json) · [Điểm từng clip](../../artifacts/10_extension/v5/plan_followup/b5/retrained/per_clip.csv) · [Chênh lệch từng nguồn](../../artifacts/10_extension/v5/plan_followup/b5/retrained/source_deltas.csv)

Trên Tesla T4, chuẩn bị đặc trưng Stage 1 dùng chung mất 370,9 giây. Fit và validation radar global trong 40 epoch mất 15,5 giây. Huấn luyện và validation Stage 2 mất 1,75 giờ. Vòng render 280 clip, gồm cả đọc và ghi audio, mất 12,34 phút. Chi phí suy luận của teacher A0 được đo riêng ở mục W3/W4.

<!-- /results-b5-fit -->

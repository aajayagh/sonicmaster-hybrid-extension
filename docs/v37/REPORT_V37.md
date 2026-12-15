# Hybrid-V5 sau C3b · V37

**[M0-PCM24](CONFIG_CANDIDATE.md) trượt cả hai điều kiện đầu để mở C4.** Val trượt clip và bright. [MAESTRO](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) trượt PQ và punch. [Không chạy C4](NO_C4_REPORT.md). Val là tập phát triển. Điểm PCM16 lấy nguyên từ C3b. CI mới chạy bằng Kaggle trên các file đã chấm, ghép theo nguồn, 10.000 lượt, seed 42. FAD tính trên embedding gộp rồi lấy hiệu từng lượt.

## T0 · Val 80 nguồn, 560 clip

M0 đạt biên PQ theo ước lượng điểm nhưng trượt hai guard. Khoảng tin cậy ΔPQ còn chứa mức giảm vượt 0,05.

| Hệ | PQ | SSIM | KL×1000 | FAD | Biên PQ −0,05 | Hard gate |
|---|---:|---:|---:|---:|---|---|
| A0 | 7,64685 | 0,59811 | 0,84368 | 0,13276 | Mốc | Mốc |
| Base-CTF | 7,19768 | 0,81972 | 0,88567 | 0,13213 | Trượt | Mốc |
| Fixed | 7,59148 | 0,78875 | 0,76853 | 0,07950 | Trượt | Trượt clip |
| Learned | 7,55945 | 0,80700 | 0,76759 | 0,09392 | Trượt | Trượt clip, bright |
| M0 | 7,60109 | 0,78908 | 0,75480 | 0,07913 | Đạt | Trượt clip, bright |
| M0 − A0 | −0,04576 | +0,19096 | −0,08888 | −0,05362 | Đạt theo điểm | Trượt |
| CI95 | [−0,08143, −0,01633] | [0,17747, 0,20437] | [−0,11584, −0,06217] | [−0,05043, −0,02775] | Chưa chắc theo CI | — |

[C3b gốc](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json) · [Tính lại trên Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/baseline.json). CI FAD của W2 dùng jackknife 20 nhóm khi BCa ở đuôi, tâm hiệu chỉnh −0,03909 khác hiệu điểm gộp. BCa của hiệu FAD là [−0,05495, −0,04404]. Không diễn giải CI jackknife như khoảng đối xứng quanh điểm gộp.

Đã tái lập đủ [45 guard](../../artifacts/10_extension/v5/post_c3b/r05/r01_replay/harm_by_tag.csv). Clip có 63 nguồn/96 clip, +0,33071 [−0,07509, 0,37109]. Bright có 28 nguồn/30 clip, +0,06282 [−0,02916, 0,16435]. Khi [bỏ từng nguồn](../../artifacts/10_extension/v5/post_c3b/r05/r01_replay/leave_source_out.csv), bỏ 1458848 đưa clip về −0,03186, bỏ 1466090 đưa bright về +0,02410. Giữ cả hai ở điểm chính.

## T1 · C3d.4

Dịch thời gian làm giảm PQ nhẹ và tăng MR-STFT ở cả ba seed. Thay cue từ A0 làm giảm chất lượng nhiều hơn. Lấy trung bình bản đồ giảm MR-STFT nhưng cũng giảm PQ. Có tín hiệu về vị trí và thông tin ở gate này, chưa thể suy ra vai trò toàn Transformer hoặc coi cue bị thay là cùng phân bố.

| Thay đổi so F111 | ΔMR-STFT [CI95] | ΔPQ [CI95] | Guard trượt | Biên PQ so A0 / gate |
|---|---|---|---|---|
| Trung bình | −0,00286 [−0,00424, −0,00150] | −0,00915 [−0,01545, −0,00299] | clip, bright | Không chọn / trượt |
| Dịch 42 | +0,00425 [0,00233, 0,00736] | −0,01300 [−0,02022, −0,00602] | clip, bright | Không chọn / trượt |
| Dịch 43 | +0,00450 [0,00237, 0,00799] | −0,01043 [−0,01700, −0,00432] | clip, bright | Không chọn / trượt |
| Dịch 44 | +0,00429 [0,00223, 0,00757] | −0,01321 [−0,02061, −0,00595] | clip, bright | Không chọn / trượt |
| Cue bằng 0 | +0,16247 [0,13996, 0,18552] | −0,28195 [−0,33414, −0,23037] | clip, mud, boom, airy | Không chọn / trượt |
| Hoán vị 42 | +0,10404 [0,08505, 0,12432] | −0,23455 [−0,28145, −0,18862] | clip | Không chọn / trượt |
| Hoán vị 43 | +0,09893 [0,07906, 0,12012] | −0,26476 [−0,31282, −0,21890] | clip, bright | Không chọn / trượt |
| Hoán vị 44 | +0,10622 [0,08787, 0,12583] | −0,23725 [−0,28601, −0,19031] | clip, bright | Không chọn / trượt |

Mỗi hàng có 80 nguồn/560 clip, hiệu so F111. Hai shard v2 đã chạy trước, tổng hợp mới bằng hàm aggregate gốc. [Kiểm tra](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/validation.json) hữu hạn, max sai lệch identity và overlap-add 4,77×10⁻⁷, ΔSSIM mốc 0. [Đủ bảng và CI](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json).

## T7 · B6

Ưu thế PQ của vị trí trọng số cục bộ so Uniform chưa rõ. So với CTF cùng loss, cơ chế ghép v3 tăng PQ nhưng giảm SSIM. Không tách riêng tác động pha.

| So sánh | N nguồn/clip | ΔPQ [CI95] | ΔSSIM [CI95] | ΔFAD [CI95] | Biên −0,05 và gate Val |
|---|---|---|---|---|---|
| v3 − Uniform | 40/280 | +0,00393 [−0,00029, 0,00933] | −0,00098 [−0,00169, −0,00038] | −0,00085 [−0,00273, 0,00014] | Không áp dụng Dev |
| v3 − CTF Local | 40/280 | +0,35285 [0,29131, 0,43957] | −0,01316 [−0,01996, −0,00546] | −0,05286 [−0,06571, −0,03083] | Không áp dụng Dev |
| Reverb v3 − Uniform | 38/106 | +0,00640 [−0,00201, 0,01830] | −0,00019 [−0,00082, 0,00052] | −0,00289 [−0,00547, −0,00111] | Không áp dụng Dev |
| Reverb v3 − CTF Local | 38/106 | +0,70896 [0,57235, 0,88905] | −0,02521 [−0,03405, −0,01210] | −0,12007 [−0,15747, −0,07001] | Không áp dụng Dev |

[Điểm score-r2](../../artifacts/10_extension/v5/post_c3b/r05/b6/summary.json), [CI tính lại, KL và guard](../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json). Uniform trượt boom, bright, stereo. CTF Local trượt bright, stereo, vocal. v3 không trượt guard đủ mẫu. [Mã loss](../../scripts/extension/v5_core.py#L108) lấy đúng trung bình từng clip sau khi kẹp. Không có log từng trọng số khi train để đo sai số số học từng batch. Hai Stage 2 đều đã COMPLETE ngày 11/12, không train lại.

## T8 · Cơ sở chọn phép thử

Đã đọc và ghi sáu mục trong learn/v37_01…06. Mã sinh suy hao có công khai, vẫn cần đủ thư viện IR và kiểm độ độc lập. Phần chấm nghe chưa có người tham gia. Không có kết quả chính thức mới.

## T2 · Kiểm tra trước khi render

[Worker CPU](../../artifacts/10_extension/v5/post_c3b/r05/selfcheck.json) khớp cả 60 guard gốc gồm Base-CTF và ba cấu hình C3b. Quy tắc chọn vẫn trả null. Tín hiệu tổng hợp cho sai số đồng nhất EnvA0 5,96×10⁻⁸ và sai số trung bình trọng số Uniform 1,79×10⁻⁷. Đây là kiểm tra mã. Parity của waveform thực và PQ mới vẫn phải chạy riêng. [Biên nhận đóng gói](../../artifacts/10_extension/v5/post_c3b/r05/build_audit_0907.json).

## T5 · Sàng lọc theo plan

[Quyết định đang cập nhật](../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json). O1 giảm 0,697% [0,227%, 1,442%], O2 giảm thêm 0,475% [0,295%, 0,707%] trên 80 nguồn/560 clip. Đây là số r04 cũ. Chưa đạt 5%. Đã gửi năm fold chẩn đoán C3e. Không dùng kết quả chưa tổng hợp để chọn ứng viên.

## T6.2 và T10 · Nguồn ngoài

Đã chuẩn bị [110 bản MAESTRO khác nhau](../../artifacts/10_extension/v5/post_c3b/r05/external/maestro_manifest.json) gồm 60 nguồn xác nhận, 10 bản dài trong đó và 50 nguồn dành riêng cho C5. Đây là piano độc tấu. Không ngoại suy ra toàn bộ nhạc có giọng hát. [Biên nhận IR](../../artifacts/10_extension/v5/post_c3b/r05/external/ir_receipt.json) gồm 20 POLIPHONE, 12 phản hồi phòng Detmold dùng cho xác nhận và 17 phản hồi khác cho C5. Không phục hồi được danh sách OpenAIR gốc. Chưa chấm ứng viên. Không có kết quả người nghe. [Hướng dẫn nghe](LISTENING_PACK.md) và hai bản sao tại drafts.

### T6.2 · Đối soát sau sinh dữ liệu

Đã sinh đủ 420 clip trên 60 bản độc lập và 50 trường hợp C5 riêng. Không trùng ID nguồn. Chuỗi suy hao gồm 240 Single, 120 Double và 60 Triple. Dữ liệu là piano, do đó không có nhãn vocal trong khi Val có 39. Có 30 trường hợp stereo trên 420 clip, Val có 81 trên 560. Có 22 clip bị clipping ẩn trong tập độc lập. [Phân bố](../../artifacts/10_extension/v5/post_c3b/r05/external/audit.json) · [Tham số từng clip](../../artifacts/10_extension/v5/post_c3b/r05/external/corruptions.json) · [C5](../../artifacts/10_extension/v5/post_c3b/r05/external/c5.json). Nhóm chưa chấm ứng viên. Các chỉ số chất lượng và hard gate chưa có kết luận.

Ở bước tạo dữ liệu, Kaggle dừng phiên đầu do thay đổi API mô phỏng phòng. Phiên thứ hai dùng phép chuyển đổi của mã pyroomacoustics cũ, giữ nguyên seed và roster. Không có lần đánh giá xác nhận nào trước hoặc trong hai bước này.

### T6.2 · Chênh lệch với Val

Không trùng PCM chính xác giữa 60 đoạn độc lập và 80 đoạn Val. Tương quan lớn nhất của đặc trưng năng lượng theo thời gian khi đối chiếu cùng vị trí là 0,433. Phép kiểm này không phát hiện hết đoạn bị dịch thời gian. Mức biến đổi RMS trung vị trên 560 clip Val là −2,53 dB, trên 420 clip MAESTRO là +0,40 dB. Phân vị 90 của tỷ lệ công suất lỗi so với clean là 5,51 và 14,07 dB tương ứng. Không hiệu chỉnh các nguồn hay thay ngưỡng theo khác biệt này. [Đối chiếu mô tả về phân bố](../../artifacts/10_extension/v5/post_c3b/r05/external/source_stats.json).

**Kiểm thêm khi cho phép lệch mốc audio.** Dò 110 đoạn MAESTRO theo độ dịch thời gian với 500 crop C3 và lưới lấy mẫu trên 80 đoạn Val đủ độ dài. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r05/external/overlap.json) có tương quan lớn nhất 0,486, không chạm mức cảnh báo 0,80. Phạm vi không bao gồm phần ngoài crop của 420 nguồn train, bản phối khác, thay tốc độ hoặc chuyển giọng. Không mở Official Test.

**C3e, kiểm kê giữa lượt.** Đã kiểm bốn fold 0, 2, 3, 4. Mỗi fold đủ 84 nguồn và 588 dòng duy nhất, loss và feature hữu hạn. [Biên nhận từng fold](../../artifacts/10_extension/v5/post_c3b/r05/c3e/oof). Chưa xét thắng thua. Cả hai tài khoản phụ nhận HTTP 403 sau khi thu hồi quyền tạm, xem [biên nhận truy cập](ACCESS.jsonl).

### T2 · Parity PCM16, cặp đầu

Learned và M0 khớp PQ từng clip trên 80 nguồn/560 clip. [Sai lệch guard lớn nhất](../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) lần lượt là 4,16×10⁻¹⁷ và 5,55×10⁻¹⁷. Sai lệch PQ bằng 0 cho cả hai. Đây là phép kiểm kỹ thuật trên PCM16, không đổi kết luận trượt hard gate của C3b.

## T5 · C3e ngoài fold

**R1 đáng kiểm trên clip đủ độ dài.** Khi giữ V5 ở 80% clip, R1 có loss thấp hơn R0, còn R2 cao hơn. Mức giảm của R1 còn xa ngưỡng tương đối 5%. Kết quả này mở chẩn đoán M3 và chưa cho phép thay ứng viên.

| Đầu vào dự báo | AUROC | AUPRC | MR-STFT ở 80% | Δloss so R0 [CI95] | PQ −0,05 / gate |
|---|---:|---:|---:|---|---|
| R0, utility | 0,8224 | 0,4765 | 1,04592 | Mốc | Chưa chấm trên crop |
| R1, 28 đặc trưng radar | 0,9058 | 0,5770 | 1,03853 | −0,00739 [−0,01345, −0,00329] | Chưa chấm trên crop |
| R2, chênh lệch P và S | 0,6687 | 0,2136 | 1,06833 | +0,02241 [0,01792, 0,02731] | Chưa chấm trên crop |

Mỗi hàng dùng 420 nguồn, 2.940 crop 5 giây. Mỗi fold giữ ngoài 84 nguồn. Ở coverage 0,8, 2.352 crop giữ V5. Tỷ lệ trường hợp MR-STFT của V5 xấu hơn A0 là 10,85%. Logistic cho dự báo nhị phân, ridge cho chênh lệch loss. Mọi chuẩn hóa chỉ dùng các fold fit. Khoảng tin cậy ghép theo nguồn tính trên hiệu loss của các quyết định đã chọn. [Điểm phân loại](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) · [Risk–coverage](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv) · [Biên nhận và thời gian](../../artifacts/10_extension/v5/post_c3b/r05/c3e/oof).

Đã [đăng ký M3](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3.json) sau sàng lọc crop, trước khi đo trên Val. Dùng 28 đặc trưng từ X và S đã căn, so cùng số quyết định giữ V5 với M2. Tách kết quả PCM16 và PCM24. Không chọn κ, seed hay đổi ứng viên theo phân tích này.

### T5 · Khả năng nhận diện các ca thiệt hại lớn trên crop

**R1 xếp hạng tốt hơn R0 nhưng chỉ tìm lại khoảng một phần năm nhóm thiệt hại lớn nhất.** Đây là [các số đã có từ C3e](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) trên 420 nguồn và 2.940 crop ngoài fold. Nhóm 5% được xác định theo mức tăng MR-STFT của V5 so A0. Recall đo tỷ lệ ca thật trong nhóm này cũng nằm trong 5% được dự báo có thiệt hại cao nhất.

| Đầu vào | Brier ↓ | ECE ↓ | Spearman ↑ | Recall nhóm 5% ↑ |
|---|---:|---:|---:|---:|
| R0 | 0,07465 | 0,01892 | 0,8046 | 6,12% |
| R1 | 0,06401 | 0,01423 | 0,8526 | 20,41% |
| R2 | 0,09312 | 0,00767 | 0,3383 | 21,09% |

[Ở mức giữ V5 80%](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv), so với R0, chọn ngẫu nhiên làm tăng MR-STFT 0,05236 [0,04613, 0,05843]. Nếu biết trước thiệt hại thật, mức thay đổi là −0,01341 [−0,01975, −0,00946]. R1 đạt −0,00739 [−0,01345, −0,00329]. R2 có ECE thấp nhất nhưng tăng loss ở cùng tỷ lệ giữ. Các chỉ số phân loại trong bảng là ước lượng điểm. CI95 đi kèm hiệu loss ghép theo nguồn. Biên PQ và hard gate Val không áp dụng cho các crop.

[Phép so M3 trên Val](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3_report.json) sẽ giữ cùng số quyết định với M2 khi đối chiếu R0 và R1. Mọi clip trong nhóm reverb dùng quyết định đã cố định trên toàn Val. Chưa có kết quả M3 trên clip đủ độ dài.

### T2 · Hoàn tất kiểm PCM16

Cả bốn cấu hình tái lập đúng PQ ở từng ID. [Base-CTF và fixed](../../artifacts/10_extension/v5/post_c3b/r05/parity1.json) có sai lệch guard tối đa tương ứng 5,55×10⁻¹⁷ và 4,44×10⁻¹⁶. Ghép với [cặp đầu](../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) đủ 60 đối chiếu, mỗi cấu hình có 80 nguồn và 560 clip. Đây là đối soát kỹ thuật, không thay đổi điểm và CI ở T0. Đã chuyển sang A1 PCM24.

### T5 · Trạng thái M3

Lượt CPU m30-r1 dừng trước khi chấm vì sai lệch utility lớn nhất 0,00011277 vượt ngưỡng 0,00001. Phiên kế tiếp ghi đặc trưng tại LayerNorm và lấy utility của chính forward_track trên GPU. Hai phép so PCM16 và PCM24 sẽ dùng cùng tập quyết định nếu kiểm tra đạt. Chưa có kết luận M3 trên Val.

### Kiểm thử quy tắc chọn trước khi có kết quả A1

[20 kiểm thử trên Kaggle CPU](../../artifacts/10_extension/v5/post_c3b/r05/qa_selection.json) đều đạt. Đã thử ngưỡng số clip 9/10, ngưỡng guard bằng và vừa vượt 0,05, các tình huống chọn gamma, ranh giới PQ, FAD, KL, SSIM, xử lý hòa điểm Pareto và tỷ lệ giữ V5 ở M3. Một guard vượt dung sai kỹ thuật bị chặn kể cả khi cờ tổng báo đạt. Dữ liệu giả lập chỉ kiểm logic, không dùng để báo chất lượng mô hình.

### T3 và T4 · Kiểm tra chuyển audio

[10 ca kiểm tra trên tín hiệu tổng hợp](../../artifacts/10_extension/v5/post_c3b/r05/transferqa.json) đều đạt. Cùng một tín hiệu stereo dài 1.320.960 mẫu cho FLAC PCM24 trùng từng byte giữa đường lưu trước đây và đường chuyển mới. Đã kiểm hai bộ 560 ID, thứ tự, thiếu mẫu, trùng ID, NaN, sai hash và thay đổi tệp điểm. Chỉ so sánh chất lượng sau khi có đủ dữ liệu thực.

M1 dùng một lượt GPU cho các mức r. Mỗi CPU nhận một mức và chấm trọn 560 clip. Bộ tổng hợp kiểm tra cùng nguồn, thứ tự và phiên bản, sau đó tính FAD gộp cho mỗi arm. Phần A0 với prompt chung chạy trước trên CPU, tách khỏi lựa chọn κ. [Gói và quan hệ đầu vào](../../artifacts/10_extension/v5/post_c3b/r05/parallel_packages.json).

### T6 và T10 · Kiểm tra danh sách trước suy luận

Đã khắc phục lệch thứ tự giữa danh sách lúc sinh dữ liệu và danh sách bộ chấm yêu cầu. [Kiểm tra danh sách](../../artifacts/10_extension/v5/post_c3b/r05/roster_preflight.json) giữ nguyên mọi ID, nguồn và tệp đi kèm của 420 clip xác nhận, 50 clip C5 và 16 clip MedleyDB. [Kiểm thử biên nhận A0](../../scripts/v37/test_roster.py) phát hiện tệp sai nhóm, sai chiều dài, sai ID hoặc hash và cấu hình teacher sai. Đây là thử nghiệm phần mềm trên metadata. Cần kiểm biên nhận thật của A0 sau khi teacher-r1 hoàn tất. Chưa chấm ứng viên.

### T3 và T5 · Dữ liệu cho tài khoản dự phòng

Gói dự phòng khớp tệp Val gốc trên cả 80 nguồn và 560 clip. Có 560 đầu vào, 560 bản A0 và 80 bản sạch. Đã đối chiếu SHA của từng tệp mà không giải mã trên Mac. Gói private chỉ cấp quyền đọc tạm. [Biên nhận quyền](ACCESS.jsonl) · [Danh sách mã và đầu vào](../../artifacts/10_extension/v5/post_c3b/r05/val_pool_packages.json). Đã [xác minh lại trên Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/pool-mount0/pool_ready.json). Phiên bản bộ chấm khớp với CPU A1 ở bước tự kiểm. Chưa có điểm M1 mới.

### T6 · Kiểm tra quy trình xác nhận

Đường chuyển PCM24 và ghép bốn cột điểm vượt qua [9 kiểm thử trên CPU Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/confirmqa.json). Dùng dữ liệu tổng hợp để thử hai lần đọc gói 420 ID của hai hệ khác nhau, phát hiện sai số lượng và kiểm việc xử lý guard không có mẫu. Đã đối chiếu SHA của 7 tệp mã. Mã giữ nguyên cấu hình khi ghi kết quả C5 và MedleyDB. Đây là kiểm tra phần mềm, chưa có phép đo trên tập xác nhận, chưa có CI, kết luận theo biên PQ hoặc hard gate.

### T3 · Đối chứng chuyển về A0

M2 chuyển về A0 đúng 156 trong 560 clip. Tập ID trùng hoàn toàn với các trường hợp có trung bình utility hiệu dụng từ 0,5 trở lên. Chưa có kết luận về lợi ích hay hard gate từ số lần chuyển.

| Phép đo | N nguồn/clip | Thời gian CPU của worker | PQ so mức −0,05 và hard gate |
|---|---|---:|---|
| [M2, PCM24](../../artifacts/10_extension/v5/post_c3b/r05/export3/receipt.json) | 80/560 | 3.763,65 s | Cần bảng ghép, CI95 và guard |
| [Mốc A0 prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blindref0/receipt.json) | 80/560 | 3.702,36 s | Mốc cho T4, không dùng chọn ứng viên |

Hai worker đã hoàn tất và có cùng phiên bản bộ chấm. [Phân tích M2](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M2_tail.json) dùng MR-STFT để tách phần lợi ích giữ được và thiệt hại giảm đi. Đăng ký sau khi có biên nhận định tuyến, trước khi tính loss. Không thay threshold hoặc thử hệ số mới.

### T5 · O3, lựa chọn cục bộ với bản sạch

**O3 giảm MR-STFT 0,03782% so với O2, dưới ngưỡng 5%.** Khoảng tin cậy 95% cho mức giảm tương đối là [0,01290%, 0,10422%]. Đây là kết quả chẩn đoán trên 16 nguồn, 112 clip được chọn trước. Chỉ 6 clip có thay đổi được giữ sau khi đo lại toàn đoạn.

| Đại lượng | O2 | O3 | O3 − O2 và CI95 theo nguồn |
|---|---:|---:|---|
| MR-STFT | 0,93719 | 0,93684 | −0,00035 [−0,00093, −0,00013] |
| PQ | 7,54957 | 7,55114 | +0,00157 [−0,00163, +0,00940] |
| SSIM | 0,80347 | 0,80333 | −0,00014 [−0,00086, +0,00057] |
| FAD gộp | 0,13981 | 0,13971 | −0,00010 [−0,00116, +0,00070] |

[Biên nhận và CI](../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json) · [Từng ca trước và sau chọn](../../artifacts/10_extension/v5/post_c3b/r05/oracle0/region.csv) · [Quyết định](../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json). Một worker GPU mất 908,60 giây, gồm tính điểm. Mỗi lượt trong 10.000 lượt bootstrap giữ cặp theo nguồn, seed 42. Điểm ΔPQ và ΔFAD qua biên chẩn đoán −0,01 và +0,005. Biên PQ −0,05 so với A0 và hard gate trên Val 560 không áp dụng cho O3.

O3 dùng bản sạch để thử các vùng một giây trên bốn dải với chuyển tiếp 50 ms. Đây là tìm kiếm xấp xỉ, chưa loại trừ mọi cách xử lý cục bộ. Kết hợp với [quét hệ số cũ](../../artifacts/10_extension/v5/post_c3b/r04/c3d/strength_summary.json) nghiêng về r=0, chưa có đủ căn cứ mở M4, M5 thích nghi, M6 hay M7. Phép so M1 cùng PQ và kiểm M3 toàn đoạn vẫn cần thiết.

### T3 · Xuất xong M1

Mốc r=0 khớp SHA float32 của M0 ở 560/560 ID. [Biên nhận M1](../../artifacts/10_extension/v5/post_c3b/r05/mix0/m1_manifest.json) có 80 nguồn, bốn mức r và 2.240 SHA đầu ra PCM24. Worker GPU mất 2.148,11 giây, đỉnh bộ nhớ được cấp 804.623.872 byte. Bốn lượt chấm CPU đã bắt đầu. Đây là đối soát kỹ thuật. Chưa có CI cùng PQ, kết luận hard gate hay quyết định κ.

### T0 · Đã nhận đủ bảng gộp r04

Sáu tệp từ [main a4f6e72](https://github.com/aajayagh/sonicmaster-hybrid-extension/commit/a4f6e72d9ebdcc483bf0267c90c8872c4be5f2c7) khớp 560 ID và 80 nguồn. Đây là số lịch sử. Trong [phân rã Shapley của r04](../../artifacts/10_extension/v5/post_c3b/r04/c3d/interaction_ci.json), phần biên độ giảm MR-STFT nhiều nhất. Phần pha giảm MR-STFT nhưng làm tăng loss −PQ, tức giảm PQ. Không chọn lại cấu hình theo các phân tích này.

| Thành phần | Đóng góp MR-STFT [CI95] | Đóng góp vào −PQ [CI95] |
|---|---|---|
| Biên độ | −0,24535 [−0,26915, −0,21950] | −0,00183 [−0,01979, +0,01555] |
| Pha | −0,11387 [−0,12231, −0,10557] | +0,04823 [+0,02989, +0,06848] |
| Residual | −0,00097 [−0,00362, +0,00259] | +0,00007 [−0,00011, +0,00031] |

Mốc là F000, xem [quy ước dấu](../../scripts/extension/v5_c3d_score.py#L292). Biên −0,05 PQ so A0 và hard gate áp cho đầu ra hoàn chỉnh. [Kiểm đủ tệp](RECONCILE.md).

### T3 · M2 đánh đổi loss trung bình để giảm thiệt hại ở phần đuôi

**M2 làm MR-STFT trung bình tăng 0,00956 [0,00474, 0,01329] so với M0.** Mức tăng tương đối 0,93% ngược hướng với yêu cầu giảm ít nhất 5%. Trên 515 clip M0 tốt hơn A0, M2 giữ 96,37% tổng lợi ích. Trên 45 clip còn lại, M2 loại được 54,41% tổng thiệt hại. Giữ toàn bộ nguồn và tất cả ngoại lai.

| Đại lượng mới | Ước lượng | CI95 ghép theo nguồn |
|---|---:|---:|
| Tỷ lệ trả về A0 | 27,86% | [23,75%, 32,14%] |
| Lợi ích giữ được | 96,37% | [95,33%, 97,20%] |
| Thiệt hại loại được | 54,41% | [36,41%, 90,84%] |
| Giảm tương đối MR-STFT | −0,93% | [−1,30%, −0,45%] |
| ΔP95 của H | −0,00826 | [−0,05911, −0,00070] |
| Δtrung bình 10% H cao nhất | −0,03352 | [−0,07895, −0,01586] |

[Phép đo M2 và từng clip](../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json) dùng 80 nguồn, 560 clip, 10.000 lượt ghép, seed 42. H là chênh lệch MR-STFT so với A0. Trung bình 56 giá trị H lớn nhất giảm từ 0,06178 xuống 0,02826. Thời gian CPU của bước này là 2.041,46 giây. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M2_tail.json). Chờ bảng PQ và hard gate gộp, không thay M0 bằng M2.

### T2, T3, T5 và T6 · Đối soát trước tổng hợp

Các [kết quả A1 cặp đầu](../../artifacts/10_extension/v5/post_c3b/r05/export0/receipt.json) và [cặp sau](../../artifacts/10_extension/v5/post_c3b/r05/export1/receipt.json) đã có đủ biên nhận. [24 phép thử EnvA0](../../artifacts/10_extension/v5/post_c3b/r05/export2/smoke.json) trên 8 ID đều đạt, sai số đồng nhất κ=0 bằng 0. Đã kiểm [1.120 dòng của hai mức khác 0](../../artifacts/10_extension/v5/post_c3b/r05/export2/env_trace.json). Cả bốn mức [M1](../../artifacts/10_extension/v5/post_c3b/r05/mix0/m1_manifest.json) đã chấm từng bộ 560 clip và dùng cùng bộ chấm CPU với A1. Đang gộp từng phép so theo nguồn, chưa có quyết định κ.

Đã có [loss nền PCM16 cho M3](../../artifacts/10_extension/v5/post_c3b/r05/m3base0/m0_pcm16_loss.json). GPU phải xác nhận định tuyến trước khi so sánh M3. Đã kiểm [470 bản A0](../../artifacts/10_extension/v5/post_c3b/r05/teacher/receipt.json) trên 420 clip độc lập và 50 mẫu C5. Chưa chấm ứng viên trên các tập này.

## T2 · A1 không chọn được cấu hình qua hard gate

**Cả ba hệ C3b đều đạt SSIM và KL nhưng trượt ít nhất một guard.** Chỉ M0 còn trong biên PQ −0,05 theo ước lượng điểm. Cột 16 là điểm PCM16 cũ ghép lại, 24 là kết quả PCM24 mới. A0 giữ bản phát hành PCM16. Mỗi hàng dùng 80 nguồn và 560 clip. Nhóm Reverb có 79 nguồn và 214 clip.

| Hệ | PQ | ΔPQ với A0 [CI95] | PQ Reverb | SSIM | KL×1000 | FAD | MSD Reverb | Biên PQ | Guard trượt |
|---|---:|---|---:|---:|---:|---:|---:|---|---|
| A0 | 7,64685 | Mốc | 7,46807 | 0,59811 | 0,84368 | 0,13276 | 0,37730 | Mốc | Mốc |
| Base-CTF 16 | 7,19768 | −0,44917 [−0,52316, −0,37947] | 6,47083 | 0,81972 | 0,88567 | 0,13213 | 0,39249 | Trượt | bright, clip, stereo |
| Base-CTF 24 | 7,19768 | −0,44918 [−0,52316, −0,37947] | 6,47082 | 0,81972 | 0,88564 | 0,13184 | 0,39249 | Trượt | bright, clip, stereo |
| Fixed 16 | 7,59148 | −0,05537 [−0,09245, −0,02508] | 7,34695 | 0,78875 | 0,76853 | 0,07950 | 0,37734 | Trượt | clip |
| Fixed 24 | 7,59149 | −0,05536 [−0,09242, −0,02505] | 7,34696 | 0,78875 | 0,76851 | 0,07930 | 0,37734 | Trượt | clip |
| Learned 16 | 7,55945 | −0,08740 [−0,12441, −0,05529] | 7,24980 | 0,80700 | 0,76759 | 0,09392 | 0,37255 | Trượt | bright, clip |
| Learned 24 | 7,55945 | −0,08740 [−0,12443, −0,05530] | 7,24980 | 0,80700 | 0,76757 | 0,09372 | 0,37254 | Trượt | bright, clip |
| M0 16 | 7,60109 | −0,04576 [−0,08143, −0,01633] | 7,35544 | 0,78908 | 0,75480 | 0,07913 | 0,37857 | Đạt | bright, clip |
| M0 24 | 7,60109 | −0,04576 [−0,08143, −0,01634] | 7,35545 | 0,78908 | 0,75479 | 0,07887 | 0,37857 | Đạt | bright, clip |

[Quyết định và CI A1](../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) · [Bảng điểm theo nhóm](../../artifacts/10_extension/v5/post_c3b/r05/val_systems.csv) · [Hiệu và CI95](../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv) · [15 guard từng hệ](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv). Bootstrap ghép theo nguồn, 10.000 lượt, seed 42. Base-CTF là mốc đối chứng.

M0 giảm guard clip từ +0,33071 ở PCM16 xuống +0,08409 ở PCM24 nhưng vẫn vượt 0,05. Bright giữ ở +0,06282. Điểm clip PCM24 mới khác phép thử X3 cũ (+0,08305). Hai phép đo đều trượt. X3 cũ đi qua WAV của phép dò trên float, A1 ghi FLAC từ lần render tái lập. Chưa tách riêng nguyên nhân chênh lệch. Đổi cách xuất không cải thiện PQ rõ ràng, ΔPQ mới so cũ −0,00000063 [−0,00000785, +0,00000498].

| Guard M0-PCM24 | N nguồn / clip | Điểm [CI95] | Tỷ số median | Dịch tối đa | Số lần đổi kết luận |
|---|---|---|---:|---:|---:|
| Clip | 63 / 96 | +0,08409 [−0,04607, 0,09920] | −0,00183 | 0,11598 | 1 |
| Bright | 28 / 30 | +0,06282 [−0,01358, 0,18331] | +0,01183 | 0,03872 | 3 |

[Báo cáo ngoại lai](NO_C4_REPORT.md) ghi cả nguồn 1458848, 1466090, 1806770 và 751372. Không bỏ nguồn ở điểm chính. FAD gộp của M0 so A0 giảm 0,05389. Theo W2, CI jackknife 20 nhóm là [−0,05068, −0,02804] quanh tâm hiệu chỉnh −0,03936. CI BCa ở đuôi [−0,05530, −0,04425] được giữ trong biên nhận.

**Reverb còn là điểm yếu.** Trên 214 clip, M0 so A0 có ΔPQ −0,11263 [−0,15374, −0,07997], ΔSSIM +0,04536 [0,03807, 0,05330], ΔFAD +0,01894 [0,00614, 0,03013] và ΔMSD +0,00128 [−0,00044, 0,00340]. Luật chọn vẫn áp dụng trên toàn Val.

## T3 · EnvA0 sửa bright nhưng không vượt qua clip

**Không κ nào đạt điều kiện. Quy tắc dự phòng giữ κ=0.** Cùng 80 nguồn/560 clip, các mức κ dương đều có PQ trong 0,01 so với M0. Tuy nhiên clip còn +0,08203 ở κ=0,5 và +0,07988 ở κ=1. M2 trượt bright. M1 với r=1 qua các guard nhưng SSIM chỉ 0,59784, không đạt mức tăng 0,12 so A0. Các mức M1 còn lại đều trượt clip. Mức r=0,5 và 0,75 còn trượt punch.

| Hệ | PQ | ΔPQ với A0 [CI95] | PQ Reverb | SSIM | KL×1000 | FAD | MSD Reverb | Biên PQ | Guard trượt |
|---|---:|---|---:|---:|---:|---:|---:|---|---|
| M0 | 7,60109 | −0,04576 [−0,08143, −0,01634] | 7,35545 | 0,78908 | 0,75479 | 0,07887 | 0,37857 | Đạt | bright, clip |
| κ=0,5 | 7,60080 | −0,04606 [−0,08211, −0,01664] | 7,36046 | 0,79044 | 0,72761 | 0,07808 | 0,37687 | Đạt | clip |
| κ=1 | 7,59701 | −0,04984 [−0,08659, −0,01982] | 7,36249 | 0,79024 | 0,76225 | 0,07837 | 0,37614 | Đạt | clip |
| M2 | 7,61443 | −0,03243 [−0,06631, −0,00541] | 7,38173 | 0,78207 | 0,76146 | 0,07640 | 0,37821 | Đạt | bright |
| r=0,25 | 7,61487 | −0,03198 [−0,06057, −0,00936] | 7,38711 | 0,77253 | 0,72770 | 0,09201 | 0,37699 | Đạt | clip |
| r=0,5 | 7,62415 | −0,02270 [−0,03801, −0,01022] | 7,42464 | 0,70972 | 0,75821 | 0,12474 | 0,37654 | Đạt | clip, punch |
| r=0,75 | 7,64361 | −0,00324 [−0,00846, 0,00152] | 7,45571 | 0,64597 | 0,78217 | 0,14080 | 0,37637 | Đạt | clip, punch |
| r=1 | 7,64758 | +0,00073 [−0,00118, 0,00305] | 7,46982 | 0,59784 | 0,84320 | 0,13274 | 0,37761 | Đạt | Không |

[Biên nhận T3 và CI95](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) · [Phân tích độ nhạy từng guard](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv). Khi bỏ riêng nguồn 1458848, clip của κ=0,5 và κ=1 lần lượt về −0,02831 và −0,02507. Đây là kiểm tra độ nhạy, giữ nguyên nguồn để ra quyết định.

| Hệ | Bright | Dark | Airy | Mud | Boom | Warm | Xband | Clarity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 | +0,06282 | −0,00958 | +0,00780 | +0,01629 | +0,00624 | −0,01252 | +0,01389 | −0,05511 |
| κ=0,5 | +0,03450 | −0,00442 | +0,01263 | +0,01106 | +0,00359 | −0,00798 | +0,00508 | −0,07013 |
| κ=1 | +0,00684 | −0,00006 | −0,00431 | +0,00583 | +0,00303 | −0,00039 | +0,00111 | +0,00052 |
| M2 | +0,05694 | −0,00920 | −0,03034 | +0,01596 | +0,00657 | −0,01065 | +0,01509 | −0,06290 |
| r=0,25 | +0,01362 | −0,00331 | −0,03791 | +0,01218 | −0,00150 | −0,01188 | +0,00616 | −0,05238 |
| r=0,5 | +0,00607 | +0,00177 | −0,03185 | +0,00930 | −0,00846 | −0,00964 | +0,00197 | −0,06285 |
| r=0,75 | −0,01719 | +0,00068 | −0,02160 | +0,00349 | −0,00343 | −0,00515 | +0,00012 | −0,04142 |
| r=1 | +0,00000 | +0,00000 | −0,00007 | −0,00000 | −0,00001 | −0,00000 | +0,00000 | −0,00001 |

### T3 · PQ theo nhóm có và không có reverb

**So với M0, hai mức EnvA0 đều tăng PQ nhẹ trên clip có reverb và giảm PQ trên các clip còn lại.** Với κ=0,5, hai thay đổi gần như bù nhau trên toàn Val. So với A0, M0 mất nhiều PQ hơn ở nhóm reverb, dù SSIM tăng ở cả hai nhóm.

| Hiệu PQ [CI95] | Reverb, 79 nguồn / 214 clip | Không reverb, 80 nguồn / 346 clip | Toàn Val, 80 nguồn / 560 clip | Biên PQ −0,05 so A0 / hard gate toàn Val |
|---|---|---|---|---|
| M0 − A0 | −0,11263 [−0,15374, −0,07997] | −0,00441 [−0,05296, +0,03390] | −0,04576 [−0,08143, −0,01634] | Đạt theo điểm / trượt |
| EnvA0 κ=0,5 − M0 | +0,00501 [+0,00203, +0,00892] | −0,00358 [−0,00627, −0,00097] | −0,00029 [−0,00221, +0,00152] | Đạt theo điểm / trượt |
| EnvA0 κ=1 − M0 | +0,00705 [+0,00123, +0,01407] | −0,01096 [−0,01691, −0,00550] | −0,00408 [−0,00809, −0,00043] | Đạt theo điểm / trượt |

[Hiệu ghép cặp của từng nhóm](../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv) · [Điểm so A0 và kết luận theo guard](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json). Các hàng EnvA0 lấy M0 làm mốc để tách ảnh hưởng của chuyển đường bao phổ. Cột cuối dùng A0 làm mốc cho cả ba hệ. Mỗi CI lấy từ 10.000 lượt ghép theo nguồn, seed 42. Một nguồn có thể góp clip cho cả hai nhóm. Chưa kiểm định tương tác giữa nhóm và phương pháp. Không dùng nhãn reverb để điều phối hoặc chọn lại κ.

### Đối chiếu M1 tại cùng mức PQ

Cả hai điểm EnvA0 nằm bên trái mức PQ thấp nhất của M1. Chỉ 3.755/10.000 lượt với κ=0,5 và 151/10.000 lượt với κ=1 nội suy được, dưới mức 9.500. Không có ước lượng điểm tại cùng PQ. Không ngoại suy, không lấy CI của tập con nội suy được để kết luận EnvA0 tốt hơn.

![Đường M1 và hai điểm EnvA0 ngoài miền nội suy](../../artifacts/10_extension/v5/post_c3b/r05/plot/pareto_detail.png)

[Biểu đồ gốc](../../artifacts/10_extension/v5/post_c3b/r05/pareto.png) có nhãn gần M0 chồng nhau. Hình trên vẽ lại từ cùng tệp điểm, tách riêng vùng gần M0, không tính lại điểm.

## T5 và T9 · Chốt một ứng viên nghiên cứu

[Ứng viên](../../artifacts/10_extension/v5/post_c3b/r05/candidate.json) là M0-PCM24, c4_v3_learned epoch 20, ghi đè γ=1, F111, κ=0 và seed 20261201. Quyết định dựa trên đầu ra T2 và T3 đã đăng ký. [C4 đóng](NO_C4_REPORT.md). M3, codec, hai seed kiểm độ ổn định, blind và tập độc lập vẫn được theo dõi riêng. Không dùng chúng để chọn lại seed hoặc tinh chỉnh κ.

## T6.4 và T10.5 · Gói nghe đã kiểm, chưa có kết quả người nghe

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r05/listening-job0/receipt.json) xác nhận 40 câu từ 40 nguồn Val khác nhau. Mỗi nhóm reverb, EQ, dynamics và đa suy hao có 10 câu. Đã đối chiếu danh sách 240 tệp WAV, sáu bản cho từng câu, giao diện cục bộ và khóa đặt riêng. Sai lệch lớn nhất sau cân âm lượng dưới 0,000001 LU so với mục tiêu của từng câu.

Mẫu gồm 12 ca chọn từ nhóm ứng viên thắng A0 theo SSIM, 6 ca từ nhóm thua và 22 ca ngẫu nhiên. Đây là cách lấy mẫu phát triển. Chưa phát phiếu, chưa tính MOS, CI hoặc kiểm định dựa trên ý kiến người nghe. Không dùng gói này để quyết định PQ hay mở C4. [Hướng dẫn điều phối](LISTENING_PACK.md).

### T3 · M1 giảm lợi ích của M0 khi tăng mức dùng A0

**Mọi r dương đã đăng ký đều làm tăng MR-STFT trung bình so với M0.** Với r=0,25, PQ cải thiện so với M0, nhưng chỉ giữ 76,34% [75,33%, 77,28%] tổng lợi ích MR-STFT trên các clip mà M0 thắng A0. Mức giảm thiệt hại trên các clip còn lại là 4,80% [−1,56%, 15,67%], chưa rõ dấu.

| Hệ | MR-STFT [CI95] | Tăng loss tương đối [CI95] | P95 của H | Trung bình 10% H cao nhất | Biên PQ / hard gate |
|---|---|---|---:|---:|---|
| M0 | 1,02457 [0,97794, 1,07896] | Mốc | 0,00826 | 0,06178 | Đạt / trượt |
| r=0,25 | 1,10866 [1,06240, 1,16291] | 8,21% [7,17%, 9,18%] | 0,00797 | 0,05939 | Đạt / trượt |
| r=0,5 | 1,23944 [1,19478, 1,29106] | 20,97% [18,56%, 23,15%] | 0,01408 | 0,06368 | Đạt / trượt |
| r=0,75 | 1,32479 [1,28020, 1,37493] | 29,30% [25,88%, 32,41%] | 0,02095 | 0,05750 | Đạt / trượt |
| r=1 | 1,37625 [1,33054, 1,42624] | 34,32% [29,84%, 38,13%] | 0,00717 | 0,01476 | Đạt / trượt |

[Thống kê M1](../../artifacts/10_extension/v5/post_c3b/r05/m1tail0/m1_tail.json), [mốc M0](../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json) và [điểm PQ, guard](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json). Mỗi hàng có 560 clip, 80 nguồn, 56 clip trong phần đuôi. H là chênh lệch loss với A0. Bootstrapping ghép theo nguồn 10.000 lượt, seed 42. Mức tăng trình bày ở đây đổi dấu từ mức giảm trong JSON. Chi phí CPU bổ sung là 3.482,88 giây.

Đối chiếu trên 560 ID cho thấy r=0 khớp từng byte với F111. Ở r=1, độ lệch mẫu cực đại so với F000 là 5,96 × 10⁻⁷ và so với A0 đã căn là 7,75 × 10⁻⁷. So với A0 chưa căn, cực đại là 1,99997. Sai lệch theo mẫu phụ thuộc căn thời gian. Giữ riêng A0 phát hành khi so chất lượng.

### T3 · Độ nhạy của M1 và M2 theo nguồn

**Guard clip của M1 nhạy với nguồn 1458848, còn punch vẫn trượt ở hai mức r sau mọi lần bỏ một nguồn.** Trên 96 đoạn có clipping từ 63 nguồn, chỉ khi bỏ riêng 1458848 thì guard clip mới đổi từ trượt sang đạt ở cả ba mức r=0,25, 0,5 và 0,75. Đối với punch trên 36 nguồn và 40 clip, r=0,5 đạt giá trị +0,13399 [0,07460, 0,20030] và r=0,75 là +0,17630 [0,11988, 0,23789]. Cả hai còn trượt điều kiện tăng SSIM ít nhất 0,12. M2 đạt clip nhưng trượt bright trên 28 nguồn và 30 clip. Các hệ này đều đạt biên PQ −0,05 theo điểm trên toàn Val.

[So sánh các phương pháp và độ nhạy](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) · [Biên nhận gốc](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json). Giữ mọi nguồn ở điểm chính. Đây là cách đọc chi tiết kết quả đã có, không phát sinh lượt suy luận.

### T6.2 · Xác minh môi trường trước khi chạy độc lập

[Tài khoản dự phòng](../../artifacts/10_extension/v5/post_c3b/r05/external_route.json) đã đọc được đúng năm nguồn riêng tư. [Kiểm tra CPU](../../artifacts/10_extension/v5/post_c3b/r05/cohortcheck0/cohortcheck.json) đối chiếu đúng SHA, thời lượng, số kênh, ánh xạ 420 clip từ 60 nguồn, checkpoint và phiên bản bộ chấm. Không có clip nào được suy luận hoặc chấm điểm trong phép kiểm này.

Đã gửi một lượt suy luận duy nhất, giữ nguyên SHA của [gói đã đóng](../../artifacts/10_extension/v5/post_c3b/r05/independent_render_package.json). Chưa có kết quả xác nhận độc lập. Việc chuyển tài khoản không thay đổi cấu hình hay quyết định đóng C4.

### T6.1 · Kiểm chứng lần huấn luyện lặp đầu tiên

**Seed 20261202 đã huấn luyện xong và chọn epoch 19 theo lịch v3.** [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r05/seed20261202/receipt.json) khớp radar, deadzone, danh sách 420 nguồn train và 80 nguồn Val, gồm 2.940 và 560 crop. Thời gian huấn luyện trên Kaggle là 6.915,44 giây. SHA-256 checkpoint là `6ddbd15089ec776f78544bf2519c24e92344d54954e79c5c27a72d24f5d474da`.

[Đánh giá Val trọn đoạn](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_11_package.json) của seed này đã được gửi song song khi seed 20261203 còn xếp hàng. Đây là kết quả kiểm quy trình huấn luyện. Chưa đủ điểm ghép cặp, CI, kiểm biên PQ và hard gate của hai lượt lặp để kết luận về độ ổn định. Giữ seed gốc 20261201.

### T6.1 · Lượt xuất PCM24 của seed 20261202

**Đã kiểm đủ 560 ID trên 80 nguồn của lần lặp thứ nhất.** Mỗi ID có một SHA đầu ra. [Manifest](../../artifacts/10_extension/v5/post_c3b/r05/seedeval11/seeds_manifest.json) ghi thời gian render 1.200,12 giây và bộ nhớ GPU cấp phát cực đại 757.650.432 byte. [CPU chấm điểm](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_1_package.json) sử dụng đúng manifest này. Đây là biên nhận kỹ thuật. Chưa có kết quả PQ, CI95 hoặc hard gate của seed lặp. Giữ nguyên seed 20261201.

### T10.1 · Chuẩn bị báo cáo C5

**Đã tách 50 bản C5 khỏi tập xác nhận và đăng ký cách báo cáo trước khi chạy.** [Danh sách](../../artifacts/10_extension/v5/post_c3b/r05/external/c5.json) gồm 17 bản với đáp ứng phòng mới, 17 bản clipping và 16 bản EQ, mỗi nguồn có một clip. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_C5_report.json) dùng một lượt suy luận và cùng bộ điểm để so ứng viên, A0 và Base-CTF. FAD được tính trên các embedding gộp trong từng nhóm và từng lượt ghép theo nguồn.

[Bước tổng hợp](../../scripts/v37/c5_report.py) sẽ báo trung bình, CI95 và các phân vị 10, 50, 90 giữa các bản thu cho mức sử dụng A0 và tỷ lệ triệt pha. Thống kê từng bản tính cả vùng chồng lấn và phần đệm của bộ giải mã. Đã kiểm cấu trúc đầu vào và quy tắc [nhập kết quả](../../scripts/v37/verify_c5.py) bằng metadata. Chưa có điểm C5. Đây là phép kiểm mô tả, không áp biên PQ hoặc hard gate để chọn lại ứng viên.

### T5 và T10 · Kiểm thử trước khi tổng hợp M3 và C5

**Cả 11 phép kiểm trên dữ liệu tổng hợp đều đạt.** [Biên nhận CPU Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/followupqa.json) khớp SHA của 28 tệp. Đã kiểm cách tính lại tỷ số từ các tổng, hiệu FAD khi hai quyết định trùng nhau, giữ quyết định M3 trên nhóm reverb, bốn nhóm báo cáo C5 và hai lưới nối ở 4 giây và 20 giây. Khi hai cửa sổ đều im lặng, phép kiểm đếm riêng các trường hợp không xác định được độ lệch pha.

[Kiểm thử](../../scripts/v37/followupqa.py) không dùng bản ghi thật hoặc chạy mô hình. Chưa đánh giá chất lượng M3, C5 hay bài dài qua bước này.

### T10.3 · Phân biệt thời gian xử lý và độ lệch tín hiệu

**Đã chuẩn bị phép đo trên 10 bản MAESTRO dài. Chưa có kết quả thực nghiệm.** [Giao thức bài dài](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long.json) giữ lưới nối 4 giây của V5 và 20 giây của A0. [Phụ lục đo thời gian](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_timing.json) ghi riêng thời gian A0, chuyển qua PCM16, căn chỉnh và suy luận V5, sau đó xuất và đọc lại PCM24. RTF toàn bài là tổng thời gian này chia cho thời lượng tín hiệu. Đỉnh bộ nhớ CUDA tính khi chỉ có A0 và ứng viên cùng được nạp.

Sau khi dừng đồng hồ, đo độ lệch của từng đầu ra so với đầu vào trong phạm vi ±512 mẫu. Giá trị dương nghĩa là đầu ra trễ hơn. Khi kết quả chạm biên tìm kiếm, không thể khẳng định độ lệch thực nằm trong cửa sổ đó. Phép đo trên cả bài không cho biết thời gian người dùng phải đợi để nghe âm đầu tiên khi phát trực tiếp.

### T6.1 · Hoàn tất chấm riêng lần lặp thứ nhất

**Seed 20261202 đã chấm đủ 560 clip từ 80 nguồn.** [Biên nhận CPU](../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json) ghi 3.642,42 giây, khớp [lượt render](../../artifacts/10_extension/v5/post_c3b/r05/seedeval11/seeds_manifest.json) và phiên bản bộ chấm A1. Biên nhận chứa mã băm của PQ, điểm phổ và embedding. Các tệp điểm vẫn ở tài khoản chạy riêng. Chưa gộp với 20261201 và 20261203 nên chưa báo độ lệch chuẩn, CI, biên PQ hay hard gate của các seed lặp.

### T5 · M3 đạt kiểm tra kỹ thuật trên GPU

**Trên 80 nguồn và 560 clip, sai lệch tuyệt đối lớn nhất của utility và waveform đều bằng 0.** [Lượt ghi đặc trưng GPU](../../artifacts/10_extension/v5/post_c3b/r05/m3route0/policy.json) mất 1.338,86 giây, khắc phục chênh lệch của lượt CPU trước. Trong phép so chính, R1 và M2 cùng giữ V5 ở 404 clip. Đối chứng R0 cũng giữ 404 clip. Số lượng giống nhau không hàm ý cùng ID. Ở mức giữ 80%, R0 và R1 đều giữ 448 clip. Khi dùng ngưỡng đã học, R0 giữ 441 clip và R1 giữ 434 clip.

[Luật so sánh](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3.json) cố định các quyết định trên cả PCM16 và PCM24. Đã gửi bộ tổng hợp PCM16. Cần điểm ghép cặp và CI95 để kết luận về loss, biên PQ và hard gate.

## T5 · M3 giảm thiệt hại ở các ca xấu, chưa cải thiện loss trung bình

**M3 không qua sàng lọc trên cả hai định dạng. Giữ M0-PCM24.** Khi M3 và M2 cùng trả 156 trong 560 clip về A0, M3 loại được 95,88% tổng thiệt hại của M0 ở nhóm thua trên PCM24, còn M2 loại được 54,41%. Tuy nhiên, trên nhóm M0 thắng, M3 giữ ít lợi ích hơn. MR-STFT trung bình của M3 cao hơn M2 khoảng 0,29% theo ước lượng điểm. CI95 của mức giảm tương đối là [−0,89%, +0,36%], thấp hơn ngưỡng 5%. Bright vẫn vượt +0,05.

### Phép so chính trên 80 nguồn và 560 clip

R1 dùng 28 đặc trưng radar. R0 dùng utility trước và sau deadzone. M2 dùng ngưỡng utility hiệu dụng trung bình 0,5. Phép so chính giữ đầu ra V5 trên 404 clip có thiệt hại dự báo thấp nhất theo R1. Cách xếp hạng này cần biết cả danh sách và chỉ dùng cho chẩn đoán. [Chính sách đã cố định](../../artifacts/10_extension/v5/post_c3b/r05/m3route0/policy.json) áp dụng cùng các ID cho cả hai định dạng. A0 giữ PCM16 phát hành.

| M3, R1 giữ 404 clip | PQ | ΔPQ so A0 [CI95] | SSIM | KL×1000 | FAD | Clip | Bright | Biên PQ / hard gate |
|---|---|---|---|---|---|---|---|---|
| PCM16 | 7,62120 | −0,02565 [−0,05801, +0,00044] | 0,77403 | 0,75225 | 0,07978 | −0,00383 | +0,06355 | Đạt / trượt bright |
| PCM24 | 7,62120 | −0,02565 [−0,05801, +0,00045] | 0,77403 | 0,75223 | 0,07956 | −0,00383 | +0,06355 | Đạt / trượt bright |

[PCM16](../../artifacts/10_extension/v5/post_c3b/r05/m30/result.json) · [PCM24](../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) · [Tiêu chí](../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3.json). Trên PCM16, M3 − M2 có ΔMR-STFT +0,00256 [−0,00452, +0,00814], ΔPQ +0,00677 [−0,00243, +0,01669] và ΔFAD +0,00320 [−0,00030, +0,01281]. Ở cả hai định dạng, ΔPQ và ΔFAD theo điểm qua biên chẩn đoán −0,01 và +0,005. M3 trượt tiêu chí giảm loss và cận dưới CI dương. Mức giảm PQ so A0 qua biên −0,05 theo điểm, nhưng CI vẫn bao gồm mức giảm lớn hơn 0,05.

### Đối chiếu trên PCM24

Hiệu lấy hệ trước trừ hệ sau. Giảm loss tương đối dương nghĩa là tốt hơn. Mỗi CI95 ghép theo nguồn trong 10.000 lượt với seed 42. Mỗi lượt tính lại tỷ số và hiệu giữa hai FAD gộp. Hàng giữ 448 clip tương ứng mức 80%. Hàng 434 dùng ngưỡng xác định trên dữ liệu huấn luyện.

| So sánh và số clip giữ V5 | ΔMR-STFT | Giảm loss tương đối | ΔPQ | ΔFAD |
|---|---|---|---|---|
| R1 − M2, 404 | +0,00304 [−0,00380, +0,00924] | −0,29% [−0,89%, +0,36%] | +0,00678 [−0,00242, +0,01669] | +0,00316 [−0,00035, +0,01281] |
| R1 − R0, 404 | +0,00245 [−0,00431, +0,00820] | −0,24% [−0,79%, +0,42%] | +0,00634 [−0,00332, +0,01747] | +0,00347 [+0,00004, +0,01279] |
| R1 − R0, 448 | +0,00022 [−0,00926, +0,00504] | −0,02% [−0,49%, +0,91%] | +0,00084 [−0,00815, +0,00813] | +0,00403 [+0,00071, +0,01456] |
| R1 (404) − M0 | +0,01260 [+0,00116, +0,01817] | −1,23% [−1,76%, −0,07%] | +0,02011 [+0,00792, +0,03115] | +0,00070 [−0,00306, +0,01174] |
| R1 (434) − M0 | +0,00667 [−0,00510, +0,01151] | −0,65% [−1,12%, +0,51%] | +0,01364 [+0,00240, +0,02357] | +0,00189 [−0,00159, +0,01265] |

Ở mức giữ 404, M3 giảm SSIM so M2 với hiệu −0,00804 [−0,01682, −0,00275]. KL×1000 cũng giảm với hiệu −0,00922 [−0,02019, −0,00111]. So với M0, M3 tăng PQ nhưng mất SSIM và tăng MR-STFT. R1 có AUROC 0,92583 và AUPRC 0,52769 trên PCM24, cao hơn R0 ở 0,87258 và 0,40913. Ưu thế phân loại không chuyển thành lợi ích trung bình ở cùng tỷ lệ giữ.

Ở mức 80%, hiệu MR-STFT R1 − R0 là −0,00032 [−0,01096, +0,00421] trên PCM16 và +0,00022 [−0,00926, +0,00504] trên PCM24. Ở 404 clip, hiệu đều dương và R1 giữ ít lợi ích hơn R0. Tín hiệu từ [crop ngoài fold](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv) chưa lặp lại ổn định trên toàn đoạn. Theo điều kiện đã đăng ký, không mở R3–R5 hoặc MLP. Các nhánh M4–M7 vẫn thiếu bằng chứng cục bộ.

### Phần đuôi của chênh lệch MR-STFT trên PCM24

H là MR-STFT của hệ đang xét trừ MR-STFT của A0. Mức giữ lợi ích và loại thiệt hại tính theo tổng ở nhóm M0 thắng và thua tương ứng. CVaR90 lấy trung bình 56 giá trị H cao nhất. CI ở bảng này là của từng hệ. Chưa tính CI trực tiếp cho hiệu giữa hai tỷ lệ loại thiệt hại.

| Hệ và số clip giữ V5 | Trả về A0 | Lợi ích giữ lại [CI95] | Thiệt hại loại được [CI95] | P95 của H | CVaR90 [CI95] |
|---|---|---|---|---|---|
| M2, 404 | 156 | 96,37% [95,33%, 97,20%] | 54,41% [36,41%, 90,84%] | 0,00000 | 0,02826 [0,00332, 0,11733] |
| R0, 404 | 156 | 96,25% [95,22%, 97,08%] | 51,98% [27,41%, 91,59%] | 0,00000 | 0,02977 [0,00270, 0,11306] |
| R1, 404 | 156 | 94,80% [92,66%, 96,19%] | 95,88% [85,16%, 100,00%] | 0,00000 | 0,00255 [0,00073, 0,00612] |
| R0, 448 | 112 | 98,33% [97,62%, 98,81%] | 36,01% [14,23%, 83,44%] | 0,00000 | 0,03966 [0,00483, 0,16657] |
| R1, 448 | 112 | 97,29% [95,37%, 98,28%] | 92,50% [73,00%, 99,52%] | 0,00000 | 0,00465 [0,00150, 0,01277] |
| R1, 434 | 126 | 96,52% [94,54%, 97,65%] | 92,50% [73,00%, 99,52%] | 0,00000 | 0,00465 [0,00150, 0,01277] |

### Nhóm reverb và độ nhạy guard

Có 79 nguồn và 214 clip reverb. Hai chính sách giữ nguyên quyết định trên toàn Val, không xếp hạng lại theo nhóm. Bảng dùng PCM24.

| Reverb | M2 | M3 | M3 − M2 [CI95] |
|---|---|---|---|
| PQ | 7,38173 | 7,38515 | +0,003417 [−0,008673, +0,019887] |
| SSIM | 0,58245 | 0,58339 | +0,000937 [−0,004424, +0,005287] |
| KL×1000 | 1,16847 | 1,14921 | −0,019263 [−0,038568, −0,005039] |
| FAD | 0,19611 | 0,19708 | +0,000970 [−0,006730, +0,007567] |
| MSD | 0,37821 | 0,37734 | −0,000869 [−0,001938, +0,000004] |
| MR-STFT | 1,41908 | 1,41482 | −0,004258 [−0,015702, +0,007737] |

M3 có guard clip −0,00383 [−0,04445, +0,00110] trên 63 nguồn và 96 clip. Không lần bỏ riêng một nguồn nào đảo kết luận. Bright là +0,06355 [−0,01004, +0,18578] trên 28 nguồn và 30 clip. Bỏ riêng 1466090 hoặc 751372 đưa bright về +0,02492 hoặc +0,04880. Tỷ số theo median bằng 0. Vẫn giữ toàn bộ nguồn và kết luận trượt trên điểm chính.

### Kiểm tra chéo và chi phí

[Bộ tổng hợp](../../scripts/v37/m3.py) ghép điểm A0 và M0 đã lưu theo ID. [Lượt M2 riêng](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) chấm lại sau khi xuất PCM24. Hai cách khớp 156 quyết định, cả 15 guard, MR-STFT trung bình và FAD. Chênh lệch tuyệt đối PQ của M2 là 4,65 × 10⁻⁷ trên toàn Val và 1,17 × 10⁻⁶ trên nhóm reverb. Chênh lệch KL×1000 tương ứng là 4,25 × 10⁻⁷ và 1,09 × 10⁻⁶. Các sai lệch này nhỏ hơn một phần nghìn biên khoa học, giữ nguyên cả hai bộ điểm. Chưa quy nguyên nhân cho một phép tính cụ thể.

Hai lượt tổng hợp CPU mất 248,86 giây cho PCM16 và 246,03 giây cho PCM24. Thời gian GPU ghi đặc trưng là 1.338,86 giây. Các lượt dùng lại loss và điểm đã có, nên các số này không phải phép đo độ trễ triển khai M3. [Quyết định](../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json) · [Bảng các phương pháp](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md).

## T5 · C3d.6 khép lại chẩn đoán codec

**Cách trừ phần sai khác do codec làm tăng MR-STFT trung bình 22,78% so với A0 trên Val, CI95 [18,67%, 27,60%].** Trên 292 clip mà A0 vốn làm tốt hơn đầu vào, mức tăng là 49,99% [42,96%, 57,78%]. Nhánh này trượt ngay tiêu chí giảm loss 5%. Giữ nguyên tín hiệu A0 đưa vào V5. Không thay đổi [ứng viên](CONFIG_CANDIDATE.md) hay quyết định [đóng C4](NO_C4_REPORT.md).

### Kiểm tra tín hiệu trước khi so chất lượng

X là đầu vào suy hao, N là X sau một vòng mã hóa và giải mã không phục hồi, S là đầu ra A0 trước khi kẹp biên. Tín hiệu thử là T = X + (S − N). [Tám ca đầu tiên](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_parity.json) đều tái lập A0 sau xuất PCM16 đến từng mẫu. [Cả 560 clip](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec.csv) tiếp tục khớp. Sai số tuyệt đối lớn nhất của đẳng thức S − X = (N − X) + (S − N) là 2,38 × 10⁻⁷, dưới mức 2 × 10⁻⁶. T được tính trong miền float và so với S sau cùng phép kẹp biên và xuất PCM16. Không dùng tín hiệu A0 đã lượng tử hóa để tính S − N.

### So sánh ghép theo nguồn

| Nhóm | Nguồn / clip | Loss X | Loss A0 | Loss T | T − A0 [CI95] | Giảm tương đối [CI95] |
|---|---:|---:|---:|---:|---|---|
| Toàn Val | 80 / 560 | 1,68487 | 1,37478 | 1,68791 | 0,31312 [0,25652, 0,37615] | −22,78% [−27,60%, −18,67%] |
| A0 tốt hơn X | 79 / 292 | 2,40684 | 1,39355 | 2,09012 | 0,69657 [0,60336, 0,79765] | −49,99% [−57,78%, −42,96%] |

Cột cuối bằng 1 trừ tỷ số tổng loss của T trên tổng loss của A0. Giá trị âm nghĩa là T làm tăng loss. Nhóm A0 tốt hơn X được xác định bằng chính MR-STFT và chỉ dùng để mô tả. Trong từng lượt bootstrap, giữ các biến thể đi cùng nguồn và tính lại tỷ số trên cùng các nguồn. [Báo cáo BCa](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) dùng 10.000 lượt, seed 42, kiểm lại ước lượng điểm và CI percentile của [worker gốc](../../artifacts/10_extension/v5/post_c3b/r05/codec0/result.json). Cả hai khoảng được lưu, bảng dùng BCa theo [giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_diagnostics.json).

Khi bỏ riêng từng nguồn, mức tăng loss trên toàn Val nằm trong khoảng 22,09% đến 23,31%. Không lần nào T có lợi. Giữ đủ 80 nguồn trong phân tích chính. Mốc A0 trên GPU là 1,37478384, so với 1,37477460 ở [phép đo CPU M2](../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json). Độ lệch trung bình dưới 10⁻⁵. So sánh T và A0 luôn dùng số cùng lượt trên GPU.

### Đặc trưng trước khi kẹp biên

| Tín hiệu | Đỉnh tuyệt đối trung bình [CI95] | Số clip có đỉnh > 1 | Cosin pha trung bình so X [CI95] | Độ lệch tuyệt đối trung bình, mẫu [CI95] |
|---|---|---:|---|---|
| N | 1,06085 [1,01928, 1,10508] | 231 | 0,86230 [0,84225, 0,87827] | 0,152 [0,105, 0,241] |
| S | 1,17315 [1,11880, 1,22871] | 403 | 0,72153 [0,70085, 0,74085] | 11,518 [8,354, 15,974] |
| T | 1,50328 [1,42759, 1,57670] | 462 | 0,78088 [0,76553, 0,79559] | 8,086 [5,293, 12,084] |

[Bảng trên](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) dùng 560 clip từ 80 nguồn. Cosin pha dùng trọng số theo tích biên độ phổ. Không có trường hợp chạm giới hạn tìm độ lệch ±512 mẫu. Đây là độ lệch so với đầu vào suy hao. T có pha gần X hơn theo điểm nhưng có nhiều đỉnh vượt biên hơn S. Phép thử không tách riêng nguyên nhân và không chứng minh codec là nguồn gây lỗi của mô hình.

[Worker GPU](../../scripts/v37/codec.py) mất 4.930,91 giây cho toàn lượt, gồm chuẩn bị, suy luận và đo. Không có đồng hồ riêng cho VAE. [Tổng hợp CPU](../../scripts/v37/codec_report.py) mất 0,79 giây cho phần tính từ bảng cũ. Không đo PQ, FAD hoặc 15 guard của T nên không đưa ra kết luận về biên PQ −0,05 hoặc hard gate của V5 từ phép thử này. Không mở nhánh thay S trong decoder. [Quyền đọc tạm](ACCESS.jsonl) cho codec đã thu hồi và kiểm lại HTTP 403.

**T5 đã hoàn tất.** [Quyết định từng nhánh](../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json) và [bảng đối chứng](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) ghi các phép đo và lý do không mở nhánh tiếp theo. Các phép xác nhận, prompt chung và kiểm tra ngoài phân bố vẫn dùng ứng viên đã chọn trước đó.

## T6.3 và T10.2 · Hai bài MedleyDB có hiệu PQ trái dấu

**So với A0, M0-PCM24 tăng PQ 0,22658 trên Rainfall và giảm 0,20032 trên Scotch Morris.** Hiệu gộp +0,01313 che khuất sự khác biệt này. Bộ Sample có hai nguồn độc lập, mỗi nguồn tám biến thể. Chỉ mô tả trên phần có sẵn. Ba bản phối đầy đủ còn [thiếu](BLOCKED_FOR_BAO.md), nên chưa có kết quả cho bộ năm bài.

| Bài | Số clip | PQ đầu vào | PQ A0 | PQ Base-CTF | PQ M0 | M0 − A0 |
|---|---:|---:|---:|---:|---:|---:|
| Liz Nelson · Rainfall | 8 | 8,26627 | 8,00699 | 8,24047 | 8,23358 | +0,22658 |
| Phoenix · Scotch Morris | 8 | 7,46795 | 8,00824 | 7,70102 | 7,80792 | −0,20032 |

[Danh sách 16 clip](../../artifacts/v36/medley/sample_manifest.json) gồm bright, dark, boom, volume, stereo, clip, mix và bright kết hợp mix. Mỗi bài được đo trên cùng đoạn nhạc ở cả tám trường hợp. [Kết quả theo bài](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) dùng A0 đã lưu của V36 và đúng checkpoint clean của V37. Trên Rainfall, cả A0 và M0 có PQ thấp hơn đầu vào. Trên Scotch Morris, cả hai có PQ cao hơn đầu vào.

### Điểm gộp trên 2 nguồn, 16 clip

| Hệ | PQ | SSIM | KL×1000 | FAD-CLAP |
|---|---:|---:|---:|---:|
| Đầu vào | 7,86711 | 0,94713 | 0,49071 | 0,03211 |
| A0 | 8,00762 | 0,64003 | 0,97721 | 0,27814 |
| Base-CTF | 7,97074 | 0,90799 | 0,73260 | 0,06185 |
| M0-PCM24 | 8,02075 | 0,88945 | 0,86205 | 0,08678 |

[Biên nhận chính](../../artifacts/10_extension/v5/post_c3b/r05/medley/result.json) ghi 134,54 giây trong bước suy luận và chấm. M0 có PQ cao nhất trong bảng. SSIM, KL và FAD của M0 tốt hơn A0 nhưng kém Base-CTF và đầu vào. Điểm theo tham chiếu và PQ trả lời những câu hỏi khác nhau. Chưa có ý kiến người nghe.

| M0 trừ mốc | ΔPQ [CI95] | ΔSSIM [CI95] | ΔKL×1000 [CI95] | ΔFAD [CI95] |
|---|---|---|---|---|
| A0 | +0,01313 [−0,20032, +0,22658] | +0,24942 [+0,21686, +0,28198] | −0,11516 [−0,14170, −0,08862] | −0,19137 [−0,20355, −0,17686] |
| Base-CTF | +0,05001 [−0,00690, +0,10691] | −0,01854 [−0,02061, −0,01646] | +0,12945 [+0,06304, +0,19586] | +0,02493 [+0,01922, +0,03145] |
| Đầu vào | +0,15364 [−0,03269, +0,33997] | −0,05768 [−0,08193, −0,03343] | +0,37134 [+0,15244, +0,59023] | +0,05466 [+0,02943, +0,08115] |

[Phụ lục báo cáo](../../artifacts/10_extension/v5/post_c3b/r05/protocol_medley_report.json) được ghi sau khi biết tổng điểm, trước khi đọc các tệp điểm từng clip. [Tổng hợp bằng CPU](../../scripts/v37/oodreport.py) mất 4,46 giây, không suy luận lại. Bootstrap ghép theo bài 10.000 lượt với seed 42, giữ đủ tám biến thể của từng bài. FAD tính từ embedding gộp trong từng lượt rồi lấy hiệu. Với hai bài chỉ có ba cách phân bổ trọng số. Những khoảng trên chỉ mô tả độ nhạy của mẫu. Không dùng chúng để suy luận cho nhạc nói chung, xét biên −0,05 PQ hay thay thế hard gate của T6.2.

Đã thu hồi ba quyền xem riêng cho MedleyDB và xác minh cả ba trả HTTP 403. [Biên nhận quyền](ACCESS.jsonl). Không thay đổi ứng viên hoặc quyết định đóng C4.

### T6.2 · Đã hoàn thành lượt suy luận độc lập duy nhất

**Base-CTF và M0-PCM24 đều đã xuất đủ 420 clip trên 60 nguồn.** [Bản kê](../../artifacts/10_extension/v5/post_c3b/r05/independent/independent_manifest.json) có 840 SHA đầu ra. Thời gian vòng suy luận và xuất là 1.229,83 giây, đỉnh bộ nhớ cấp phát 755.376.128 byte. Bốn lượt [chấm CPU](LEASE.md) dùng cùng danh sách và cùng mã, mỗi hệ đủ 420 clip. Cần đủ biên nhận đầu vào, A0, Base-CTF và M0 mới tính hiệu ghép theo nguồn và FAD gộp. Chưa có kết quả điểm, CI hay phán quyết cho tập độc lập.

### T4 · Hoàn tất xuất M0 với prompt chung

**Đã xác minh 560 ID và mã băm đầu ra từ 80 nguồn.** [Biên nhận render](../../artifacts/10_extension/v5/post_c3b/r05/blind0/blind_manifest.json) khớp [A0 dùng prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blindref0/receipt.json). Chỉ xuất M0 vì κ=0. Thời gian render 1.416,56 giây và đỉnh bộ nhớ GPU cấp phát 757.650.432 byte. Đã gửi phiên chấm riêng. Cần đủ điểm và CI để đối chiếu M0 với A0 trên prompt chung, rồi so M0 ở hai điều kiện prompt.

### T4 · Chấm xong M0 với prompt chung

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r05/arm-score4/receipt.json) xác nhận đủ 560 clip của 80 nguồn và các tệp PQ, điểm phổ, embedding. Thời gian chấm CPU là 2.633,58 giây. Phiên bản phần mềm trùng với lượt chấm A0 dùng cùng prompt. Đã gửi bộ tổng hợp và chưa diễn giải điểm hoặc cảnh báo từ biên nhận kỹ thuật.

### T6.2 · Đã kiểm đủ bốn cột của tập độc lập

Các lượt chấm [đầu vào](../../artifacts/10_extension/v5/post_c3b/r05/independent/ind_column_0/receipt.json), [A0](../../artifacts/10_extension/v5/post_c3b/r05/independent/ind_column_1/receipt.json), [Base-CTF](../../artifacts/10_extension/v5/post_c3b/r05/independent/ind_column_2/receipt.json) và [M0-PCM24](../../artifacts/10_extension/v5/post_c3b/r05/independent/ind_column_3/receipt.json) đều có 420 clip trên 60 nguồn. Đã kiểm liên kết tới cùng bản kê và phiên bản phần mềm trước khi gửi bộ tổng hợp. Các biên nhận riêng chưa cho biết kết quả qua từng ngưỡng.

## T4 · Kết quả prompt chung

**Khi cả hai hệ dùng prompt chung, M0 thấp hơn A0 0,06198 điểm PQ và trượt hai guard.** Cả hai điều kiện đều kích hoạt cảnh báo đã đăng ký. Nếu chỉ đổi prompt cho M0, mức giảm PQ nhỏ hơn, 0,01819. Đây là hai câu hỏi khác nhau. Không dùng kết quả này để đổi cấu hình.

Teacher nhận câu “Restore and master this music track” thay cho prompt mô tả suy hao. V5 chỉ nhận tín hiệu âm thanh. [Bản kê M0](../../artifacts/10_extension/v5/post_c3b/r05/blind0/blind_manifest.json) dùng cùng checkpoint, γ=1, F111, κ=0, đầu ra PCM24. A0 giữ PCM16. Cả hai phép so dùng Val 80 nguồn và 560 clip, bootstrap ghép 10.000 lượt theo nguồn, seed 42.

| Hệ và prompt | PQ | SSIM | KL×1000 | FAD | PQ reverb | Biên PQ −0,05 và hard gate so A0 cùng prompt |
|---|---:|---:|---:|---:|---:|---|
| A0 gốc | 7,64685 | 0,59811 | 0,84368 | 0,13276 | 7,46807 | Mốc |
| M0 gốc | 7,60109 | 0,78908 | 0,75479 | 0,07887 | 7,35545 | Đạt theo điểm, trượt bright và clip |
| A0 chung | 7,64488 | 0,59582 | 1,10509 | 0,13244 | 7,42945 | Mốc |
| M0 chung | 7,58290 | 0,78841 | 1,06288 | 0,08187 | 7,30560 | Trượt biên PQ, clip và dark |

[Bảng điểm](../../artifacts/10_extension/v5/post_c3b/r05/blind_systems.csv) · [Hiệu ghép cặp](../../artifacts/10_extension/v5/post_c3b/r05/blind_contrasts.csv) · [Guard và mốc teacher](../../artifacts/10_extension/v5/post_c3b/r05/blind_guards.csv) · [Kết quả gốc](../../artifacts/10_extension/v5/post_c3b/r05/blind_result.json).

| Đại lượng [CI95] | M0 chung − A0 chung | M0 chung − M0 gốc |
|---|---|---|
| ΔPQ | −0,06198 [−0,09814, −0,03272] | −0,01819 [−0,02859, −0,00889] |
| ΔSSIM | +0,19259 [+0,17895, +0,20602] | −0,00067 [−0,00272, +0,00107] |
| ΔKL×1000 | −0,04221 [−0,07480, −0,01003] | +0,30809 [+0,25541, +0,36667] |
| ΔFAD | −0,05057 [−0,04789, −0,02494]¹ | +0,00300 [+0,00042, +0,00432] |
| ΔPQ reverb, 79 nguồn / 214 clip | −0,12385 [−0,16855, −0,08966] | −0,04984 [−0,07307, −0,03016] |
| ΔPQ ngoài reverb, 80 nguồn / 346 clip | −0,02371 [−0,07004, +0,01348] | +0,00139 [−0,00677, +0,01017] |

¹ Hiệu FAD gộp là −0,05057. CI theo W2 dùng jackknife chia nhóm, tâm hiệu chỉnh −0,03642. Điểm gộp có thể nằm ngoài khoảng quanh tâm hiệu chỉnh. FAD được tính lại trên embedding gộp ở mỗi lượt.

[Quy tắc cảnh báo](../../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json) xét ΔPQ ≤ −0,05 với cận trên CI âm, ΔSSIM ≤ −0,02 hoặc số guard trượt tăng. M0 chung so A0 chung kích hoạt cảnh báo PQ và số guard. A0 chung là mốc của chính nó nên có 0 vi phạm theo định nghĩa. M0 chung so M0 gốc không kích hoạt cảnh báo nào, dù PQ giảm và KL tăng. Cả hai phiên bản M0 đều trượt hai guard, nhưng dark thay cho bright. Mỗi bộ guard đều dùng A0 với prompt tương ứng.

### Nguồn ảnh hưởng mạnh

| Guard M0 chung | Nguồn / clip | Điểm [CI95] | Tỷ số median | Lần đổi kết luận khi bỏ từng nguồn |
|---|---:|---|---:|---:|
| Clip | 63 / 96 | +0,25697 [−0,02364, +0,29294] | −0,00159 | 1 |
| Dark | 21 / 29 | +0,05513 [+0,00279, +0,11508] | +0,02312 | 3 |

Khi bỏ riêng 1458848, clip về −0,01702. Khi bỏ riêng 1099317, 1107410 hoặc 1234846, dark lần lượt về +0,04235, +0,04987 hoặc +0,03637. Bright ở prompt chung là +0,00537. Phân tích chính giữ mọi nguồn. T4 là phép kiểm độ nhạy với prompt, chưa cung cấp kết quả nghe của người thật.

## T6.2 và T9 · Ứng viên không đạt xác nhận độc lập

**M0-PCM24 thấp hơn A0 0,19290 điểm PQ trên 420 clip từ 60 bản piano MAESTRO.** CI95 của hiệu M0 − A0 là [−0,23107, −0,15984]. Toàn bộ khoảng nằm dưới biên −0,05. Guard punch là +0,19929, cao hơn mức tối đa +0,05. Cả hai tiêu chí đều trượt. Mức tăng SSIM đạt yêu cầu, KL nằm trong giới hạn và FAD thấp hơn A0. [Quyết định](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) giữ M0 cho nghiên cứu, đóng C4.

### Bốn hệ trên cùng mẫu

| Hệ | PQ | PQ reverb | SSIM | KL×1000 | FAD | MSD reverb | Biên PQ / hard gate |
|---|---:|---:|---:|---:|---:|---:|---|
| Đầu vào | 6,90296 | 6,63735 | 0,82743 | 2,07978 | 0,09035 | 0,43089 | Tham chiếu |
| A0 | 7,52852 | 7,47745 | 0,73741 | 1,04740 | 0,20283 | 0,39456 | Mốc |
| Base-CTF | 7,18237 | 6,96084 | 0,86586 | 1,12664 | 0,09540 | 0,41429 | Trượt / trượt KL và 4 guard |
| M0-PCM24 | 7,33562 | 7,19953 | 0,86605 | 0,99614 | 0,08265 | 0,39628 | Trượt / trượt punch |

[Toàn bộ điểm](../../artifacts/10_extension/v5/post_c3b/r05/independent_systems.csv) · [75 hiệu và CI95](../../artifacts/10_extension/v5/post_c3b/r05/independent_contrasts.csv) · [Từng guard](../../artifacts/10_extension/v5/post_c3b/r05/independent_guards.csv) · [Kết quả gốc](../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json). Nhóm reverb có 174 clip thuộc 60 nguồn.

| So sánh [CI95] | ΔPQ | ΔSSIM | ΔKL×1000 | ΔFAD |
|---|---|---|---|---|
| M0 − A0 | −0,19290 [−0,23107, −0,15984] | +0,12864 [+0,12002, +0,13781] | −0,05126 [−0,10762, +0,01650] | −0,12018 [−0,13521, −0,10116] |
| M0 − Base-CTF | +0,15326 [+0,13061, +0,17876] | +0,00019 [−0,00249, +0,00283] | −0,13050 [−0,18859, −0,07592] | −0,01275 [−0,02131, −0,00538] |
| Base-CTF − A0 | −0,34616 [−0,39528, −0,30112] | +0,12845 [+0,11878, +0,13858] | +0,07924 [−0,01111, +0,17930] | −0,10743 [−0,12809, −0,08280] |

[Tiêu chí đăng ký](../../artifacts/10_extension/v5/post_c3b/r05/confirm_protocol.json) yêu cầu SSIM tăng ít nhất 0,12 theo điểm và cận dưới CI95 của hiệu lớn hơn 0. Cả hai điều kiện SSIM đều đạt. KL×1000 của M0 nằm dưới mức 1,05 lần A0, dù CI của hiệu KL vẫn chứa 0. FAD gộp thấp hơn A0. Việc M0 có PQ cao hơn Base-CTF không bù được chênh lệch với A0, mốc đã khóa trước khi chạy.

### PQ theo nhóm

| Phạm vi | Nguồn / clip | PQ A0 | PQ M0 | ΔPQ M0 − A0 [CI95] |
|---|---:|---:|---:|---|
| Có reverb | 60 / 174 | 7,47745 | 7,19953 | −0,27792 [−0,31916, −0,24325] |
| Không reverb | 60 / 246 | 7,56465 | 7,43188 | −0,13277 [−0,17566, −0,09236] |
| Một suy hao | 60 / 240 | 7,55317 | 7,41094 | −0,14224 [−0,18548, −0,10377] |
| Hai suy hao | 60 / 120 | 7,51761 | 7,27755 | −0,24006 [−0,29229, −0,19339] |
| Ba suy hao | 60 / 60 | 7,45174 | 7,15052 | −0,30122 [−0,36675, −0,24961] |

Cận trên CI95 của ΔPQ đều dưới −0,05 ở từng nhóm. Mức giảm quan sát được lớn hơn ở nhóm có reverb và nhóm ba suy hao. Những nhóm này chồng lấn, nên bảng không tách được tác động riêng của từng loại suy hao. Trong nhóm reverb, ΔMSD là +0,00173 [−0,00261, +0,00579]. Quy tắc quyết định dùng toàn tập.

### Guard và độ nhạy từng nguồn

Có 14 guard đủ số clip để áp ngưỡng. M0 đạt 13 và trượt punch. Không có mẫu vocal, nên không thể đánh giá guard đó. Base-CTF trượt mic, punch, stereo và warm. Điểm guard là tổng chênh lệch lỗi với A0 chia tổng lỗi đầu vào. Đây là tỷ số, không bị giới hạn trong [−1, 1].

| Guard của M0 | Nguồn / clip | Ước lượng [CI95] | Tỷ số median | Lần đảo khi bỏ một nguồn |
|---|---:|---|---:|---:|
| punch | 24 / 27 | +0,19929 [+0,09183, +0,33930] | +0,10110 | 0 |
| mic | 30 / 43 | +0,04815 [−0,00594, +0,12747] | +0,05397 | 8 |
| clip | 42 / 67 | −3,92549 [−69,32952, −1,10335] | −0,11380 | 0 |
| bright | 20 / 22 | −0,01400 [−0,17448, +0,00553] | −0,06606 | 0 |

- **Punch trượt ổn định.** Cận dưới CI95 +0,09183 vẫn cao hơn +0,05. Bỏ lần lượt 24 nguồn cho các giá trị từ +0,16734 tới +0,21599. Không nguồn đơn lẻ nào làm đổi kết luận.
- **Mic sát ngưỡng.** Điểm chính +0,04815 đạt, nhưng 8 trong 30 lần bỏ nguồn làm đổi kết luận. Bỏ riêng `maestro_269b4d89b9f62805` đưa guard lên +0,07170.
- **Clip có khoảng rất rộng.** Khi bỏ riêng `maestro_055df1003f5a6bb7`, guard từ −3,92549 về −11,62833. Mọi lần bỏ nguồn vẫn cho điểm dưới ngưỡng. Không quy độ lớn này cho một nguyên nhân cụ thể hoặc diễn giải thành phần trăm chất lượng. Giữ toàn bộ nguồn trong phân tích chính.

### Giới hạn và tính toàn vẹn của lượt xác nhận

Đây là một lượt trên 60 bản piano ngoài SonicMaster, mỗi bản bảy biến thể. Không có giọng hát. Phân bố suy hao và mức thay đổi RMS khác Val. Dùng [đáp ứng phòng Detmold](../../artifacts/10_extension/v5/post_c3b/r05/external/ir_receipt.json) vì không xác minh được danh sách OpenAIR gốc. [Kiểm kê](../../artifacts/10_extension/v5/post_c3b/r05/external/audit.json) có 22 đoạn clipping ẩn. Không dùng số này để điều chỉnh cách tạo suy hao hoặc lọc mẫu. Kết quả áp dụng cho tập piano và quy trình đã đo.

Bốn cột dùng cùng mã đã kiểm SHA, cùng bản kê render, thứ tự ID và phiên bản phần mềm. Mỗi tệp điểm có SHA riêng. Trong mỗi lần lấy mẫu lại, các hệ dùng chung nguồn và mọi biến thể của nguồn đó. CI95 ghép cặp theo 60 nguồn, 10.000 lượt, seed 42. FAD được tính lại từ embedding gộp trước khi lấy hiệu. [Lượt gộp](../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json) mất 130,52 giây. Năm quyền xem tạm đã được [thu hồi và kiểm HTTP 403](ACCESS.jsonl). Không chạy lại xác nhận. Hai tập khóa vẫn đóng.

### T6.1 · Hoàn tất hai lần huấn luyện lặp

**Cả hai lần lặp dùng cùng lịch v3, cùng radar và cùng cách chia nguồn.** Mỗi lượt dùng 2.940 crop của 420 nguồn train và 560 crop của 80 nguồn Val. Hai script huấn luyện chỉ khác giá trị seed. Thời gian lấy từ biên nhận mới trên Kaggle.

| Seed | Epoch được chọn | Thời gian train (giây) | Đánh giá Val trọn đoạn | Biên PQ −0,05 và hard gate |
|---|---:|---:|---|---|
| [20261202](../../artifacts/10_extension/v5/post_c3b/r05/seed20261202/receipt.json) | 19 | 6.915,44 | [Đã chấm 560 clip](../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json) | Chưa tổng hợp |
| [20261203](../../artifacts/10_extension/v5/post_c3b/r05/seed20261203/receipt.json) | 20 | 7.023,47 | [Đã gửi xuất PCM24](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_12_package.json) | Chưa tổng hợp |

SHA-256 của checkpoint thứ hai là `f143ef55fb5b34f8a4212e34e3efa95925a839d660310862c2031760c8fc7f6b`. Epoch và thời gian là số ghi nhận cho từng lượt, không có CI theo nguồn. Chưa đủ điểm để báo CI95 ghép cặp và độ lệch chuẩn mẫu giữa ba seed. Theo [giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_seed_execution.json), giữ seed 20261201.

### T10.3 · Kiểm tra cách ghép theo bài

**Bảy phép kiểm của bộ tổng hợp đã đạt trên dữ liệu giả lập.** [Biên nhận Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/longqa.json) xác nhận hai tỷ số thời gian xử lý trên thời lượng, độ trải của utility giữa các đoạn, dấu của hiệu ghép, bất biến với thứ tự bản thu, xử lý pha không xác định và từ chối ID trùng. Không có số đo trên bài thật trong phép thử này.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_report.json) dùng 10 bản thu làm đơn vị thống kê. Trên lưới 4 giây và 20 giây, lấy trung vị và phân vị 95 tại điểm nối trừ cùng đại lượng ở các vị trí cách đó 250 ms. So hiệu này giữa V5 và A0 trong cùng bản rồi tính trung bình theo bài. Mỗi lượt bootstrap lấy lại các bản thu theo cặp và tính lại RTF từ tổng số giây. Chỗ thiếu thông tin pha được ghi riêng. Nếu một bản không đủ thông tin thì không kết luận cho phép so liên quan trên cả tập.

[Hàm đo độ lệch](../../scripts/extension/branch_r.py) dùng cửa sổ 10 giây ở giữa bản và có xử lý riêng khi năng lượng quá thấp. Không thể suy ra độ trễ khi phát trực tiếp hoặc kết luận người nghe có nhận thấy mối nối từ các con số này.

### T10.4 · Bổ sung các bảng đối chứng vào bản thảo

**Cả hai bản sao đã có bảng xuất X1–X4, phân rã C3d và bốn mức M1 cạnh EnvA0.** [Bản tiếng Việt](drafts/Report-v5.md) và [bản TeX](drafts/SC203_Week05_Music_Restoration.tex) lấy trực tiếp các ước lượng và CI đã có từ r04 và r05. Mốc X1 sau cân RMS cho bright 0,06357. Từ X2 sau kẹp biên đến X4, chỉ số này xấp xỉ 0,06282. [Bảng gốc](../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json). Tất cả các điểm này vượt ngưỡng 0,05. Chưa thêm kết quả đa seed, C5 hoặc bài dài khi chưa có số đầy đủ.

### T6.1 · Đủ đầu ra PCM24 cho cả hai lần lặp

**Lượt lặp cuối đã xuất đủ 560 clip trên 80 nguồn Val.** [Bản kê 20261203](../../artifacts/10_extension/v5/post_c3b/r05/seedeval12/seeds_manifest.json) có đủ SHA từng đầu ra, thời gian 1.232,58 giây và đỉnh cấp phát 757.650.432 byte trên GPU. [Lượt chấm CPU](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_2_package.json) dùng đúng bản kê này. Chưa có CI95, kết luận về biên PQ −0,05 hoặc hard gate cho các seed lặp trước khi tổng hợp cả ba.

### T6.1 · Đủ hai bộ điểm lặp

**Hai seed lặp đã chấm đủ 560 clip mỗi seed trên cùng 80 nguồn Val.** Lượt [20261203](../../artifacts/10_extension/v5/post_c3b/r05/seedeval2/receipt.json) mất 3.474,83 giây, lượt [20261202](../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json) mất 3.642,42 giây trên CPU. Đây là chi phí chấm, không dùng để so tốc độ suy luận. Biên nhận xác minh đầu ra của từng seed. Các hiệu và CI95 được tính ở bước gộp.

## T6.1 · Độ ổn định của M0 qua ba lần huấn luyện

**Cả ba seed đều trượt clip và bright. Seed 20261202 còn trượt airy.** Giữ 20261201 theo [giao thức đã đăng ký](../../artifacts/10_extension/v5/post_c3b/r05/protocol_seed_execution.json). Ba lượt dùng chung radar, lịch v3, split, cách chấm và xuất PCM24. Epoch được chọn lần lượt là 20, 19 và 20. Số clip là 560 trên 80 nguồn lặp lại ở từng lượt.

| 80 nguồn, 560 clip | PQ | SSIM | KL×1000 | FAD |
| --- | ---: | ---: | ---: | ---: |
| A0 | 7,64685 | 0,59811 | 0,84368 | 0,13276 |
| 20261201 | 7,60109 | 0,78908 | 0,75479 | 0,07887 |
| 20261202 | 7,59850 | 0,78989 | 0,75759 | 0,07832 |
| 20261203 | 7,59783 | 0,78856 | 0,76221 | 0,07897 |
| Trung bình ba seed | 7,59914 | 0,78918 | 0,75820 | 0,07872 |
| Độ lệch chuẩn mẫu | 0,00172 | 0,00067 | 0,00375 | 0,00035 |

[Điểm từng seed và độ lệch chuẩn mẫu](../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv). Độ lệch chuẩn mẫu dùng ba giá trị của V5, mỗi lượt có cùng trọng số. A0 chỉ là mốc. FAD của mỗi hệ dùng toàn bộ embedding của hệ và tập sạch. Trung bình qua seed là trung bình ba FAD riêng. Không ghép các lần huấn luyện thành một hệ mới.

| Seed | ΔPQ so A0 [CI95] | Biên −0,05 | Guard trượt | Hard gate |
| --- | ---: | ---: | ---: | ---: |
| 20261201 | −0,04576 [−0,08143, −0,01634] | Đạt | bright, clip | Trượt |
| 20261202 | −0,04835 [−0,08394, −0,01874] | Đạt | airy, bright, clip | Trượt |
| 20261203 | −0,04902 [−0,08481, −0,01976] | Đạt | bright, clip | Trượt |

[Hiệu ghép theo nguồn](../../artifacts/10_extension/v5/post_c3b/r05/seeds_contrasts.csv). Mỗi CI95 dùng 10.000 lượt ghép theo nguồn, seed 42. Biên PQ áp cho điểm ước lượng. Hard gate gồm SSIM, KL và toàn bộ guard đủ mẫu. Khoảng tin cậy theo nguồn mô tả biến thiên trên tập bản nhạc, khác với độ lệch chuẩn do huấn luyện.

| So A0 [CI95] | ΔSSIM | ΔKL×1000 | ΔFAD | Tâm jackknife ΔFAD nếu dùng |
| --- | ---: | ---: | ---: | ---: |
| 20261201 | +0,19097 [0,17747, 0,20438] | −0,08889 [−0,11585, −0,06218] | −0,05389 [−0,05068, −0,02804] | −0,03936 |
| 20261202 | +0,19178 [0,17824, 0,20534] | −0,08610 [−0,11295, −0,05860] | −0,05443 [−0,05101, −0,02846] | −0,03974 |
| 20261203 | +0,19044 [0,17690, 0,20389] | −0,08147 [−0,10933, −0,05450] | −0,05378 [−0,05075, −0,02807] | −0,03941 |

Với FAD, CI95 jackknife 20 nhóm theo W2 dùng tâm hiệu chỉnh ở cột cuối. Hiệu điểm FAD gộp có thể nằm ngoài CI này. Bảng chi tiết giữ riêng hai giá trị.

| ΔPQ so A0 [CI95] | Có reverb, 79 nguồn / 214 clip | Không reverb, 80 nguồn / 346 clip |
| --- | ---: | ---: |
| 20261201 | −0,11263 [−0,15374, −0,07997] | −0,00441 [−0,05296, 0,03390] |
| 20261202 | −0,11626 [−0,15777, −0,08323] | −0,00635 [−0,05462, 0,03190] |
| 20261203 | −0,11397 [−0,15402, −0,08197] | −0,00885 [−0,05803, 0,02916] |

Cả ba khoảng của nhóm có reverb nằm dưới −0,05. Cả ba khoảng của nhóm không có reverb chứa 0. Hai nhóm có chung một số nguồn nên không suy ra kiểm định tương tác từ các khoảng riêng.

| Seed | Clip [CI95] | Bright [CI95] | ΔPQ so 20261201 [CI95] |
| --- | ---: | ---: | ---: |
| 20261201 | +0,08409 [−0,04607, 0,09920] | +0,06282 [−0,01358, 0,18331] | Mốc |
| 20261202 | +0,58826 [−0,04468, 0,66916] | +0,06079 [−0,02162, 0,18270] | −0,00259 [−0,00456, −0,00075] |
| 20261203 | +0,34887 [−0,04504, 0,39836] | +0,05875 [−0,03219, 0,19701] | −0,00326 [−0,00554, −0,00132] |

[Guard và độ nhạy](../../artifacts/10_extension/v5/post_c3b/r05/seeds_guards.csv). Clip có 96 clip từ 63 nguồn và bright có 30 clip từ 28 nguồn. Bảng dùng đủ nguồn, không loại ngoại lai. PQ trung bình ít thay đổi giữa các lần huấn luyện. Mức vượt ngưỡng của clip dao động mạnh, từ +0,08409 đến +0,58826. [Báo cáo gộp](../../artifacts/10_extension/v5/post_c3b/r05/seedeval3/result.json).

### Độ nhạy giữa các lần lặp

Ở cả ba lượt, 1458848 là nguồn duy nhất trong 63 nguồn khiến kết luận về clip đổi khi bỏ riêng. Sau phép bỏ thử này, clip lần lượt là −0,03189, −0,03035 và −0,03053. Với bright, mỗi lượt có 3 trong 28 phép bỏ nguồn đổi kết luận, gồm 1466090 và 1806770 ở cả ba lượt. Airy của seed 20261202 là +0,06549 [−0,01513, 0,15315] trên 27 clip thuộc 26 nguồn. Bỏ riêng 1234846 hoặc 632410 làm airy về +0,03648 hoặc +0,03319. Đây là phân tích độ nhạy, không thay đổi mẫu chính. Không kết luận toàn bộ khác biệt giữa các seed bắt nguồn từ một tệp.

## T10.1 · Suy hao ngoài phạm vi phát triển

**Trên C5, M0 tăng SSIM và giảm FAD so với A0, nhưng PQ giảm ở cả ba nhóm theo ước lượng điểm.** Trên 50 bản, ΔPQ là −0,26287 [−0,33967, −0,18856], thấp hơn biên tham chiếu −0,05. Mức giảm lớn nhất nằm ở nhóm clipping. Khoảng tin cậy của ΔPQ trên nhóm EQ dải cao chứa 0. Đây là kiểm tra mô tả theo [giao thức C5](../../artifacts/10_extension/v5/post_c3b/r05/protocol_C5_report.json). Không áp hard gate để chọn lại ứng viên.

C5 dùng 50 bản piano khác 60 bản xác nhận, mỗi nguồn một đoạn. Có 17 đáp ứng phòng Detmold riêng, 17 bản được chuẩn hóa đỉnh rồi nhân 7 và kẹp biên, 16 bản được giảm 18 dB bằng bộ lọc high shelf ở 6 kHz. Nhóm clipping ở đây được tạo theo một điều kiện thử, khác với guard clip trên Val. Các nhóm dùng bản nhạc khác nhau nên không thể quy toàn bộ chênh lệch giữa chúng cho một tham số.

| 50 nguồn, 50 clip | PQ | SSIM | KL×1000 | FAD |
| --- | ---: | ---: | ---: | ---: |
| Đầu vào | 6,49658 | 0,76181 | 1,06472 | 0,14031 |
| A0 | 7,45861 | 0,72360 | 1,02942 | 0,23102 |
| Base-CTF | 6,89381 | 0,82064 | 1,48766 | 0,15934 |
| M0 | 7,19574 | 0,82550 | 1,14302 | 0,14106 |

[Bảng hệ và nhóm](../../artifacts/10_extension/v5/post_c3b/r05/c5_systems.csv). Mỗi FAD được tính trên embedding gộp trong cùng nhóm. Điểm FAD của M0 sát với đầu vào, dù thấp hơn A0. ΔKL×1000 của M0 so A0 là +0,11360 [−0,02424, 0,26080].

| Hiệu [CI95] | ΔPQ | ΔSSIM | ΔFAD |
| --- | ---: | ---: | ---: |
| M0 − A0 | −0,26287 [−0,33967, −0,18856] | +0,10190 [0,08496, 0,12114] | −0,08996 [−0,12093, −0,05221] |
| M0 − Base-CTF | +0,30193 [0,20466, 0,43613] | +0,00486 [−0,00180, 0,01109] | −0,01829 [−0,04472, 0,00288] |
| Base-CTF − A0 | −0,56480 [−0,72879, −0,42868] | +0,09704 [0,07787, 0,11831] | −0,07167 [−0,11092, −0,02091] |

[Hiệu ghép và CI95](../../artifacts/10_extension/v5/post_c3b/r05/c5_contrasts.csv). Với Base-CTF làm mốc, M0 có PQ cao hơn. Hai khoảng của ΔSSIM và ΔFAD so Base-CTF đều chứa 0. Tất cả hiệu FAD dùng CI95 BCa, 10.000 lượt ghép theo nguồn với seed 42. Không phải dùng jackknife ở C5.

| M0 − A0 | Nguồn/clip | ΔPQ [CI95] | ΔSSIM [CI95] | ΔFAD [CI95] |
| --- | ---: | ---: | ---: | ---: |
| Tất cả | 50 | −0,26287 [−0,33967, −0,18856] | +0,10190 [0,08496, 0,12114] | −0,08996 [−0,12093, −0,05221] |
| Đáp ứng phòng | 17 | −0,22307 [−0,32841, −0,11951] | +0,06511 [0,05305, 0,07810] | −0,12388 [−0,15988, −0,06996] |
| Clipping | 17 | −0,45257 [−0,58730, −0,37549] | +0,06295 [0,04518, 0,09008] | +0,03167 [−0,02785, 0,09716] |
| EQ dải cao | 16 | −0,10359 [−0,22600, 0,01978] | +0,18238 [0,16887, 0,20004] | −0,16686 [−0,19573, −0,13970] |

### Mức dùng A0 và triệt pha

| M0 | u_eff trung bình [CI95] | P10 / P50 / P90 của u_eff | Tỷ lệ u=0 | Tỷ lệ u=1 | Tỷ lệ biên độ trộn pha < 0,2 [CI95] |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tất cả | 0,4059 [0,3477, 0,4670] | 0,1359 / 0,4003 / 0,7118 | 0,3304 | 0,1320 | 0,01154 [0,00977, 0,01351] |
| Đáp ứng phòng | 0,5016 [0,4357, 0,5913] | 0,3167 / 0,5009 / 0,6879 | 0,2430 | 0,2198 | 0,00963 [0,00780, 0,01265] |
| Clipping | 0,4945 [0,3878, 0,5899] | 0,2343 / 0,5615 / 0,7338 | 0,1989 | 0,1258 | 0,01634 [0,01253, 0,02009] |
| EQ dải cao | 0,2102 [0,1641, 0,2757] | 0,1168 / 0,1736 / 0,3585 | 0,5631 | 0,0452 | 0,00848 [0,00663, 0,01062] |

[Phân bố theo bản thu](../../artifacts/10_extension/v5/post_c3b/r05/c5_diagnostics.csv). Mỗi ô thời gian và tần số có độ lớn của vector trộn pha dưới 0,2 được tính vào cột cuối. Giá trị là tỷ lệ, 0,01154 tương ứng khoảng 1,15%. Tỷ lệ u=0 và u=1 là trung bình của các tỷ lệ trong từng bản. Các phân vị mô tả phân bố của u_eff trung bình giữa các bản. Phép đếm bao gồm phần chồng lấn và đệm. Không suy ra tỷ lệ người nghe nhận thấy lỗi. Các hệ còn lại không chứa bộ trộn pha và radar này.

[Biên nhận GPU](../../artifacts/10_extension/v5/post_c3b/r05/c5/result.json) · [Kết quả ghép theo nguồn](../../artifacts/10_extension/v5/post_c3b/r05/c5/paired.json). Giữ seed gốc 20261201. Không dùng C5 để điều chỉnh kết luận T6.2.

## T10.3 · Tốc độ, độ lệch và mối nối

**Trên 10 bản piano đầy đủ, A0 và M0 mất trung bình 0,3891 giây xử lý cho một giây nhạc trên Tesla T4.** RTF của cả quy trình là 0,3891 [0,3830, 0,3986]. Riêng phần V5 kèm đọc và ghi là 0,0707 [0,0697, 0,0734]. Tính lại tỷ số tổng thời gian trên tổng thời lượng trong từng lượt lấy mẫu theo bài. Con số này mô tả xử lý cả bài, không cho biết độ trễ phát trực tiếp.

Mười bài này nằm trong 60 nguồn MAESTRO đã xác nhận. Theo [giao thức](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long.json), mỗi bài được lọc thông thấp 4 kHz, A0 dùng prompt chung, V5 dùng cấu hình nghiên cứu đã chọn. Không thêm nguồn mới hoặc dùng kết quả này để chấm lại T6.2.

| Mã bản thu | Độ dài (s) | A0 (s) | V5 tính (s) | Tổng (s) | RTF | Đỉnh CUDA (byte) | Lệch A0 (mẫu) | Lệch M0 (mẫu) | u_eff |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| d599b868ece093b3 | 366,19 | 118,70 | 23,57 | 146,52 | 0,4001 | 8209594880 | -1 | -2 | 0,0044 |
| 02c791950620fe65 | 219,34 | 68,85 | 12,83 | 84,17 | 0,3838 | 8210045440 | -1 | -1 | 0,0928 |
| ea17e3d9c6e512ee | 128,30 | 43,98 | 7,80 | 53,37 | 0,4160 | 8207976960 | -1 | -1 | 0,0147 |
| 2cd2ae8d9ce6c1d8 | 377,68 | 116,95 | 21,77 | 143,07 | 0,3788 | 8210934272 | 2 | -2 | 0,0551 |
| 116cb3e9d5d0332f | 419,58 | 130,63 | 24,06 | 159,60 | 0,3804 | 8210569728 | -4 | -3 | 0,0183 |
| 711f01dd59729108 | 152,02 | 50,64 | 9,08 | 61,48 | 0,4044 | 8211634688 | 2 | -3 | 0,0298 |
| 68bddbf762edce41 | 131,83 | 43,21 | 7,77 | 52,53 | 0,3984 | 8210893312 | -1 | -1 | 0,0861 |
| c69b796256e42fdb | 399,08 | 123,28 | 23,01 | 150,86 | 0,3780 | 8209938944 | 2 | -1 | 0,0176 |
| 5eca2f2791382475 | 475,33 | 149,00 | 27,75 | 182,25 | 0,3834 | 8210034176 | -2 | -3 | 0,0054 |
| 4923eda546b24ba1 | 124,70 | 44,42 | 7,51 | 53,38 | 0,4281 | 8211667456 | 2 | -1 | 0,0219 |

[Thời gian và độ lệch từng bản](../../artifacts/10_extension/v5/post_c3b/r05/long_timing.csv). Mã bản thu bỏ tiền tố maestro_. Cột V5 tính gồm căn chỉnh và suy luận. Tổng thời gian có thêm ghi, đọc PCM16 và PCM24. Không bỏ bài đầu. Thời gian nạp mô hình, tạo đầu vào và đo chẩn đoán sau xuất nằm ngoài phép đo. Đỉnh CUDA lớn nhất là 8.211.667.456 byte bộ nhớ được cấp phát khi giữ cả hai mô hình. Đây là số đo bộ nhớ đang dùng, khác với số byte dự trữ của bộ cấp phát.

Độ lệch M0 so với đầu vào từ −3 đến −1 mẫu, A0 từ −4 đến +2 mẫu. Dấu âm nghĩa là tín hiệu ra sớm hơn theo phép căn tương quan, dấu dương là trễ hơn. Tất cả đều nằm trong giới hạn tìm kiếm ±512 mẫu. [Phụ lục thời gian](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_timing.json) nêu cách tách thời gian xử lý khỏi phép đo tín hiệu.

Giá trị u_eff trung bình theo bản là 0,03462 [0,01908, 0,05784]. Trung bình độ rộng P90 trừ P10 giữa các đoạn của từng bản là 0,09206 [0,05623, 0,13098]. Các đoạn có phần chồng lấn và vùng đệm. Không gán nhãn verse hay chorus và không diễn giải các số đo này thành khác biệt giữa các phần nhạc.

### Mối nối trên lưới 4 giây của M0 và 20 giây của A0

| Lưới | Chỉ số | Phân vị | Đầu vào | A0 | M0 | M0 − A0 [CI95] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4s | Năng lượng (dB) | P50 | +0,00933 | −0,07781 | −0,01192 | +0,06589 [−0,00100, 0,16861] |
| 4s | Năng lượng (dB) | P95 | +0,76973 | +0,47679 | +0,71818 | +0,24139 [−0,03559, 0,54166] |
| 4s | Khoảng cách pha | P50 | +0,00223 | −0,01071 | +0,01023 | +0,02094 [−0,00009, 0,05473] |
| 4s | Khoảng cách pha | P95 | −0,01089 | +0,00445 | −0,00054 | −0,00500 [−0,02747, 0,02658] |
| 20s | Năng lượng (dB) | P50 | −0,09185 | −0,07282 | −0,09302 | −0,02020 [−0,14161, 0,08550] |
| 20s | Năng lượng (dB) | P95 | +0,60856 | +0,48289 | +0,82187 | +0,33898 [−0,06435, 0,83489] |
| 20s | Khoảng cách pha | P50 | −0,02930 | −0,03397 | −0,01343 | +0,02054 [−0,04506, 0,10478] |
| 20s | Khoảng cách pha | P95 | −0,16603 | −0,19460 | −0,14381 | +0,05078 [−0,05802, 0,14971] |

[Kết quả ghép theo bản](../../artifacts/10_extension/v5/post_c3b/r05/long_seams.csv). Mỗi giá trị ở ba cột tín hiệu là phân vị tại điểm nối trừ phân vị ở các cửa sổ cách đó 250 ms, rồi lấy trung bình với trọng số mỗi bài bằng nhau. Năng lượng dùng độ chênh tuyệt đối dB giữa hai cửa sổ 1.024 mẫu. Khoảng cách pha dùng một trừ cosin pha có trọng số theo tích biên độ. Không có cửa sổ pha bị thiếu. Giá trị âm biểu thị chỉ số tại mối nối thấp hơn vùng đối chiếu.

Cả tám CI95 của hiệu M0 trừ A0 đều chứa 0. Ở P95 năng lượng, ước lượng điểm dương trên cả hai lưới, nhưng chưa đủ để kết luận M0 làm tăng gián đoạn. Phân tích mô tả dùng 10.000 lượt ghép theo bản với seed 42, không hiệu chỉnh đa so sánh. Không suy ra tương đương hai hệ và không kết luận người nghe có phát hiện mối nối. PQ và hard gate không áp dụng cho phép đo này.

[Số đo từng bản và từng đoạn](../../artifacts/10_extension/v5/post_c3b/r05/long/result.json) · [Báo cáo ghép](../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) · [Quy tắc báo cáo](../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_report.json).

## Kết luận và bàn giao

**Giữ M0-PCM24 làm cấu hình nghiên cứu duy nhất. Không có cấu hình đủ điều kiện triển khai qua C4.** Dùng c4_v3_learned epoch 20, γ=1 ở suy luận, F111, κ=0 và seed 20261201. [Cấu hình, mã và SHA](CONFIG_CANDIDATE.md) · [Bàn giao một trang](HANDOFF_FOR_THAO_ANH_V37.md) · [Cách kiểm tra từ Git](REPRODUCE.md).

| Phần | Kết quả có thể sử dụng |
|---|---|
| T0, T1, T7, T8 | [Đối chiếu dữ liệu và thí nghiệm cũ](RECONCILE.md), đối chứng gate, B6 và sáu ghi chép có nguồn. |
| T2–T5 | [A1, EnvA0, M1–M3 và codec](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) không đưa ra cấu hình qua mọi ngưỡng. [Prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blind_result.json) thêm cảnh báo. Không mở nhánh học tiếp. |
| T6.1 | [Ba seed](../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv) có độ lệch chuẩn mẫu của PQ là 0,00172. Cả ba đều trượt clip và bright. |
| T6.2, T9 | [Lượt xác nhận duy nhất](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) trượt PQ và punch. Không mở Official Test hoặc Locked Confirm. Đã dừng trước bước kiểm parity notebook và dry run. Không tạo tệp khóa C4. |
| T6.3, T10.2 | [MedleyDB](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) đủ 16 clip từ hai bài. [Ba bản phối đầy đủ còn thiếu](BLOCKED_FOR_BAO.md). |
| T6.4, T10.5 | [Gói nghe mù](LISTENING_PACK.md) đã kiểm, 40 câu và 240 WAV riêng tư. Chưa phân phối, chưa có kết quả nghe. |
| T10.1, T10.3, T10.4 | [C5](../../artifacts/10_extension/v5/post_c3b/r05/c5/paired.json) và [bài dài](../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) hoàn tất. Cập nhật [bản sao tiếng Việt](drafts/Report-v5.md) và [bản sao TeX](drafts/SC203_Week05_Music_Restoration.tex). |

Chưa có cấu hình V5 nào vượt qua cả hai phép kiểm. Nếu phát triển tiếp, cần đăng ký một vòng mới với tập xác nhận chưa dùng. Không dùng lại kết quả MAESTRO để chọn tham số hoặc bỏ ngoại lai.

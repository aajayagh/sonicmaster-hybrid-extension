# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. Khi parity đạt, chạy W4 trên đủ 280 clip bằng hai bundle private dev280-inputs và dev280-a0 của maitvng, xác minh lại manifest ở worker. Chấm lại tất cả arm.
3. Khi tái lập γ=1 trên Dev, dùng arm đó cho MedleyDB. Hai bài Sample đã chuẩn bị trong maitvng/sc203-v36-medley-stage-r1, không tạo lại.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Khi parity R1 COMPLETE, chạy scripts/v36/record_parity.py để đối chiếu 10 ID với dữ liệu gốc. Nếu đạt, scripts/v36/pack_evaluation.py w4 --shard 0 và --shard 1 tạo hai package. Gửi từng package bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

Khi stage hoàn tất, dùng `scripts/v36/verify_val_stage.py 1 --version 2` cho shard 1 và `scripts/v36/verify_val_stage.py 3 --version 3` cho shard 3. S0, s2, s4 đã có ready_sN.json. Shard 3 R3 dùng 47 FLAC của R2. Nếu R3 báo lỗi, đọc log và `val_s3/v36_val_hf_partial.json` nếu có để xác định các ID còn thiếu.

B2 có hai job riêng cùng chủ maitvng, sc203-v36-gamma-dev-s0-r1 và sc203-v36-gamma-dev-s1-r1. Khi chúng COMPLETE, chạy gamma_recheck.py --aggregate trên Kaggle CPU với hai kernel nguồn, sau đó lấy gamma_gate.json và gamma_dev_scores.csv. Chỉ khi cả hai metric đạt mới truyền --gamma-proof cho Medley. W4 chấm đúng năm arm đã đăng ký và không chạy lại B2.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

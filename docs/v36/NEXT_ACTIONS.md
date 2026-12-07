# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. Khi parity đạt, chạy W4 trên đủ 280 clip bằng hai bundle private dev280-inputs và dev280-a0 của maitvng, xác minh lại manifest ở worker. Chấm lại tất cả arm.
3. Khi tái lập γ=1 trên Dev, dùng arm đó cho MedleyDB. Hai bài Sample đã chuẩn bị trong maitvng/sc203-v36-medley-stage-r1, không tạo lại.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Khi parity R1 COMPLETE, chạy scripts/v36/record_parity.py để đối chiếu 10 ID với dữ liệu gốc. Nếu đạt, scripts/v36/pack_evaluation.py w4 --shard 0 và --shard 1 tạo hai package. Gửi từng package bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

Đầu vào val s1 và s3 cần scripts/v36/verify_val_stage.py N --version 2. S0, s2, s4 đã có ready_sN.json. Phiên sau đọc dữ liệu Kaggle mới nhất và các receipt trước khi gửi tiếp.

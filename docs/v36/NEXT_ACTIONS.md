# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. Khi parity đạt, chạy W4 trên đủ 280 clip bằng hai bundle private dev280-inputs và dev280-a0 của maitvng, xác minh lại manifest ở worker. Chấm lại tất cả arm.
3. Khi tái lập γ=1 trên Dev, dùng arm đó cho MedleyDB. Hai bài Sample đã chuẩn bị trong maitvng/sc203-v36-medley-stage-r1, không tạo lại.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

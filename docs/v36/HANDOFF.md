# Tiếp tục V36

Nhánh làm việc là bao/v5-blindprompt-ext-valgen trong clone sc203-hybrid-v36. Môi trường SDK trên Mac ở .git/v36-runtime. Gọi scripts/v36/job_result.py với slug và tên tệp cần lấy, một lần cho mỗi lần đối soát. Biên nhận nằm dưới .git/v36-jobs và trên Kaggle.

Danh sách 280 ID khóa bằng hash manifest gốc. Các tệp WAV gốc riêng của những ID ấy đã được xác thực trong .git/v36-transfer. CPU val-audit-r2 và medley-stage-r1 đã hoàn tất. Trước khi dùng GPU, xem STATE, NEXT_ACTIONS, DECISIONS và LEASE, kiểm STOP và dung lượng đĩa.

W4 dùng các dataset private `maitvng/sc203-v36-dev280-inputs`, `maitvng/sc203-v36-dev280-a0`; hai dataset parity10 cùng tài khoản chỉ chứa 10 ID. Mỗi bộ chấm lấy trọng số từ `maitvng/sc203-v36-scorer-assets-r1`. Hash đã kiểm và chênh lệch PQ trên WAV lưu trữ nằm trong REPORT_V36.

Khi phục hồi, đọc biên nhận của từng ref trong LEASE.md qua API. Bản gốc trên GitHub là nhánh đã đăng ký. Các script val_parquet_stage và val_native_inputs tạo hai phần đầu vào rời nhau theo ID. val_infer, val_delivery và val_verify lần lượt sinh FLAC, bàn giao và kiểm lại trên Kaggle. Chỉ bật prompt chung sau khi có receipt đủ 3.500 FLAC cho bản gốc.

Để khóa cổng GPU, dùng record_parity.py sau khi job kết thúc. pack_evaluation.py tạo package W4, scorer, summary, Medley, val và kiểm dataset. Dùng report_scores.py để dựng bảng báo cáo từ summary đã tải, giữ CI, ngưỡng PQ và nhãn cảnh báo. Tệp sẵn sàng của mỗi shard val là artifacts/v36/val/ready_sN.json, gồm ref/version thực tế của stage. Hai stage s1/s3 R2 đọc lại từ byte cuối đã nhận và giữ toàn bộ FLAC R1 đã hoàn tất.

Ba shard 0, 2, 4 có receipt đủ 700 input mỗi shard. S1 R2 kế thừa 7 FLAC từ R1. S3 R2 dừng ở HTTP 504 sau khi xuất 47 FLAC, gồm cả 14 tệp R1. S3 R3 dùng bộ private `doanemily/sc203-v36-preserved-s3-r2`. Dùng đúng phiên bản trong NEXT_ACTIONS để ghi ready_sN.json.

CPU check của v3 đạt 0 max abs cho một chunk. A0-load xác nhận hash đúng ba bộ tensor. Parity A0 trên waveform vẫn phụ thuộc receipt GPU 10 clip. Hai CPU gamma-dev-s0/s1 dùng A0_gt gốc. Khi cả hai xong, gửi package `sc203-v36-gamma-gate-r1` đã chuẩn bị để gộp 280 clip.

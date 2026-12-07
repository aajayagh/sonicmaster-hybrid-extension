# Tiếp tục V36

Nhánh làm việc là bao/v5-blindprompt-ext-valgen trong clone sc203-hybrid-v36. Môi trường SDK trên Mac ở .git/v36-runtime. Gọi scripts/v36/job_result.py với slug và tên tệp cần lấy, một lần cho mỗi lần đối soát. Biên nhận nằm dưới .git/v36-jobs và trên Kaggle.

Danh sách 280 ID khóa bằng hash manifest gốc. Các tệp WAV gốc riêng của những ID ấy đã được xác thực trong .git/v36-transfer. CPU val-audit-r2 và medley-stage-r1 đã hoàn tất. Trước khi dùng GPU, xem STATE, NEXT_ACTIONS, DECISIONS và LEASE, kiểm STOP và dung lượng đĩa.

W4 dùng các dataset private `maitvng/sc203-v36-dev280-inputs`, `maitvng/sc203-v36-dev280-a0`; hai dataset parity10 cùng tài khoản chỉ chứa 10 ID. Mỗi bộ chấm lấy trọng số từ `maitvng/sc203-v36-scorer-assets-r1`. Hash đã kiểm và chênh lệch PQ trên WAV lưu trữ nằm trong REPORT_V36.

Khi phục hồi, đọc biên nhận của từng ref trong LEASE.md qua API. Bản gốc trên GitHub là nhánh đã đăng ký. Các script val_parquet_stage và val_native_inputs tạo hai phần đầu vào rời nhau theo ID. val_infer, val_delivery và val_verify lần lượt sinh FLAC, bàn giao và kiểm lại trên Kaggle. Chỉ bật prompt chung sau khi có receipt đủ 3.500 FLAC cho bản gốc.

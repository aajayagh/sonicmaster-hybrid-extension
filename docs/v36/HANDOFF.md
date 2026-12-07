# Tiếp tục V36

Nhánh làm việc là bao/v5-blindprompt-ext-valgen trong clone sc203-hybrid-v36. Môi trường SDK trên Mac ở .git/v36-runtime. Gọi scripts/v36/job_result.py với slug và tên tệp cần lấy, một lần cho mỗi lần đối soát. Biên nhận nằm dưới .git/v36-jobs và trên Kaggle.

Danh sách 280 ID khóa bằng hash manifest gốc. Các tệp WAV gốc riêng của những ID ấy đã được xác thực trong .git/v36-transfer. CPU val-audit-r2 và medley-stage-r1 đã hoàn tất. Trước khi dùng GPU, xem STATE, NEXT_ACTIONS, DECISIONS và LEASE, kiểm STOP và dung lượng đĩa.

W4 dùng các dataset private `maitvng/sc203-v36-dev280-inputs`, `maitvng/sc203-v36-dev280-a0`; hai dataset parity10 cùng tài khoản chỉ chứa 10 ID. Mỗi bộ chấm lấy trọng số từ `maitvng/sc203-v36-scorer-assets-r1`. Hash đã kiểm và chênh lệch PQ trên WAV lưu trữ nằm trong REPORT_V36.

Khi phục hồi, đọc biên nhận của từng ref trong LEASE.md qua API. Bản gốc trên GitHub là nhánh đã đăng ký. Các script val_parquet_stage và val_native_inputs tạo hai phần đầu vào rời nhau theo ID. val_infer, val_delivery và val_verify lần lượt sinh FLAC, bàn giao và kiểm lại trên Kaggle. Chỉ bật prompt chung sau khi có receipt đủ 3.500 FLAC cho bản gốc.

Để xác minh parity, dùng record_parity.py sau khi job kết thúc, thêm --cpu cho receipt CPU. pack_evaluation.py tạo package W4, scorer, summary, Medley, val và kiểm dataset. Dùng report_scores.py để dựng bảng báo cáo từ summary đã tải, giữ CI, ngưỡng PQ và nhãn cảnh báo. Tệp sẵn sàng của mỗi shard val là artifacts/v36/val/ready_sN.json.

Năm shard đã có receipt đủ 700 input mỗi shard. S3 R3 dùng lại 47 FLAC, S1 R3 dùng lại 369 FLAC và lấy bảy ID còn thiếu. `artifacts/v36/val/input_readiness.json` ghi danh mục đã đối soát ở các nguồn private và phiên bản thực tế.

CPU check của v3 đạt 0 max abs cho một chunk. A0-load xác nhận hash đúng ba bộ tensor. γ=1 đã tái lập trên Dev 280. Receipt `artifacts/v36/medley/gamma_gate.json` đã đủ để chạy arm này trên hai bài Sample sau parity A0/v3 của backend tương ứng.

Kaggle CPU đã tái sinh đúng độ dài A0 trên một clip, ΔPQ −0,00001335. Receipt `medley_cpu_result.json` xác nhận backend CPU khi đủ cả mười clip. Cùng receipt có thể dùng cho W4 trên CPU. Cổng GPU dùng `result.json`. Khi đã gửi một panel, theo dõi các shard đã chọn để tránh chạy lặp trên backend khác.

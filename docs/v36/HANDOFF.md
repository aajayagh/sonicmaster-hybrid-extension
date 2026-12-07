# Tiếp tục V36

Nhánh làm việc là bao/v5-blindprompt-ext-valgen trong clone sc203-hybrid-v36. Môi trường SDK trên Mac ở .git/v36-runtime. Gọi scripts/v36/job_result.py với slug và tên tệp cần lấy, một lần cho mỗi lần đối soát. Biên nhận nằm dưới .git/v36-jobs và trên Kaggle.

Danh sách 280 ID khóa bằng hash manifest gốc. Các tệp WAV gốc riêng của những ID ấy đã được xác thực trong .git/v36-transfer. CPU val-audit-r2 và medley-stage-r1 đã hoàn tất. Trước khi dùng GPU, xem STATE, NEXT_ACTIONS, DECISIONS và LEASE, kiểm STOP và dung lượng đĩa.

W4 dùng các dataset private `maitvng/sc203-v36-dev280-inputs`, `maitvng/sc203-v36-dev280-a0`; hai dataset parity10 cùng tài khoản chỉ chứa 10 ID. Mỗi bộ chấm lấy trọng số từ `maitvng/sc203-v36-scorer-assets-r1`. Hash đã kiểm và chênh lệch PQ trên WAV lưu trữ nằm trong REPORT_V36.

Khi phục hồi, đọc biên nhận của từng ref trong LEASE.md qua API. Bản gốc trên GitHub là nhánh đã đăng ký. Các script val_parquet_stage và val_native_inputs tạo hai phần đầu vào rời nhau theo ID. val_infer, val_delivery và val_verify lần lượt sinh FLAC, bàn giao và kiểm lại trên Kaggle. Chỉ bật prompt chung sau khi có receipt đủ 3.500 FLAC cho bản gốc.

Để khóa cổng GPU, dùng record_parity.py sau khi job kết thúc. pack_evaluation.py tạo package W4, scorer, summary, Medley, val và kiểm dataset. Dùng report_scores.py để dựng bảng báo cáo từ summary đã tải, giữ CI, ngưỡng PQ và nhãn cảnh báo. Tệp sẵn sàng của mỗi shard val là artifacts/v36/val/ready_sN.json, gồm ref/version thực tế của stage. Hai stage s1/s3 R2 đọc lại từ byte cuối đã nhận và giữ toàn bộ FLAC R1 đã hoàn tất.

Bốn shard 0, 2, 3, 4 đã có receipt đủ 700 input mỗi shard. S3 R3 hoàn tất sau khi dùng lại 47 FLAC R2. S1 R2 dừng sau 369 trong 376 FLAC Parquet. S1 R3 sẽ xác minh lại các tệp được bảo toàn và tải bảy ID còn thiếu. Dùng đúng phiên bản trong NEXT_ACTIONS để ghi ready_sN.json.

CPU check của v3 đạt 0 max abs cho một chunk. A0-load xác nhận hash đúng ba bộ tensor. Parity chung vẫn phụ thuộc receipt GPU 10 clip. γ=1 đã tái lập trên Dev 280. Receipt `artifacts/v36/medley/gamma_gate.json` đã đủ để chạy arm này trên hai bài Sample sau parity A0/v3.

Kaggle CPU đã tái sinh đúng độ dài A0 trên một clip, ΔPQ −0,00001335. Đường CPU của MedleyDB có receipt parity riêng `medley_cpu_result.json` khi đủ cả 10 clip. Hai shard theo nguồn dùng cùng fp32, checkpoint và scorer. Cổng GPU cho val và đường W4 hiện dùng `result.json`.

# Công việc kế tiếp

1. Đã thu đủ 3.500 FLAC prompt gốc và xác minh SHA trên cả năm shard. Đang tạo dataset private `maitvng/sc203-v36-val-a0-gt`. Khi tiếp tục, đối soát dataset theo đúng ref. Khi trạng thái ready, gửi kiểm đọc lại rồi ghi biên nhận theo hướng dẫn dưới đây.
2. W4 đã hoàn tất. Lượt gộp `maitvng/sc203-v36-dev-summary-r1` đã được đối chiếu với cả hai scorer, 1.400 hàng CSV và các SHA đầu vào. [Kết quả và CI95](../../artifacts/v36/blind_prompt/summary.json) · [Từng clip](../../artifacts/v36/blind_prompt/per_clip.csv)
3. Hai bài MedleyDB đã có kết quả từ `maitvng/sc203-v36-medley-summary-r1`. Bảng theo bài, tổng và tệp 64 hàng đã được đối chiếu. Phần mở rộng 5 bài cần đúng ba đoạn 30 s hoặc bộ dữ liệu nhóm ghi trong BLOCKED_FOR_BAO.md.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Đã kiểm từng dataset private val-native-sN phiên bản 1 cùng đúng stage HF trước khi gửi GPU. Cả năm job đã được Kaggle xác nhận phiên bản 1, private, dùng Tesla T4 và đúng các nguồn đã đăng ký.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Biên nhận GPU ở `artifacts/v36/parity/result.json` đã được đối chiếu đủ 10 ID với WAV A0 gốc. Gửi từng package theo thứ tự ưu tiên bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.


Cả năm shard đã có `ready_sN.json`. S1 R3 lấy xong bảy variant cuối của nguồn 781886. Lệnh `verify_val_stage.py --all` đã đối soát đủ 3.500 tên input ở đúng các nguồn private trên Kaggle. Phiên bản và SHA các receipt nằm trong `artifacts/v36/val/input_readiness.json`.

Đã hoàn tất B2 và phép so ghép với A0_gt. Các receipt, 280 cặp PQ và CI ở `artifacts/v36/medley/`. W4 chấm mới đúng năm arm đã đăng ký.

Đã lưu `artifacts/v36/parity/a0_cpu_waveform.json` của clip đầu. Lượt parity CPU dùng lại WAV đúng SHA của clip này. Worker W4 chỉ chấp nhận receipt của đúng backend đã chọn. Năm shard sinh A0 val vẫn dùng GPU.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

Khi dataset gốc ready, dùng `pack_evaluation.py verify --kind gt`, gửi package qua controller CPU và chạy `val_delivery.py gt record <ref-verify>` sau khi COMPLETE. Lệnh lưu manifest công bố và `gt_dataset_receipt.json` dưới `artifacts/v36/val/`. Sau khi đối chiếu đủ 3.500 FLAC trên dataset private, kiểm quota và lane rồi sinh bản prompt chung nếu GPU rảnh.

Đã đối chiếu `doanemily/sc203-v36-val-mount-s3-r1`. Worker Kaggle CPU mở đúng manifest và chuẩn bị được PCM đầu vào của cả 700 clip shard 3. Kết quả ở `artifacts/v36/val/mount_s3.json`. Năm shard sinh A0 dùng cùng biên nhận parity GPU đã đạt.

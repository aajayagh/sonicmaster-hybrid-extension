# Công việc kế tiếp

1. Đã thu đủ 700 FLAC A0 của mỗi shard 0, 1 và 3. Hai shard cần thu tiếp là 2 (`doanemily`) và 4 (`hoangan269`) trong [danh sách job A0 val prompt gốc](../../artifacts/v36/val/gt_generation_jobs.json). Khi một trong hai shard COMPLETE, chạy `val_delivery.py gt collect <ref> <shard>` trên đúng tài khoản ghi trong danh sách. Lệnh đối chiếu từng input SHA và cấu hình với cổng GPU trước khi nhận 700 FLAC.
2. Suy luận W4 đã COMPLETE trên cả ba shard. [Biên nhận](../../artifacts/v36/blind_prompt/inference.json) khớp 280 ID/40 nguồn và 840 FLAC. Scorer `maitvng/sc203-v36-dev-spectral-r1` đã COMPLETE và đủ 1.400 hàng. [Bản phổ gốc](../../artifacts/v36/blind_prompt/spectral_r1/spectral.json) đã đối chiếu 280 ID và năm arm. Theo dõi `maitvng/sc203-v36-dev-perceptual-cpu-r1`. Khi ref PQ/CLAP COMPLETE, gộp đúng hai ref này theo hướng dẫn dưới đây.
3. Hai bài MedleyDB đã có kết quả từ `maitvng/sc203-v36-medley-summary-r1`. Bảng theo bài, tổng và tệp 64 hàng đã được đối chiếu. Phần mở rộng 5 bài cần đúng ba đoạn 30 s hoặc bộ dữ liệu nhóm ghi trong BLOCKED_FOR_BAO.md.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Đã kiểm từng dataset private val-native-sN phiên bản 1 cùng đúng stage HF trước khi gửi GPU. Cả năm job đã được Kaggle xác nhận phiên bản 1, private, dùng Tesla T4 và đúng các nguồn đã đăng ký.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Biên nhận GPU ở `artifacts/v36/parity/result.json` đã được đối chiếu đủ 10 ID với WAV A0 gốc. Gửi từng package theo thứ tự ưu tiên bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

Khi hai scorer Dev hoàn tất, chạy `pack_evaluation.py summary --panel dev` với đúng hai ref scorer. Sau khi summary COMPLETE, chạy `record_scores.py dev <ref-summary>` để đối chiếu từng hàng với hai scorer, kiểm manifest và SHA, rồi ghi REPORT_V36.md.

Cả năm shard đã có `ready_sN.json`. S1 R3 lấy xong bảy variant cuối của nguồn 781886. Lệnh `verify_val_stage.py --all` đã đối soát đủ 3.500 tên input ở đúng các nguồn private trên Kaggle. Phiên bản và SHA các receipt nằm trong `artifacts/v36/val/input_readiness.json`.

Đã hoàn tất B2 và phép so ghép với A0_gt. Các receipt, 280 cặp PQ và CI ở `artifacts/v36/medley/`. W4 chấm mới đúng năm arm đã đăng ký.

Đã lưu `artifacts/v36/parity/a0_cpu_waveform.json` của clip đầu. Lượt parity CPU dùng lại WAV đúng SHA của clip này. Worker W4 chỉ chấp nhận receipt của đúng backend đã chọn. Năm shard sinh A0 val vẫn dùng GPU.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

Sau khi sinh và thu đủ năm shard A0, `val_delivery.py gt create maitvng` tạo dataset private. Đóng gói `pack_evaluation.py verify --kind gt` lúc dataset ở trạng thái ready, rồi gửi CPU readback. Khi xong, chạy `val_delivery.py gt record <ref-kernel-verify>` để kiểm lại quyền riêng tư, phiên bản và SHA của manifest từ Kaggle. Lệnh ghi `gt_a0_manifest.csv` và `gt_dataset_receipt.json` vào `artifacts/v36/val/`.

Đã đối chiếu `doanemily/sc203-v36-val-mount-s3-r1`. Worker Kaggle CPU mở đúng manifest và chuẩn bị được PCM đầu vào của cả 700 clip shard 3. Kết quả ở `artifacts/v36/val/mount_s3.json`. Năm shard sinh A0 dùng cùng biên nhận parity GPU đã đạt.

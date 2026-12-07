# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. W4 đã gửi một bộ duy nhất trên CPU. Ba ref là `maitvng/sc203-v36-w4-cpu-s0-r1`, `maitvng/sc203-v36-w4-cpu-s1-r1` và `maitvng/sc203-v36-w4-cpu-s2-r1` (98/91/91 clip). Khi đủ ba ref COMPLETE, truyền cùng cả ba qua `--ref` cho hai lệnh `pack_evaluation.py score --panel dev --part spectral` và `pack_evaluation.py score --panel dev --part perceptual --cpu`. Chấm mới đủ năm arm.
3. Hai ref MedleyDB là `maitvng/sc203-v36-medley-cpu-s0-r1` và `maitvng/sc203-v36-medley-cpu-s1-r1`. Khi cả hai COMPLETE, truyền cùng hai ref này cho spectral và perceptual với `--panel medley`, thêm `--cpu` cho perceptual. Mỗi clip có bốn arm. Nếu Medley xong trước W4, có thể chấm ngay khi đủ slot CPU.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Khi parity GPU R1 COMPLETE, chạy scripts/v36/record_parity.py để đối chiếu 10 ID với dữ liệu gốc trước khi sinh val. Gửi từng package theo thứ tự ưu tiên bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

Khi hai scorer của một panel hoàn tất, dùng `pack_evaluation.py summary --panel dev` hoặc `--panel medley` với đúng hai ref scorer. Sau khi summary COMPLETE, lấy `summary.json` và `per_clip.csv` từ thư mục `dev_summary/` hoặc `medley_summary/`. Kiểm rồi đặt vào thư mục artifact của panel và chạy `report_scores.py dev` hoặc `report_scores.py medley`.

Cả năm shard đã có `ready_sN.json`. S1 R3 lấy xong bảy variant cuối của nguồn 781886. Lệnh `verify_val_stage.py --all` đã đối soát đủ 3.500 tên input ở đúng các nguồn private trên Kaggle. Phiên bản và SHA các receipt nằm trong `artifacts/v36/val/input_readiness.json`.

Đã hoàn tất B2 và phép so ghép với A0_gt. Các receipt, 280 cặp PQ và CI ở `artifacts/v36/medley/`. W4 chấm mới đúng năm arm đã đăng ký.

Đã lưu `artifacts/v36/parity/a0_cpu_waveform.json` của clip đầu. Lượt parity CPU dùng lại WAV đúng SHA của clip này. Worker W4 chỉ chấp nhận receipt của đúng backend đã chọn. Năm shard sinh A0 val vẫn dùng GPU.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

Sau khi sinh và thu đủ năm shard A0, `val_delivery.py gt create maitvng` tạo dataset private. Đóng gói `pack_evaluation.py verify --kind gt` lúc dataset ở trạng thái ready, rồi gửi CPU readback. Khi xong, chạy `val_delivery.py gt record <ref-kernel-verify>` để kiểm lại quyền riêng tư, phiên bản và SHA của manifest từ Kaggle. Lệnh ghi `gt_a0_manifest.csv` và `gt_dataset_receipt.json` vào `artifacts/v36/val/`.

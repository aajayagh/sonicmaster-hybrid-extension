# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. Khi parity đạt, chạy W4 trên đủ 280 clip bằng hai bundle private dev280-inputs và dev280-a0 của maitvng, xác minh lại manifest ở worker. Chấm lại tất cả arm.
3. γ=1 đã tái lập trên Dev. Để chạy hai bài Sample trên CPU, cần receipt 10 clip của đúng backend. Sau khi job này COMPLETE, dùng `record_parity.py maitvng/sc203-v36-medley-cpu-parity-r1 --cpu`. Khi đạt, đóng gói `pack_evaluation.py medley --cpu-medley --shard 0` và tương tự cho shard 1. Hai nguồn rời nhau. Chấm spectral trên CPU, chấm perceptual với `--panel medley --part perceptual --cpu-medley`, truyền cả hai ref suy luận đã xong. Nếu job CPU đang chạy Medley, giữ cùng backend cho cả hai nguồn.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Khi parity R1 COMPLETE, chạy scripts/v36/record_parity.py để đối chiếu 10 ID với dữ liệu gốc. Nếu đạt, scripts/v36/pack_evaluation.py w4 --shard 0 và --shard 1 tạo hai package. Gửi từng package bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

S0, s2, s3, s4 đã có ready_sN.json. Đã gửi `maitvng/sc203-v36-val-input-s1-r3` với bộ private `maitvng/sc203-v36-preserved-s1-r2` đã đối soát đủ 369 FLAC. Lúc COMPLETE, dùng `scripts/v36/verify_val_stage.py 1 --version 3`. R3 chỉ cần lấy bảy ID của nguồn 781886.

Hai shard B2 và `maitvng/sc203-v36-gamma-gate-r1` đã hoàn tất. Receipt và CSV 280 hàng ở `artifacts/v36/medley/`. Lấy `gamma_comparison/gamma_vs_a0.json` và `gamma_comparison/gamma_vs_a0.csv` từ `maitvng/sc203-v36-gamma-a0-pq-r1` khi xong để báo ΔPQ mới so với ngưỡng −0,05. W4 chấm năm arm trong giao thức riêng.

Đã lưu `artifacts/v36/parity/a0_cpu_waveform.json` của clip đầu. Lượt parity CPU dùng lại WAV đúng SHA của clip này. Job parity GPU vẫn giữ 10 ID ban đầu cho W4 và val.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

Sau khi sinh và thu đủ năm shard A0, `val_delivery.py gt create maitvng` tạo dataset private. Đóng gói `pack_evaluation.py verify --kind gt` lúc dataset ở trạng thái ready, rồi gửi CPU readback. Khi xong, chạy `val_delivery.py gt record <ref-kernel-verify>` để kiểm lại quyền riêng tư, phiên bản và SHA của manifest từ Kaggle. Lệnh ghi `gt_a0_manifest.csv` và `gt_dataset_receipt.json` vào `artifacts/v36/val/`.

# Công việc kế tiếp

1. Đọc trạng thái chính xác của maitvng/sc203-v36-parity-r1. Lấy parity/infer_receipt.json khi xong và so 10 WAV gốc cùng max abs của chunk v3.
2. Khi có parity đủ 10 clip, chọn đúng backend đã đạt cho toàn bộ W4. Nếu GPU còn xếp hàng và CPU đạt, dùng `pack_evaluation.py w4 --cpu --shard N` cho N = 0, 1, 2 (98, 91, 91 clip). Nếu GPU đạt trước khi gửi W4, dùng hai shard GPU như kế hoạch ban đầu. Đối soát các ref đang chạy trước khi chọn, chỉ gửi một bộ W4. Chấm mới năm arm với cùng backend và cùng các ref suy luận trong từng lượt spectral/perceptual.
3. γ=1 đã tái lập trên Dev. Để chạy hai bài Sample trên CPU, cần receipt 10 clip của đúng backend. Sau khi job này COMPLETE, dùng `record_parity.py maitvng/sc203-v36-medley-cpu-parity-r1 --cpu`. Khi đạt, đóng gói `pack_evaluation.py medley --cpu-medley --shard 0` và tương tự cho shard 1. Hai nguồn rời nhau. Chấm spectral trên CPU, chấm perceptual với `--panel medley --part perceptual --cpu-medley`, truyền cả hai ref suy luận đã xong. Nếu job CPU đang chạy Medley, giữ cùng backend cho cả hai nguồn.
4. Dùng đúng 5 shard trong val_manifest.csv, mỗi shard 100 nguồn. Xác nhận đủ file, frame và PCM trước khi bàn giao dataset private.

Các stage val s0–s1 thuộc maitvng, s2–s3 thuộc doanemily, s4 thuộc hoangan269. Mỗi stage đọc phần input chưa có FLAC riêng. Bản FLAC riêng đã kiểm đủ 1.822 tệp trên Mac. Kiểm dataset private val-native-sN của đúng chủ trước khi gửi GPU. Mỗi job A0 cần đúng một stage HF và một dataset native cùng shard. Tạo lại toàn bộ A0 val từ prompt gốc bằng runner chung.

Các lệnh Mac dùng Python tại .git/v36-runtime/bin/python. Khi parity GPU R1 COMPLETE, chạy scripts/v36/record_parity.py để đối chiếu 10 ID với dữ liệu gốc trước khi sinh val. Gửi từng package theo thứ tự ưu tiên bằng caffeinate -i và scripts/v36/kaggle_control.py. Cùng công cụ pack có các chế độ score, summary, medley, val và verify. Mỗi --ref phải trỏ vào job có receipt thực tế.

Cả năm shard đã có `ready_sN.json`. S1 R3 lấy xong bảy variant cuối của nguồn 781886. Lệnh `verify_val_stage.py --all` đã đối soát đủ 3.500 tên input ở đúng các nguồn private trên Kaggle. Phiên bản và SHA các receipt nằm trong `artifacts/v36/val/input_readiness.json`.

Đã hoàn tất B2 và phép so ghép với A0_gt. Các receipt, 280 cặp PQ và CI ở `artifacts/v36/medley/`. W4 chấm mới đúng năm arm đã đăng ký.

Đã lưu `artifacts/v36/parity/a0_cpu_waveform.json` của clip đầu. Lượt parity CPU dùng lại WAV đúng SHA của clip này. Worker W4 chỉ chấp nhận receipt của đúng backend đã chọn. Năm shard sinh A0 val vẫn dùng GPU.

Đã lưu phép kiểm scorer phổ ở `artifacts/v36/parity/spectral_check/`. W4 dùng cùng đường chấm phổ này cho năm arm.

Sau khi sinh và thu đủ năm shard A0, `val_delivery.py gt create maitvng` tạo dataset private. Đóng gói `pack_evaluation.py verify --kind gt` lúc dataset ở trạng thái ready, rồi gửi CPU readback. Khi xong, chạy `val_delivery.py gt record <ref-kernel-verify>` để kiểm lại quyền riêng tư, phiên bản và SHA của manifest từ Kaggle. Lệnh ghi `gt_a0_manifest.csv` và `gt_dataset_receipt.json` vào `artifacts/v36/val/`.

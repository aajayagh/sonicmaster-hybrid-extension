# Bàn giao vận hành V36

Cả hai bộ A0 val private v1 đã qua lượt đọc lại 3.500 FLAC và phép kiểm quyền Reader bằng tài khoản `aajayagh`. Manifest của bộ gốc và bộ prompt chung ghép đủ 3.500 ID trên 500 nguồn. W4 và phép tái lập γ=1 hoàn tất trên Dev. MedleyDB có kết quả cho 2/5 bài, còn thiếu đúng ba đoạn trong hồ sơ nguồn. [Bàn giao cho Thảo Anh](HANDOFF_FOR_THAO_ANH.md) · [Đối chiếu manifest](../../artifacts/v36/val/prompt_input_pairing.json) · [Nguồn MedleyDB còn thiếu](BLOCKED_FOR_BAO.md)

Bản Git của hai manifest giữ nguyên byte do Kaggle trả về. SHA-256 của FLAC, PCM, biên nhận đọc lại và kết quả tải thử bằng tài khoản người nhận nằm dưới `artifacts/v36/val/`. Các FLAC cục bộ nằm dưới `.git/v36-delivery/gt/audio/` và `.git/v36-delivery/blind/audio/`. [Biên nhận gốc](../../artifacts/v36/val/gt_dataset_receipt.json) · [Biên nhận prompt chung](../../artifacts/v36/val/blind_dataset_receipt.json) · [Quyền đọc bản gốc](../../artifacts/v36/val/gt_reader_access.json) · [Quyền đọc bản chung](../../artifacts/v36/val/blind_reader_access.json)

## Nguồn và cách đối chiếu các lượt đã chạy

Nhánh làm việc là bao/v5-blindprompt-ext-valgen trong clone sc203-hybrid-v36. Môi trường SDK trên Mac ở .git/v36-runtime. Gọi scripts/v36/job_result.py với slug và tên tệp cần lấy, một lần cho mỗi lần đối soát. Biên nhận nằm dưới .git/v36-jobs và trên Kaggle.

Danh sách 280 ID khóa bằng hash manifest gốc. Các tệp WAV gốc riêng của những ID ấy đã được xác thực trong .git/v36-transfer. CPU val-audit-r2 và medley-stage-r1 đã hoàn tất. Trước khi dùng GPU, xem STATE, NEXT_ACTIONS, DECISIONS và LEASE, kiểm STOP và dung lượng đĩa.

W4 dùng các dataset private `maitvng/sc203-v36-dev280-inputs`, `maitvng/sc203-v36-dev280-a0`; hai dataset parity10 cùng tài khoản chỉ chứa 10 ID. Mỗi bộ chấm lấy trọng số từ `maitvng/sc203-v36-scorer-assets-r1`. Hash đã kiểm và chênh lệch PQ trên WAV lưu trữ nằm trong REPORT_V36.

Khi phục hồi, đọc biên nhận của từng ref trong LEASE.md qua API. Bản gốc trên GitHub là nhánh đã đăng ký. Các script val_parquet_stage và val_native_inputs tạo hai phần đầu vào rời nhau theo ID. val_infer, val_delivery và val_verify lần lượt sinh FLAC, bàn giao và kiểm lại trên Kaggle. Chỉ bật prompt chung sau khi có receipt đủ 3.500 FLAC cho bản gốc.

Để xác minh parity, dùng record_parity.py sau khi job kết thúc, thêm --cpu cho receipt CPU. pack_evaluation.py tạo package W4, scorer, summary, Medley, val và kiểm dataset. Dùng report_scores.py để dựng bảng báo cáo từ summary đã tải, giữ CI, ngưỡng PQ và nhãn cảnh báo. Tệp sẵn sàng của mỗi shard val là artifacts/v36/val/ready_sN.json.

Năm shard đã có receipt đủ 700 input mỗi shard. S3 R3 dùng lại 47 FLAC, S1 R3 dùng lại 369 FLAC và lấy bảy ID còn thiếu. `artifacts/v36/val/input_readiness.json` ghi danh mục đã đối soát ở các nguồn private và phiên bản thực tế.

CPU check của v3 đạt 0 max abs cho một chunk. A0-load xác nhận hash đúng ba bộ tensor. γ=1 đã tái lập trên Dev 280. Receipt `artifacts/v36/medley/gamma_gate.json` đã đủ để chạy arm này trên hai bài Sample sau parity A0/v3 của backend tương ứng.

Kaggle CPU đã đạt parity trên mười clip. Receipt `medley_cpu_result.json` và phép chẩn đoán `cpu_audio_diagnostics.json` ghi kết quả A0/v3. Ba shard W4 và hai shard MedleyDB đã dùng backend CPU. Các ref của scorer và summary nằm trong LEASE.md và các tệp summary của từng panel. Cổng GPU `result.json` phục vụ năm shard xuất A0 val.

Hai bài MedleyDB Sample đã hoàn tất. `maitvng/sc203-v36-medley-summary-r1` đã được đối chiếu với các scorer spectral và perceptual-cpu R1. Trong `artifacts/v36/medley/`, hai tệp `infer_s0.json`, `infer_s1.json` ghi từng FLAC, `per_clip.csv` chứa 64 hàng mới và `summary.json` chứa bảng tổng, từng bài, CI và provenance. Đọc mục “MedleyDB — Đo ngoài miền” trong REPORT_V36.md. Ba bài extended còn cần đoạn cắt cũ.

Hai package chấm Dev CPU đã chuẩn bị cho cả ba ref W4. `verify_w4.py` xác nhận từng file đầu ra được liệt kê trên Kaggle và từng ID trong receipt trước khi gửi scorer. `record_scores.py` đối chiếu các SHA của shard mà hai scorer thật sự đã dùng. Gói val bảo toàn dấu xuống dòng của manifest khóa.

Sau khi sửa đóng gói val, `doanemily/sc203-v36-val-mount-s3-r1` đã kiểm được đủ 700 clip qua đúng bước chuẩn bị PCM của runner. Kết quả `artifacts/v36/val/mount_s3.json` ghi 0 lượt suy luận A0. GPU R1 đã tái tạo 10/10 WAV A0 trùng byte, chunk v3 có max abs 0. Cả năm job val prompt gốc đã gửi và được đối chiếu đúng ref, mã, chủ tài khoản và nguồn private. [Năm ref và SHA](../../artifacts/v36/val/gt_generation_jobs.json)

Đã thu đủ 3.500 FLAC A0 val prompt gốc của năm shard, mỗi tệp khớp SHA của worker. Biên nhận `gt_download_s0.json` đến `gt_download_s4.json` trong `artifacts/v36/val/` ghi SHA của biên nhận GPU và bản thu cục bộ. FLAC nằm ở `.git/v36-delivery/gt/audio/`. Năm biên nhận tương ứng của bộ prompt chung là `blind_download_s0.json` đến `blind_download_s4.json`. Hai lượt kiểm CPU đã đọc lại toàn bộ cả hai phiên bản private.

W4 đã gộp và xác minh đủ 1.400 hàng trên 280 clip và 40 nguồn. Cảnh báo BLIND_PROMPT_ALERT do guard trượt từ 0 lên 2 (`dark`, `vocal`). So với A0 cùng prompt chung, ΔPQ của v3 là −0,09457, CI95 [−0,14375 đến −0,05029]. Scorer phổ và PQ/CLAP dùng cùng ba shard suy luận. [Báo cáo](REPORT_V36.md) · [Điểm gộp và CI](../../artifacts/v36/blind_prompt/summary.json) · [Bảng từng clip](../../artifacts/v36/blind_prompt/per_clip.csv) · [Provenance PQ/CLAP](../../artifacts/v36/blind_prompt/perceptual_r1/score_provenance.json)

# Công việc kế tiếp

1. Bản gốc v1 đã bàn giao. Kaggle đã giải mã, so SHA và đỉnh PCM của đủ 3.500 FLAC. Bảo cho phép cấp riêng quyền đọc các bộ val đã kiểm cho Thảo Anh. Tài khoản `aajayagh` đã tải lại đúng manifest v1 và một FLAC. [Biên nhận nội dung](../../artifacts/v36/val/gt_dataset_receipt.json) · [Kiểm quyền đọc](../../artifacts/v36/val/gt_reader_access.json)
2. Tiếp tục năm lượt GPU prompt chung đã gửi. Đầu mỗi lần thức, kiểm STOP, dung lượng, ref và trạng thái thực tế từng shard. Khi một lượt COMPLETE, dùng `.git/v36-runtime/bin/python scripts/v36/val_delivery.py blind collect REF N` cho shard chưa có `blind_download_sN.json`. Tài khoản shard 0–1 là maitvng, shard 2–3 là doanemily, shard 4 là hoangan269. [Năm ref, phiên bản, đầu vào và SHA](../../artifacts/v36/val/blind_generation_jobs.json)
3. Khi đủ năm shard và 3.500 FLAC, đối soát dataset `maitvng/sc203-v36-val-a0-blind`. Nếu chưa có, dùng `val_delivery.py blind create maitvng`. Khi v1 ready, gửi đúng một package `pack_evaluation.py verify --kind blind` dưới controller CPU, rồi `val_delivery.py blind record REF` sau COMPLETE. Đối chiếu manifest hai dataset theo sample_id, nguồn, shard và SHA input.
4. Từ tài khoản chủ maitvng, cấp riêng vai trò Reader cho `aajayagh` trên bộ prompt chung sau khi có biên nhận nội dung. Đọc lại manifest và một FLAC bằng tài khoản người nhận. Ghi kết quả vào báo cáo và bàn giao, xác minh nhánh trên remote rồi kết thúc lịch 15 phút.

W4 và γ=1 trên Dev đã hoàn tất. Đủ 64 hàng MedleyDB Sample. Ba đoạn còn thiếu cho bộ MedleyDB 5 bài được ghi trong [BLOCKED_FOR_BAO](BLOCKED_FOR_BAO.md). [Bàn giao cho Thảo Anh](HANDOFF_FOR_THAO_ANH.md)

Đầu mỗi lượt đọc WAKE_READS. Controller chạy dưới `caffeinate -i`, kiểm quota và job theo account trước từng lần gửi. Lịch 15 phút thuộc chat hiện tại.

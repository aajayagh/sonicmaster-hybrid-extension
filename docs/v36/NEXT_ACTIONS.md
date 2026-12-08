# Công việc kế tiếp

1. Kaggle đã xác nhận dataset private `maitvng/sc203-v36-val-a0-gt` v1 ở trạng thái ready. Lượt CPU `maitvng/sc203-v36-val-verify-gt-r1` đang đọc lại 3.500 FLAC. Khi lượt này COMPLETE, chạy `.git/v36-runtime/bin/python scripts/v36/val_delivery.py gt record maitvng/sc203-v36-val-verify-gt-r1`. Cổng hoàn tất là cặp `gt_dataset_receipt.json` và `gt_a0_manifest.csv` trong `artifacts/v36/val/`.
2. Sau khi có biên nhận trên, đối chiếu SHA của manifest dataset với gói upload, cập nhật báo cáo và bản bàn giao. Tài khoản chủ đã đọc được metadata v1. Kaggle trả HTTP 403 cho tài khoản của Thảo Anh khi tải cùng tệp. Câu hỏi về quyền đọc riêng đã gửi cho Bảo trong chat.
3. Kiểm quota và các job thực tế bằng controller trước mỗi lượt gửi. Nếu GPU rảnh, sinh prompt chung `Restore and master this music track` trên đúng năm shard val. Account đã phân công theo shard là maitvng (0, 1), doanemily (2, 3), hoangan269 (4). Package dùng `pack_evaluation.py val --kind blind --shard N`. Mỗi job có một ref và một biên nhận gửi. Thu từng shard bằng `val_delivery.py blind collect REF N`. Khi đủ năm shard, tạo dataset private riêng và dùng một job CPU đọc lại trước khi ghi manifest bàn giao.
4. Đã chấm xong W4 và γ=1 trên Dev. Đã chấm đủ 64 hàng MedleyDB Sample. Phần 5 bài cần ba đoạn trong BLOCKED_FOR_BAO. Bản bàn giao có đường dẫn, cách lấy FLAC theo ID và bảng kết quả để Thảo Anh quyết định γ.

Đầu mỗi lần tiếp tục, đọc WAKE_READS, kiểm file STOP, dung lượng và trạng thái từ Kaggle. Controller chạy dưới `caffeinate -i`. Đối soát ref đã có trong LEASE và .git/v36-jobs trước mỗi lần gửi. Lịch 15 phút thuộc chat hiện tại.

[Bàn giao cho Thảo Anh](HANDOFF_FOR_THAO_ANH.md) · [Năm shard prompt gốc](../../artifacts/v36/val/gt_generation_jobs.json) · [Kết quả W4](../../artifacts/v36/blind_prompt/summary.json) · [Kết quả MedleyDB](../../artifacts/v36/medley/summary.json)

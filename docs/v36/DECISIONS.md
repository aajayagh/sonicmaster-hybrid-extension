# Quyết định
- Ngày 07/12/2026, origin/main trùng mốc nhóm `1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374`. Nhánh V36 bắt đầu từ mốc đó.
- Checkout chọn tệp để đọc protocol được chỉ định mà tránh tải dữ liệu Locked Confirm và audio official test ngoài Dev 280. Mã và kết quả mới dùng các đường dẫn V36.

- Bootstrap ghép theo nguồn lấy seed 20261119 từ protocol. So guard theo A0 tương ứng cho mỗi chế độ prompt và báo thêm đối chứng cùng A0_gt. AUROC dùng u_loc trung bình mỗi clip trước deadzone.
- Audit val chép riêng logic format_row của scripts/generate_manifests.py để chỉ xuất val, giữ các trường và bổ sung chỉ số shard theo nguồn. R1 bị ngắt khi tải metadata sau khoảng 67 MB. R2 tải theo khoảng 4 MiB và xác nhận SHA-256 bằng Git LFS OID trước khi đọc.

- R2 hoàn tất trên CPU Kaggle. File chỉ mục phụ có hai ký tự cuối là dấu gạch ngược và chữ n. Bản tải gốc vẫn ở output R2. Bản bàn giao thay đúng hai ký tự đó bằng xuống dòng và đã đọc lại đủ 3.780 ID. Manifest CSV và audit JSON giữ nguyên byte.
- Roster IAD lấy từ các hàng focus_union trong evaluation_c1_186.jsonl sau bước loại bản thu trùng. Bốn manifest stage trước đó chứa 279 bài nên không dùng làm số cuối.
- Checkpoint Audiobox chính thức ở revision 9b1dd8e5df9af7216e836a98974fe3b82c56ded6 có LFS OID trùng hash nguồn Dev. Scorer phải đo hash tệp thực tế bên trong worker khi chấm.

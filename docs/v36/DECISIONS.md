# Quyết định
- Ngày 07/12/2026, origin/main trùng mốc nhóm `1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374`. Nhánh V36 bắt đầu từ mốc đó.
- Checkout chọn tệp để đọc protocol được chỉ định mà tránh tải dữ liệu Locked Confirm và audio official test ngoài Dev 280. Mã và kết quả mới dùng các đường dẫn V36.

- Bootstrap ghép theo nguồn lấy seed 20261119 từ protocol. So guard theo A0 tương ứng cho mỗi chế độ prompt và báo thêm đối chứng cùng A0_gt. AUROC dùng u_loc trung bình mỗi clip trước deadzone.
- Audit val chép riêng logic format_row của scripts/generate_manifests.py để chỉ xuất val, giữ các trường và bổ sung chỉ số shard theo nguồn. R1 bị ngắt khi tải metadata sau khoảng 67 MB. R2 tải theo khoảng 4 MiB và xác nhận SHA-256 bằng Git LFS OID trước khi đọc.

- R2 hoàn tất trên CPU Kaggle. File chỉ mục phụ có hai ký tự cuối là dấu gạch ngược và chữ n. Bản tải gốc vẫn ở output R2. Bản bàn giao thay đúng hai ký tự đó bằng xuống dòng và đã đọc lại đủ 3.780 ID. Manifest CSV và audit JSON giữ nguyên byte.
- Roster IAD lấy từ các hàng focus_union trong evaluation_c1_186.jsonl sau bước loại bản thu trùng. Bốn manifest stage trước đó chứa 279 bài nên không dùng làm số cuối.
- Checkpoint Audiobox chính thức ở revision 9b1dd8e5df9af7216e836a98974fe3b82c56ded6 có LFS OID trùng hash nguồn Dev. Scorer phải đo hash tệp thực tế bên trong worker khi chấm.

- Dev dùng API tải riêng từng WAV theo danh sách 280 ID. Mỗi clean, input và A0 đã so SHA với manifest. Các kernel hoặc dataset nguồn được đọc ở cấp tệp. W4 dùng A0_gt gốc ở đầu vào của lượt chấm mới.
- Medley Sample tái dùng nguyên CASES, hàm EQ, tạo vang, degrade, load và save_audio từ ba script a1_followup. Bản chép medley_cases.py thay duy nhất tên gọi audio.make_reverb thành make_reverb. Đã giữ cả bước chuẩn hóa 0,85 và PCM trung gian của Sample trước bước 0,65 của extended.
- gamma_one.py kế thừa V5BlindRouteNet và chép đúng phương thức _decode_blind_route. Phương thức thêm torch.ones_like(gamma_bins) ngay trước gm_eff theo arm B2. Chỉ dùng cho MedleyDB sau khi tái lập trên Dev.

- Bảo giao quyền chọn cách xử lý các khối Parquet nén chung. Ưu tiên FLAC đã tách riêng và khóa revision. Với phần còn lại, worker chỉ đọc cột ID, input và sample rate, xác minh split/ID/nguồn/prompt từ sidecar rồi đẩy bộ lọc ID val vào Arrow trước khi xuất bất kỳ waveform nào. Ghi riêng số hàng dùng khối chung.

- Sau khi soát đủ cache cũ, 1.822/3.500 đầu vào có FLAC riêng đã kiểm SHA. 1.678 đầu vào lấy từ Parquet gốc, trong đó 611 nằm ở khối có test ngoài Dev. Các stage chỉ xuất ID val trên manifest. Bản val sinh mới toàn bộ A0, không dùng output A0 cũ của IAD.
- Đã kiểm cú pháp Python và so AST decoder γ=1. Hai phương thức trùng kể cả decorator tắt autocast sau khi bỏ đúng dòng gán gamma_bins = torch.ones_like(gamma_bins).
- Tái dùng trạng thái kết thúc đã xác minh khi API trả cùng phiên bản hoặc cùng mốc last_run_time cũ. Trước mỗi submit vẫn đọc quota, danh sách kernel hiện tại và trạng thái các phiên mới, gần đây hay còn hoạt động. CANCEL_ACKNOWLEDGED là cuối phiên.

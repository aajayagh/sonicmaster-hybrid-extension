# R3 · Phản biện danh mục tám bản phát hành

**Chưa chọn nguồn.** Đã kiểm [biên nhận](bach_catalog.json), [ghi chép nguồn](../../learn/v38_51_bach_editions.md), [chương trình kiểm](../../scripts/v38/bach_catalog.py) và [năm ca kiểm](../../scripts/v38/test_bach_catalog.py). Không đọc tín hiệu, mở bộ khóa hay tính điểm chất lượng.

## Nếu tách theo mã kho thì sai ở đâu?

Đối chiếu độc lập bằng đuôi tệp và chỉ mục ngược theo SHA-1, MD5 và số byte công bố, thay vì lọc trường format rồi lấy giao theo từng cặp. Cả hai cách tìm đúng hai cặp có mục trùng. Hai kho Goldberg có cùng 31 bộ ba và hai kho Art of the Fugue có cùng 20 bộ ba. Mã này do bên lưu trữ cung cấp. Chưa kiểm byte nội dung. Trường hợp mã khác có thể là cùng âm thanh qua chuyển mã hoặc tách tệp. Trong bốn mục Goldberg, ba mục để hai biến tấu 27 và 28 chung một tệp, một mục tách ra. Với bản Well-Tempered Clavier gốc, kiểm đủ bốn phần cho từng micro và đủ 11 micro mỗi phần.

## Kiểm lịch sử đến đâu?

- Trong 500 nguồn đã dùng, không thấy 31 ID bài ở bản Jamendo hoặc chuỗi họ Ishizaka trong các ghi công đã thu. Kiểm này có thể bỏ sót tên khác, bản phát hành lại hoặc trùng đoạn không trùng mã.
- Kiểm 48 tiêu đề Quyển I với 110 tiêu đề MAESTRO đã dùng. So bằng bộ tách mã rồi kiểm lại bằng chuỗi BWV ở cuối từng tiêu đề. Có 14 cặp cần xem lại trên sáu mã, liên quan 12 tiêu đề mới và bảy tiêu đề cũ. Tám cặp thuộc nhóm xác nhận cũ và sáu cặp thuộc C5. Một tiêu đề cũ ghi Quyển II cùng mã trong dải Quyển I. Giữ cờ đó, không tự sửa nhãn. Không kết luận cùng lần diễn hay loại bài theo cờ.
- Không được gộp số tệp thành số bản thu độc lập. Tám mục cùng ghi công một nghệ sĩ. Chưa chứng minh quyền với từng tệp, khả năng lưu trên Kaggle, định dạng hai kênh, mức khác biệt với các nguồn đã chạm khác hoặc trùng âm thanh. Chưa có căn cứ dùng cho R3. Ưu tiên kho có nhiều người biểu diễn và thông tin quyền do chính bên cấp công bố.

SHA-256 biên nhận `95db45b18acd7bd049b4e9a19ab2cbda7ef363c7d39edbebc69d2aac19575822`.

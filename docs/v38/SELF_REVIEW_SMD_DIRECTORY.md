# R3 · Kiểm độc lập tên và phạm vi SMD

**Chưa chọn SMD để xác nhận.** Đã kiểm chỉ mục ZIP của bản 2.1 và trang chủ. 50 tên tệp cùng định dạng chỉ thuộc tám mã người biểu diễn, với 28 tên thuộc hai mã phổ biến nhất. Chưa có thông tin cho phép coi từng tên là một người độc lập.

[Hồ sơ và nguồn](../../learn/v38_44_smd_identity.md) · [Biên nhận](smd_directory.json) · [Mã đọc](../../scripts/v38/smd_directory.py) · [Kiểm thử](../../scripts/v38/test_smd_directory.py).

## Có nguy cơ đếm trùng định dạng không?

Có 255 mục, gồm năm thư mục và 250 tệp. Cả năm thư mục có cùng 50 tên cơ sở. Đối chiếu từng hàng HTML với tên tệp MP3, MIDI, CSV và MP3 tổng hợp trên chính hàng đó rồi so với chỉ mục ZIP. Ba tên dài có thẻ ngắt dòng bên trong. Đọc theo chuỗi văn bản liền mạch sẽ bỏ sót chúng. Sau khi ghép nội dung hiển thị, đủ 50 tên giống hệt. Không mở liên kết nhạc hoặc MIDI.

Kiểm độc lập cấu trúc tiêu đề thư mục và trình đọc zipfile, kể cả vị trí tệp quy về toàn kho. Hai phần phạm vi tải không có ETag. SHA-256 của chỉ mục chỉ xác định đúng bản đã lưu. Không suy ra toàn kho khớp MD5 ở Zenodo, dữ liệu giải nén khớp CRC32, độ dài đủ hoặc hai kênh thực sự khác nhau.

## Đơn vị nào có thể phụ thuộc?

| Trường trong tên | Nhóm | Số mục theo nhóm giảm dần |
|---|---:|---|
| Người chơi | 8 | 14, 14, 6, 6, 4, 3, 2, 1 |
| Ngày ghi trong tên | 4 | 21, 15, 13, 1 |
| Cặp người chơi và ngày | 13 | 9, 9, 6, 5, 5, 3, 3, 3, 2, 2, 1, 1, 1 |

Ba danh sách đều cộng về 50. Không suy từ bốn ngày ra bốn buổi ghi. Mã người chơi ẩn danh có tính cục bộ. Không dùng để nối trực tiếp với MAESTRO hay gỡ ẩn danh. Cặp trường tác giả và tác phẩm khác nhau ở toàn bộ 50 hàng, song các chương khác nhau cũng có mã riêng. Chưa có đối chiếu âm học. Nếu sau này đủ quyền và qua chống trùng, phải công bố giới hạn về tập piano hẹp cùng sự phụ thuộc theo người chơi. Giữ thống kê ghép theo bản đã yêu cầu. Cần đăng ký trước mọi phân tích bổ sung.

## Quyền và phạm vi

Trường giấy phép ở cấp kho và trang tác giả cùng nêu CC BY-NC-SA 3.0. DOI gốc trên trang tác giả khớp trường liên kết ở Zenodo. Chưa xác minh quyền và điều kiện áp dụng cho các bản cụ thể, bản phối biến đổi, phạm vi phi thương mại và cách lưu trữ ở bên xử lý. Không có bản ghi nào được tải, phát hành hay gửi sang Kaggle. Chưa kiểm độc lập với mọi nguồn lịch sử. Không dùng số 50 làm cỡ mẫu đăng ký và không suy rộng sang nhạc có giọng.

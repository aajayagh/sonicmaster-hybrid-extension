# R3 · Phản biện tên bản thu và số ấn bản

**Không cộng số bản giữa các kho Musopen.** Hai kho năm 2012 có bằng chứng cùng gói gốc. Bản chuyển sang FLAC có cùng danh mục nhạc theo tên đã chuẩn hóa. Chưa xác minh đủ quyền hoặc dữ liệu để ghi danh cho R3.

[Đối chiếu nguồn](../../learn/v38_57_musopen_editions.md) · [Mã kiểm](../../scripts/v38/musopen_editions.py) · [Bốn ca kiểm](../../scripts/v38/test_musopen_editions.py) · [Biên nhận](musopen_editions.json) · [Tiêu đề FLAC đã đọc trước đây](SELF_REVIEW_MUSOPEN_HEADERS.md)

## Đọc gì từ kho?

Từng kho 2012 trả 22 byte cuối và 58.852 byte mục lục qua HTTP 206. Hai phần ghép trùng từng byte giữa hai đường dẫn bản ghi. Nhãn CC0 ở hồ sơ ngày 8 tháng 8 và Public Domain Mark ở hồ sơ ngày 10. Cùng 8.065.479.602 byte khai báo, MD5 và SHA-1 toàn gói do kho công bố. Không tải gói để tính lại. Tệp FLAC năm 2018 nằm trong kho ZIP64 riêng. Chỉ đọc phần kết 98 byte và mục lục 34.660 byte.

Ở hai mục lục cũ, vị trí đầu mục lục ghi bằng 32 bit. Phép kiểm vị trí tuyệt đối đầu tiên đã từ chối cả hai trước khi đọc thêm dữ liệu. Kiểm độc lập bằng cách trừ độ dài hai phần từ tổng số byte cho chênh đúng 2³². Kiểm lại vị trí từng mục theo thứ tự, có đúng một lần quay vòng, không chồng lấn phần tối thiểu của các mục. Giữ nguyên phản hồi đầu. Không mở bất kỳ tệp thành viên nào.

## Đếm gì?

| Mức đối chiếu | Kết quả |
|---|---|
| Gói 2012 | 375 mục mỗi gói, 63 thư mục, 312 tệp. Trong đó 140 tệp phụ ở `__MACOSX`, 27 tệp ẩn ở cây chính và 145 tên M4A |
| Gói FLAC 2018 | 178 mục, 33 thư mục, 145 tên FLAC |
| So đường dẫn hai định dạng | Bỏ thư mục gốc và đuôi, khôi phục nhãn UTF-8 và chuẩn hóa NFC, khớp 137 tên. Bỏ khoảng trắng hoặc gạch dưới cuối tên thư mục cho 145 cặp duy nhất. Mỗi bên có 31 thư mục cha chứa nhạc |
| Hai danh mục FLAC rời đối chiếu với gói 2018 | 71 trong 71 mục tách năm 2018 có cùng số byte và CRC32. Không mục nào trong 145 tệp ở danh mục đã kiểm STREAMINFO có cùng cặp trường |

Tên tệp, tên thư mục và CRC32 không xác định được người biểu diễn, lần thu, giấy phép từng bản hay sự khác biệt giữa hai kênh. Việc làm sạch tên thư mục được đề xuất sau khi xem sai khác. Chỉ dùng như cờ chống đếm đôi. Cần bằng chứng cấp bản và kiểm trùng tín hiệu theo giao thức được duyệt trước khi dùng. Không có thí nghiệm âm thanh hay nhận định hiệu quả ở đây.

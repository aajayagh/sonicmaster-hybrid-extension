# R3 · Đơn vị độc lập khi nhiều bản thuộc cùng album

**Giữ AlbumDB ở bước kiểm danh mục. Chưa đưa vào xác nhận.** [Nguồn](../../learn/v38_52_album_units.md) · [Biên nhận](album_catalog.json) · [Mã đối chiếu](../../scripts/v38/album_catalog.py) · [Bốn kiểm thử](../../scripts/v38/test_album_catalog.py)

## Đã xác minh gì ở cấp tệp?

Bản 1.0 có sáu kho riêng. Chỉ đọc 22 byte cuối và 1.180 byte thư mục của masters_stereo.zip qua hai phản hồi HTTP 206. Tệp công bố dài 339.528.043 byte. Dữ liệu nhận được không gồm nội dung thành viên ZIP. Chỉ mục có một thư mục và mười WAV đánh số liên tục, mười trường CRC32 khác nhau. So từng bản ghi nhị phân với zipfile gồm cả cờ, kích thước và vị trí trong kho. Cờ 8 của WAV cho biết có mô tả sau dữ liệu nén. Hai phản hồi không kèm ETag hoặc Last-Modified. Mã băm chỉ mục không thể kiểm chứng toàn bộ MD5 đã công bố. Chưa kiểm định dạng PCM, độ dài, tín hiệu hai kênh hoặc âm thanh sạch.

## Số 0 có loại trừ trùng không?

| Lịch sử phát triển | Bản | Có tên nghệ sĩ | Cặp trùng tên bài | Bản có tên ghi công trùng nghệ sĩ album |
|---|---:|---:|---:|---:|
| Phần học | 420 | 416 | 0 | 0 |
| Phần đánh giá | 80 | 78 | 0 | 0 |

Kiểm tiêu đề theo Unicode, bỏ dấu kết hợp, khoảng trắng và dấu câu rồi so từng cặp. Kiểm thêm bằng tên đọc qua zipfile và tìm họ nghệ sĩ trong các tên ghi công đã biết. Các thử nghiệm đối nghịch giữ nguyên số cặp khi hai tiêu đề rút gọn giống nhau, phân biệt số bản với số cặp và phát hiện sai DOI phiên bản, quyền, tên tác giả, tên lặp và sai vị trí thư mục.

Sáu bản chưa có nghệ sĩ. Không loại trừ bản phối lại, tên nghệ sĩ khác, cùng stem, trùng các kho ngoài đã chạm hoặc bản thu cũ xuất bản lại. Không đối chiếu hai tập khóa. Album gắn một nghệ sĩ. Tách theo bài vẫn có thể làm khoảng tin cậy hẹp quá mức nếu diễn giải sang nghệ sĩ khác.

## Quyết định

Ưu tiên danh mục nhiều nghệ sĩ có bản phối đã hoàn chỉnh và điều kiện truy cập rõ. ChoraleBricks chỉ kiểm bản mô tả và DOI, chưa kiểm tệp. Không dùng các tổ hợp để tăng cỡ mẫu. Chưa tải nhạc, lập danh sách, mở phiên xác nhận hoặc xác nhận quyền cho một lần xử lý cụ thể. Giữ nguyên tiêu chí R3.

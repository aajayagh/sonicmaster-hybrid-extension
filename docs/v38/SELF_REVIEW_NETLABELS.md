# R3 · Có thể xem mục lưu trữ là một bản phối độc lập không?

**Chưa thể dùng số mục làm số nguồn.** [Nguồn lưu trữ](../../learn/v38_62_netlabels.md) · [Mã đối chiếu](../../scripts/v38/netlabels_catalog.py) · [Kết quả](netlabels_catalog.json) · [Sổ nguồn](source_checks.csv).

## Truy vấn và phạm vi kiểm

Ngày 17/12/2026, dùng hai truy vấn theo mã bộ sưu tập netlabels, loại audio và trường licenseurl chứa chuỗi publicdomain rồi zero. Một truy vấn thêm điều kiện định dạng Flac. Kiểm các trường được trả, giới hạn trang, số mục bằng tổng được thông báo, thứ tự, tính duy nhất, tên miền và đường dẫn CC0 1.0 ở toàn bộ hàng. Kết quả truy vấn hẹp trùng theo từng trường với 150 mục của truy vấn rộng có Flac hoặc 24bit Flac. Có 147 mục mang Flac, bốn có 24bit Flac và một có cả hai. Thêm WAVE làm tăng số mục thêm sáu. Một mục có thể chứa cả tệp gốc lẫn tệp chuyển định dạng.

| Phạm vi | Mục | Thiếu creator | Thiếu ngày | Tên người tạo sau chuẩn hóa | Cặp trùng ghi công phần học |
|---|---:|---:|---:|---:|---:|
| Tất cả | 1.075 | 223 | 484 | 425 | 7 |
| Flac hoặc 24bit Flac | 150 | 35 | 51 | 83 | 2 |
| Thêm WAVE | 156 | 36 | 53 | 84 | 2 |

Tên được đưa về chữ thường, phân rã Unicode và giữ chữ hoặc số. Đếm cặp mục và bản nội bộ sau khi loại khóa tiêu đề rỗng khỏi phép nối. Một tiêu đề trong nhóm đầy đủ chỉ có dấu câu. Không trùng tên người tạo với phần Val. Không có cặp khớp tiêu đề trong phần học hoặc Val. Phần lịch sử đã xác định được tên ghi công của 416/420 và 78/80. Đây là tên mục với tên bài. Vẫn cần kiểm tên từng tệp trong album, tác giả, bí danh, phần lịch sử ngoài 500 bản và khả năng thu trùng. Nhóm 156 còn có tiêu đề nêu diễn thuyết. Các mục này chưa được phân loại về âm nhạc.

## Kiểm cả hai cặp tiêu đề lặp

1. Hai mã ghi cùng tiêu đề buổi diễn có hai trường creator khác nhau, một bỏ trống. Đối chiếu quan hệ cha của các tệp chuyển đổi. Tệp WAVE gốc 236.739.246 byte và FLAC chuyển đổi 90.544.897 byte trùng số byte, SHA-1, MD5 và CRC32 giữa hai mục. Hai tệp MP3 có cùng 27.576.320 byte nhưng khác mã băm. Hai Ogg khác cả kích thước lẫn mã băm. Giữ cùng nhóm kiểm trùng.
2. Với cặp chương trình phát thanh, một mục có bốn tệp và không có âm thanh trong danh sách công bố. Mục kia có 30 MP3 gốc và 30 Ogg chuyển đổi. Mô tả ở mục đầu chỉ đến mục kia. Không coi trường hợp không có tệp tương ứng là phép so âm tính về danh tính bản thu.

Đã đối chiếu cả bốn trang với kết quả truy vấn theo mã, nhãn quyền, tiêu đề, người tạo, loại và tập định dạng. Kiểm tệp chỉ trong bốn trường hợp này. Không lấy mẫu nhạc, chọn tập hoặc sinh suy hao. [Năm kiểm thử](../../scripts/v38/test_netlabels_catalog.py) bao gồm trường hợp sai truy vấn, thiếu hàng, nguồn cha hỏng, tiêu đề không sử dụng được và hai tệp trùng kích thước nhưng khác mã băm. Chưa xác nhận stereo, quyền cho từng tệp, điều kiện xử lý hay độc lập theo bản thu.

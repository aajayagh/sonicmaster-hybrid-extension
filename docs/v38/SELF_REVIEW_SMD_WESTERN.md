# SMD Western Music và phạm vi xác nhận

**Chưa chọn nguồn R3.** Danh mục này có nhiều nhạc cụ hơn SMD Piano. Đếm mục trên trang sẽ đánh giá quá cao số bản có đường dẫn. Ngay cả một mã biểu diễn có thể chỉ cả dàn nhạc. Không biết số người chơi độc lập.

[Bảng kiểm](smd_western.json) · [Bộ đọc](../../scripts/v38/smd_western.py) · [Năm ca kiểm thử](../../scripts/v38/test_smd_western.py) · [Nguồn và giới hạn](../../learn/v38_48_smd_western.md) · [Lịch sử MAESTRO](smd_chronology.json)

## Liên kết và nhận dạng

Đã dùng hai bộ đọc riêng, một bộ kiểm chặt hàng và một bộ đọc HTML dùng BeautifulSoup. Từng tên tệp được kiểm với địa chỉ đích ở đúng hàng. Mười ô cuối chỉ có chữ mp3. Không khôi phục địa chỉ từ tên, không kiểm HTTP với tệp nhạc. Một hàng Beethoven và chín hàng Debussy thuộc nhóm không có liên kết. Mọi hàng vẫn được tính trong phân tích toàn bộ.

| Phạm vi | Hàng | Mã biểu diễn | Ngày ghi trong tên | Cặp mã và ngày | Cặp tác giả và trường tác phẩm |
|---|---:|---:|---:|---:|---:|
| Toàn bộ | 200 | 34 | 23 | 45 | 174 |
| Có liên kết | 190 | 33 | 22 | 43 | 173 |
| Chỉ có chữ | 10 | 4 | 4 | 4 | 4 |

Có 22 nhãn phối khí nguyên văn, trong đó 44 hàng ghi riêng piano, 31 ghi giọng hát với piano và 5 ghi giọng hát với dàn nhạc. Không gộp lỗi chính tả thành loại mới. Nhãn không xác nhận giọng hát trong một cửa sổ, số kênh, thời lượng hoặc chất lượng bản gốc. Nhóm ngày lớn nhất có 29 hàng. Mã biểu diễn lặp nhiều nhất có 16 hàng. Phương pháp lấy mẫu lại theo bản thu cần kèm phân tích độ nhạy theo nhóm nếu một tập sử dụng chung buổi diễn.

## Đã loại được khả năng trùng hay chưa?

Không. Với 10.000 cặp Western và Piano, không trùng tên đầy đủ, ngày hay mã biểu diễn nguyên văn. Có hai cặp trùng tác giả và trường tác phẩm. Không giả định mã biểu diễn nhất quán qua hai bộ. Bản phối khác nhau có thể dùng cùng một tác phẩm.

| So với 110 dòng MAESTRO đã chạm | Số cặp | Trùng năm và họ | Trùng họ và mã | Hợp | Tên Western trong hợp | Dòng cũ trong hợp |
|---|---:|---:|---:|---:|---:|---:|
| Toàn bộ | 22.000 | 55 | 6 | 61 | 38 | 15 |
| Có liên kết | 20.900 | 41 | 6 | 47 | 34 | 11 |
| Chỉ có chữ | 1.100 | 14 | 0 | 14 | 4 | 6 |

Hai điều kiện không giao ở mức cặp. Số dòng cũ của hai phân nhóm không cộng được vì cùng một dòng có thể gặp ở cả hai. Dùng nguyên quy tắc mã đã công bố, nhận được mã ở 143 trong 200 hàng. Kiểm lại số cặp theo hai bảng ánh xạ và phép nối các tên, với cùng hàm chuẩn hóa nên không xác nhận tính đúng của quy tắc âm nhạc. Không loại hoặc chọn nguồn theo các cờ. Chưa đối chiếu tín hiệu hoặc tất cả các kho lịch sử khác.

## Quyết định

Không tạo tập hoặc sinh suy hao. Chưa có cơ sở xác minh bản dùng được, quyền tải lên, stereo thực, nội dung từng cửa sổ và độc lập với dữ liệu cũ. Chuyển ưu tiên sang kiểm bằng chứng nguồn cấp quyền gốc và khả năng kiểm trùng cho các bản đã có nhãn CC0. Không xem một nhãn trong bảng tổng hợp là đủ. Giữ thứ tự đề cử đã khóa dù một kho dễ tiếp cận hơn.

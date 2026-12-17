# R3 · Phản biện đơn vị lấy mẫu trong sáu tập Sousa

**Chưa chọn tập xác nhận.** [Biên nhận](sousa_catalog.json) · [Nguồn](../../learn/v38_56_sousa_formats.md) · [Bộ đọc](../../scripts/v38/sousa_catalog.py) · [Kiểm độc lập](../../scripts/v38/test_sousa_catalog.py)

## Có thể đếm số tệp làm số bản không?

Kiểm một lượt theo từng hàng thư viện, một lượt khác theo tập đường dẫn giải mã. Bỏ đúng một ảnh bìa mỗi tập. 210 tệp trong danh mục gồm 106 MP3, 102 Ogg và hai OGA. Trong 114 tên cơ sở phân biệt có 96 cặp khác đuôi. Ba cặp có thời lượng hiển thị khác nhau. Sai số làm tròn, độ trễ của bộ mã hóa hoặc khác lần trình diễn đều có thể gây lệch. Cần bằng chứng định danh riêng.

| Tập | Tệp âm thanh | Tên bỏ đuôi | Cặp cùng tên | Cặp cùng thời lượng | Tên bài chuẩn hóa |
|---|---:|---:|---:|---:|---:|
| 1 | 34 | 17 | 17 | 16 | 17 |
| 2 | 36 | 19 | 17 | 17 | 18 |
| 3 | 40 | 22 | 18 | 18 | 20 |
| 4 | 41 | 24 | 17 | 15 | 20 |
| 5 | 40 | 21 | 19 | 19 | 20 |
| 6 | 19 | 11 | 8 | 8 | 11 |

Bỏ thông tin nghệ sĩ và năm, chuẩn hóa ký tự và thay dấu & bằng chữ and cho 106 khóa tên bài. Trong đó ba khóa có một tệp, 102 khóa có hai tệp và một khóa có ba tệp. Ba mục của The Glory of the Yankee Navy có tên ghi công khác nhau. Mỗi khóa là dấu hiệu cần tra cứu. Không suy ra 106 lần thu độc lập. Tất cả thời lượng hiển thị từ 68 đến 413 giây.

## Kiểm ở cấp thẻ

Đã xem thẻ tệp MP3 đầu và Ogg đầu theo thứ tự trang ở các tập I, III và VI. Hai cặp I và VI khớp tên, thời lượng và có liên kết hai chiều trong các thẻ ghi phiên bản khác. Hai mục ở tập III khác bài. Không tự ghép tệp theo thứ tự hay kích thước. Không mở bản thu để giải quyết khác biệt.

Chưa gặp tên chuẩn hóa trùng trong 420 tên học, 80 tên phát triển và 40 tên MedleyDB ở EXT đã đo. Cần kiểm những phần còn lại của lịch sử, tác giả, phối khí, liên kết ngược đến nhà phát hành, quyền, dấu vân tay và kênh thực. Dùng một đoàn nhạc với một tác giả cũng hạn chế suy rộng sang các thể loại ngoài hành khúc. Định dạng nén có thể gây lẫn với suy hao được tạo trong thí nghiệm. Không dùng các tên chưa khớp làm danh sách R3. Không có số đo phục hồi.

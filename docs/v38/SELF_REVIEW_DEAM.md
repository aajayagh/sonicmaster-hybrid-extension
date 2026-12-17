# DEAM và lịch sử SC203

**Chưa chọn DEAM cho R3.** Có 12 mục khớp cặp nghệ sĩ và tên bài với phần MedleyDB đã đo trong EXT, thêm một mục khác khớp với phần học. Đây là cờ trùng văn bản. Chưa có kiểm tra tín hiệu, xác nhận quyền hoặc lựa chọn danh sách.

[Hồ sơ nguồn](../../learn/v38_53_deam_history.md) · [Mã kiểm](../../scripts/v38/deam_history.py) · [Biên nhận](deam_history.json) · [Kiểm thử](../../scripts/v38/test_deam_history.py) · [Lịch sử EXT](SELF_REVIEW_MUSDB_HISTORY.md)

## Các tên có xác định đúng bản thu không?

Đã ghim trang phát hành, bản hướng dẫn và ZIP metadata. Không tải nhạc, nhãn hoặc đặc trưng. Đọc trường tên theo từng tiêu đề bảng và chuẩn hóa Unicode. Giữ ranh giới giữa hai trường. Đếm cả dòng và khóa riêng, không gộp các bản chỉ vì trùng tên. Không gán mã nguồn từ tên tệp dạng số.

| Bảng | Dòng | Khóa nghệ sĩ | Khóa nghệ sĩ và bài | Dòng khớp EXT | Khóa EXT khớp |
|---|---:|---:|---:|---:|---:|
| 2013 | 744 | 411 | 743 | 0 | 0 |
| 2014 | 1.000 | 555 | 990 | 0 | 0 |
| 2015 | 58 | 49 | 58 | 12 | 12 |
| Hợp | 1.802 | 948 | 1.790 | 12 | 12 |

Trong 58 dòng năm 2015, 29 có tên tệp tách được theo dấu gạch dưới. Bốn tên không khớp hoàn toàn với cặp trường cùng dòng. Cả 12 cờ EXT đều khớp theo cả hai cách. Đã kiểm riêng từ 120 cặp khóa trong bảng đã đo, ba hàng cho mỗi bản trong 40 bản, bằng cách đọc theo tên cột rồi so trực tiếp. Kết quả khớp với cách dùng manifest đầu vào. Hai cách vẫn có thể cùng nhận nhầm phiên bản của một bài.

## Lịch sử ngoài EXT có ảnh hưởng không?

| Phần | Số nguồn | Có ghi công | Cặp cùng tên bài | Cặp cùng nghệ sĩ | Cùng cả hai |
|---|---:|---:|---:|---:|---:|
| Học | 420 | 416 | 7 | 12 | 1 |
| Đánh giá | 80 | 78 | 1 | 1 | 0 |

Cặp trùng cả hai ở bảng năm 2014, khác các cờ EXT. Đối chiếu mọi tên đã biết của cùng nguồn, chỉ tính mỗi dạng chuẩn hóa một lần. Sáu trường hợp thiếu tên nghệ sĩ chưa đủ điều kiện loại trừ. Không suy ra cùng tệp từ nhận dạng văn bản hay suy ra sạch từ 0 cờ. Chưa bao phủ MAESTRO, C5, bí danh, cùng stem hoặc thay đổi tốc độ và mã hóa. Không mở hai tập khóa.

## Quyết định

Không lấy phần còn lại làm tập xác nhận bằng cách trừ các cờ. Cần truy được từng giấy phép, phiên bản, quyền xử lý riêng, số kênh và nguồn của đoạn đã nén. Đối chiếu tín hiệu trên Kaggle chỉ sau khi có giao thức thích hợp. Bốn kiểm thử dùng dữ liệu dựng để kiểm phân tách tên, bí danh, thứ tự cột, độ dài hàng, tên số, khóa trùng và thành viên ZIP ngoài danh mục. Phạm vi hiện tại chỉ là kiểm danh mục.

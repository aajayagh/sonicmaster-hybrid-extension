# Kiểm cách dùng X cho hai vai trò

**Đạt ở cả ba kích thước dựng.** [Thiết kế](SELF_REVIEW_SCREEN13_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen13/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen13/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen13/receipt.json).

## Lỗi gì có thể làm sai kết luận?

Trong tập R26, X có thể được gọi như một đối chứng và là mẫu số của mọi tỷ số thuộc tính. Nếu gắn hai bảng độc lập cho X, thứ tự hàng hoặc số có thể không còn khớp. Bản cũ cố ý từ chối vai trò thứ hai. Lớp mới giữ một bảng đã khóa, bác X làm ứng viên, đích chuyển mạch, cột bị thay bằng A0, cột thừa hoặc cột bị bỏ. Sửa bảng nguồn sau khi ghép không thay đổi giá trị đã giữ.

| Nguồn dựng | Đoạn | Hệ | Cặp hệ và thuộc tính đã đối chiếu | Tỷ số đã kiểm sâu | Sai lệch tuyệt đối lớn nhất |
|---:|---:|---:|---:|---:|---:|
| 12 | 84 | 183 | 2.745 | 105 | 0 |
| 40 | 280 | 183 | 2.745 | 105 | 0 |
| 80 | 560 | 183 | 2.745 | 105 | 0 |

Từng cấu hình đã bác đủ 15 trường hợp sai. Nhóm 9 đoạn không đủ điều kiện và nhóm 10 đoạn được xét. Trường hợp bằng 0,05 được giữ. Bỏ nguồn có thể làm mẫu số mất giá trị, được ghi riêng. Dữ liệu dựng dùng số nguyên nhỏ, mặt nạ Boolean, 10.000 lượt lấy lại theo bản thu và seed 42. Đã kiểm SHA phiên riêng v1 và tệp gốc. Phiên CPU mất 20,402 giây, không gắn dữ liệu hoặc cấp thêm quyền.

## Giới hạn

Cách gộp ban đầu và cách tính theo tổng từng nguồn vẫn dùng chung hàm tạo trọng số và hàm khoảng tin cậy. Kết quả xác nhận tính nhất quán trên các phép thử dựng. Chưa kiểm người gắn nhãn, sai số ở thang tín hiệu thực, độ tin cậy khi đổi miền hoặc hiệu quả R26. Phép chấm Val đã đăng ký dùng trực tiếp hàm tỷ số. Không thay mã của nó. Không có lần xác nhận R3, tín hiệu thật hay thay đổi ứng viên ở bước này.

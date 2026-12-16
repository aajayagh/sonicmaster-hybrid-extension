# Rà soát riêng phép chọn giữa hai đầu ra đã cố định

**Đạt kiểm kỹ thuật trên các bảng dựng.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen14/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen14/receipt.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen14/result.json) · [Phạm vi dự kiến](SELF_REVIEW_SCREEN14_DESIGN.md).

| Nhóm dựng | Đoạn | Tổng chính sách | Cặp hệ và thuộc tính | Tỷ số kiểm sâu | Sai lệch tối đa | Lỗi bị bác |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 84 | 182 | 2.730 | 30 | 0 | 14 |
| 40 | 280 | 182 | 2.730 | 30 | 0 | 14 |
| 80 | 560 | 182 | 2.730 | 30 | 0 | 14 |

## Điều được kiểm

Đã kiểm lại đăng ký với R28, SHA gói, phiên v1 riêng tư CPU không mạng và không nguồn dữ liệu. Phiên mất 4,033 giây trong chương trình. Bảng dựng chỉ dùng mã và ma trận giả. Cả 41 ma trận được đảo thứ tự độc lập. Mỗi cách lấy hàng phải khớp cách tra theo mã đoạn. Hai chính sách mới không được tự động trở về A0 ở nhánh âm. Có kiểm tại 0, dấu trái chiều, ghép qua bảng khác và sửa dòng sau khi gắn mã băm.

Đối chiếu độc lập quy tắc chọn, tính bằng từng dòng cho cả 15 thuộc tính và cộng theo nguồn cho từng thuộc tính ở hai quy tắc mới. Hàng có 9 đoạn không đủ điều kiện, 10 đoạn được xét. Tỷ số có giá trị đúng 0,05 không trượt. Có trường hợp bỏ một nhóm làm mẫu số bằng 0. Chương trình phải giữ trạng thái không xác định.

## Điều chưa được kiểm

Hai đường tính dùng chung hàm tạo trọng số và tính khoảng. Một lỗi trong hàm chung có thể không bị phát hiện. Cặp ma trận dựng không chứng minh các đặc trưng đo trên bản thu mới chính xác. R28 dùng bảng số riêng đã có của R16 và R25, không dùng kết quả thử này như điểm hay xác nhận. Chưa chọn ứng viên, chưa có quyền mở dữ liệu xác nhận.

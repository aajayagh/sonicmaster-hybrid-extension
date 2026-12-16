# screen19 · Ghép ma trận đầu ra của 202 hệ

**Đạt kiểm vận chuyển trên ba bảng dựng.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen19/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_SCREEN19_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen19/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen19/receipt.json).

## Hai hệ có cùng danh sách mã đoạn có thể bị hoán đổi không?

[Phép thử](../../scripts/v38/screen19_worker.py) gán giá trị của project29 cho joint31 theo đúng mã và thứ tự của joint31. Cả ba cỡ đều phát hiện sai. Thay nội dung rồi tính lại mã băm của riêng cột cũng bị từ chối khi giữ mã danh mục gốc. Sau khi sửa mảng tại nguồn, bản đã đọc vẫn trả về đúng dữ liệu và một lần đọc mới với biên nhận cũ sẽ thất bại.

| Nguồn dựng | Đoạn | Trường | Số giá trị đối chiếu | Số hàng utility thấp | Lỗi bị từ chối |
|---:|---:|---:|---:|---:|---:|
| 11 | 77 | 2 | 31.108 | 52 | 15/15 |
| 81 | 567 | 18 | 2.061.612 | 378 | 15/15 |
| 19 | 133 | 512 | 13.755.392 | 89 | 15/15 |

Đọc riêng phép mã hóa số nguyên, kiểm từng số hàng bằng bảy lần số nguồn và từng số giá trị bằng tích của số hàng, số trường và 202. Tổng 15.848.112 giá trị, có dùng lại các cột trực tiếp. Công thức tính số hàng utility thấp là số hàng trừ phần nguyên của một phần ba số hàng. Đối chiếu đủ tên của 15 lỗi ở từng cỡ, 61 hệ trực tiếp và 141 luật chọn, mã của [giao thức R31](../../artifacts/10_extension/v5/post_c3b/r31/protocol.json), [screen17](SELF_REVIEW_SCREEN17.md), SHA tệp và thứ tự Git 2b2ea10, LEASE, ACK. Phiên CPU riêng tư v1 dùng 1,154 giây trong chương trình. Không có Internet, dữ liệu gắn ngoài hoặc quyền tạm.

## Những lỗi nào còn có thể lọt?

- Nếu bên xuất gán sai hệ trước khi lập biên nhận, hoặc cả tệp và biên nhận đều bị thay, việc kiểm lại mã ở đầu nhận không thể phát hiện nguồn sai. Cần giữ riêng bằng chứng nguồn, danh sách và mã từng cột ngay lúc xuất.
- Đích kỳ vọng của phần lớn chính sách cũ dùng lại mã chọn của R29. Lần kiểm này đủ phát hiện lỗi khi ghép, chưa kiểm độc lập toàn bộ quy tắc cũ. Chỉ một số luật có công thức tách riêng cho trường hợp hòa điểm và hai dấu của số không.
- Dữ liệu đúng trong phép thử là mã nguyên biểu diễn chính xác bằng float32. Trường hợp đổi độ chính xác kiểm khả năng từ chối. Chưa có xác minh trên số đo thật hoặc một đường xuất float64 hợp lệ. Cỡ 512 chỉ kiểm số trường.

Không suy ra độ chính xác của mô hình hoặc chất lượng âm thanh. Không tạo thêm ứng viên, không chọn dữ liệu R3. Giữ yêu cầu xếp hạng toàn tập trước khi chia lô và xác minh đủ cột trước truy vấn đầu tiên.

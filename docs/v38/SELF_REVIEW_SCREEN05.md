# Phản biện kiểm tra số của phép so hệ số cố định

**Đạt các trường hợp đã đăng ký.** Đây là kết quả kiểm mã. Không có điểm âm thanh mới, ứng viên hay tập xác nhận.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen05/protocol.json) · [mảng kiểm](../../scripts/v38/screen05_worker.py) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen05/receipt.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/screen05/result.json) · [căn cứ](FIXED_SLOPE_CHECK.md).

## Kiểm lại sau khi thu

Đối chiếu SHA của mã từ phiên riêng với bộ sáu tệp, đăng ký ở b5606f9, đúng một lần gửi, 0 GPU và không gắn tập dữ liệu. Mã băm kết quả abce88e4310b527d92e8d476e8aef621b78b8f23386cf7dcdbc073c51fd1ff5a. Từng cặp cỡ mẫu và tình huống xuất hiện đúng một lần.

| Nhóm dựng | Dòng | Bất đẳng thức đã so trong từng ca có miền | Ca ngoài miền | Thay đổi đầu vào bị từ chối |
|---:|---:|---:|---:|---:|
| 9 | 63 | 20038 | 0 | 6 |
| 40 | 280 | 20122 | 0 | 6 |
| 83 | 581 | 20334 | 0 | 6 |

Trong ca ngoài miền không có đoạn thẳng nào chặn hai phía của PQ. Con số 0 ở cột này chỉ số bất đẳng thức có thể kiểm. Bộ kiểm phải trả về chưa phân định. Ở bốn ca còn lại mỗi điểm có hai cặp hợp lệ, kể cả khi thay đổi mốc tối ưu. Đối soát số hàng với một điểm gốc, 10.000 mẫu lại, lượt bỏ từng nhóm và lượt bỏ từng khối. Việc đối chiếu số lượng chỉ kiểm cấu trúc biên nhận, không tính lại thống kê.

## Có thể kết luận điều gì?

Ca dương và đổi đoạn tối ưu đều cho kết quả bổ trợ như dự kiến. Ca âm, ngoài miền và hằng số đều không tạo kết luận dương. Hai đầu mút đơn lẻ không tạo hệ số mới. Những kiểm tra này phát hiện một số sai sót trong cách dùng cùng tập đối chứng và cùng mẫu. Bộ kiểm và mã đích vẫn chia sẻ hàm lấy mẫu và hàm tính khoảng. Chỉ thử một hệ số dựng, một seed và ba cỡ nhóm. Không xác minh độ phủ danh nghĩa, tính độc lập giữa nghệ sĩ hoặc hiệu quả thực tế. Không có căn cứ đổi ngưỡng hay bỏ cặp so chính.

Chỉ khi có phương án được phản biện và qua R2 mới xem xét khóa trước một hệ số trên bằng chứng phát triển. Nếu cặp đó không có độ dốc khả dụng, báo thiếu kiểm phụ. Không chọn lại cặp bằng điểm của cohort độc lập.

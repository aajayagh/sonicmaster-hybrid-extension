# Screen22 · Phản biện sau phép kiểm theo bản thu

**Qua kiểm kỹ thuật trên bốn bộ mã dựng.** [Thiết kế](SELF_REVIEW_SCREEN22_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen22/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen22/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen22/receipt.json) · [Cách đối chiếu](../../scripts/v38/screen22_worker.py).

## Nếu nhóm nguồn bị đổi nhưng tổng điểm giữ nguyên thì sao?

Gán bảy đoạn của mỗi bản vào các vị trí xen kẽ. Tráo đầu vào, rồi tráo từng bảng trực tiếp theo hoán vị riêng. Sau khi sắp lại mã đoạn, đối chiếu mã nguồn với danh mục ban đầu. Khi dịch dãy nguồn một vị trí, số hàng mỗi bản vẫn bằng bảy. Dùng chữ ký cũ bị từ chối ngay. Tính lại chữ ký cho dãy đã dịch vẫn bị từ chối khi đọc bảng dày và bảng thưa với biên nhận gốc. Cách kiểm này phụ thuộc vào việc bên điều phối đã giữ đúng biên nhận. Nếu cùng một lỗi xảy ra trước khi hai bên băm, phép thử không phát hiện được.

| Danh sách | Nguồn dựng | Đoạn | Giá trị dày | Tra cứu thưa | So thống kê | Từ chối sai lệch |
|---|---:|---:|---:|---:|---:|---:|
| R35 | 11 | 77 | 32.494 | 3.165 | 120 | 11/11 |
| R35 | 40 | 280 | 118.160 | 3.165 | 120 | 11/11 |
| R36 | 11 | 77 | 32.802 | 3.195 | 120 | 11/11 |
| R36 | 40 | 280 | 119.280 | 3.195 | 120 | 11/11 |

Đã kiểm riêng số hàng, cột và tên từng lỗi từ kết quả. Hai giá trị trên mỗi đoạn nhân với số hệ cho 302.736 giá trị dày trên cả bốn ca. Mỗi hệ nhân với 15 thuộc tính cho 12.720 tra cứu, gồm cả thuộc tính vắng. Các hệ dùng lại đầu ra nên không diễn giải số lần tra cứu là cỡ mẫu. Có 141 luật, trong đó hai luật xếp hạng khi hòa và hai luật đổi đích được tính riêng. Phần còn lại dùng chung cài đặt R29.

## Sai số bằng 0 có nghĩa gì?

Sai khác tuyệt đối lớn nhất báo cáo bằng 0 ở cả bốn ca. Cách kiểm độc lập cộng số nguyên theo bản trước khi lấy lại mẫu, so tỷ số gộp, 10.000 lượt ở seed 42 thông qua số mẫu số không xác định và hai đầu khoảng BCa 95%, từng lần bỏ nguồn và cờ đổi phía. Không ghi hoặc kiểm riêng cả 10.000 tỷ số từng lượt. 480 phép kiểm gồm 15 thuộc tính cho tám hệ trong bốn ca, trong đó có trường hợp không ước lượng được khoảng. Hai cách dùng chung bộ sinh số và hàm phân phối chuẩn. Không suy ra sai số làm tròn luôn bằng không khi dùng dữ liệu thực, hoặc mọi hệ đều được kiểm BCa.

Đăng ký e5e8cb9 được xác minh trước khi dựng gói. Phiên CPU riêng tư v1, 18,384 giây trong chương trình, không mạng, không gắn dữ liệu và không thêm quyền. Đã kiểm thứ tự đăng ký, LEASE, ACK, SHA mã từ xa, đầu ra, hai danh sách và nguồn hàm thống kê. Các ca dựng không chứng minh được tính đúng của lỗi âm thanh, SHA nguồn gốc, FAD, phân phối tổng thể hoặc quyền sử dụng. Chưa có đề cử hoặc tập R3. Không cộng vào số vòng chọn hoặc biến thể.

# Kiểm lại ba phiên học bộ lọc phức

**Đã đủ ba bộ tham số riêng để kiểm trên tập phát triển. Chưa có kết luận về hiệu quả.**

[Thiết kế](SELF_REVIEW_R18_DESIGN.md) · [giao thức](../../artifacts/10_extension/v5/post_c3b/r18/protocol.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/r18/training.json) · [đối chiếu](../../scripts/v38/training18.py).

Đối chiếu ba phiên v1 với d783d81, từng gói mã, lệnh đặt chỗ, thời gian xác nhận gửi và mã băm của tệp tham số cục bộ. SHA-256 của bản ghi gộp là 8f1084cf4ae4fc229f970dc6b0c659ed2b692a53a44d8c85ebcd2efe6484bc3e. Tất cả dùng cùng thứ tự mẫu và cùng chính sách mã hóa. Không đưa tệp tham số vào Git.

| Vai trò | Nguồn | Đoạn | Epoch | Bước | Tham số | Lệch kiểm công thức | Giây GPU trong worker |
|---|---:|---:|---:|---:|---:|---:|---:|
| fitphase | 420 | 2940 | 10 | 2100 | 26332 | 1.33720988e-07 | 686.089 |
| fitreal | 420 | 2940 | 10 | 2100 | 26332 | 1.33720988e-07 | 568.669 |
| fitpower | 420 | 2940 | 10 | 2100 | 26332 | 1.33720988e-07 | 469.515 |

## Ý nghĩa của các phép kiểm

Phép kiểm đối chiếu biểu thức tích vô hướng với phổ đã kết hợp trực tiếp trên toàn lô đầu ở cặp hệ số cố định. Sai khác chuẩn hóa dưới ngưỡng 0,00001 ở cả ba lượt. Chúng có chung đầu vào, do đó không phải ba lần xác nhận độc lập. Giá trị nhỏ không kiểm được ảnh hưởng của phép biến đổi ngược, chuẩn hóa lại hoặc xuất PCM24.

fitreal giữ kích thước mảng tham số nhưng tắt khả năng quay pha. fitpower vẫn kết hợp hai tín hiệu phức và dùng đích có pha trong hàm mất mát. Nó chỉ che hai quan sát tương quan chéo ở đầu vào. Không so mức mất mát học để chọn biến thể hoặc suy ra kiểm soát hướng stereo.

Hai quyền tạm được đóng sau khi kiểm các tệp đã giao. Cả hai lần đọc lại trả 403. Tài khoản chủ xác nhận kho 14232926 riêng tư và không còn cộng tác viên. Mọi bước chấm tiếp theo phải giữ đủ đối chứng và quy tắc đã đăng ký.

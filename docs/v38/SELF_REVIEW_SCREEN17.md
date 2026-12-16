# Kiểm riêng thứ hạng và phép ghép theo mã

**Đạt trên sáu trường hợp dựng.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen17/protocol.json) · [Đánh giá thiết kế](SELF_REVIEW_SCREEN17_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen17/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen17/receipt.json).

## Câu hỏi phản biện

Có thể vừa giữ đúng số lần dùng mỗi hệ vừa giao nhầm tất cả các đoạn hay không? Có, trong trường hợp dựng có hòa điểm hoàn toàn ở R1. Cả hai luật R1_matched đều chọn nửa đầu khi xếp hạng toàn tập. Cách sai chia đôi rồi tính lại ngưỡng riêng sẽ dùng nửa sau. Hai nửa đều dài bằng nhau. Danh sách sai khác ghi đúng hai luật này ở mọi cỡ. Không ước lượng tỷ lệ mắc lỗi trên bản ghi thật.

| Danh sách | Nguồn | Đoạn | Hệ | Lần kiểm gắn đoạn với hệ | Dòng khác cho mỗi luật R1_matched |
|---|---:|---:|---:|---:|---:|
| R23 | 12 | 84 | 189 | 31.752 | 84 |
| R23 | 80 | 560 | 189 | 211.680 | 560 |
| R23 | 114 | 798 | 189 | 301.644 | 798 |
| R29 | 12 | 84 | 193 | 32.424 | 84 |
| R29 | 80 | 560 | 193 | 216.160 | 560 |
| R29 | 114 | 798 | 193 | 308.028 | 798 |

## Kiểm độc lập

Sau khi chạy [bộ kiểm](../../scripts/v38/screen17_audit.py), lượt đọc riêng đối chiếu từng hàng từ JSON với số hệ trong hai giao thức gốc, số lượt bằng hai thứ tự nhân số đoạn và số hệ, tên hai luật và đủ 14 ca bị từ chối. Xác minh thứ tự thời gian của đăng ký 2431d8d, LEASE và ACK. Phiên CPU riêng tư v1 khớp mã băm từ API và tệp đã đóng gói. Không gắn nguồn dữ liệu, Internet, GPU hoặc quyền đọc. Thời gian trong chương trình 1,035 giây.

## Điều gì còn thiếu?

Các tham số, đặc trưng và bảng đầu ra đều dựng. Kiểm hoán vị không phát hiện mọi lỗi hệ thống trong mã dùng chung. Sự có mặt của mã băm không chứng minh nguồn gốc nếu bên ghép tự tạo lại biên nhận từ chính tệp cần kiểm. Phải kiểm độc lập danh sách và đầu vào trước khi áp dụng, tính thứ hạng một lần trên tập mới rồi mới chia các cột cần chấm. Không có bằng chứng về lỗi chia lô trong các vòng Val cũ. Không thay kết luận hoặc thêm ứng viên. Chưa mở R3.

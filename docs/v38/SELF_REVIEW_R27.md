# R27 · Phản biện riêng sau khi chiếu miền bất định

**Hai trong bốn dấu dương còn được bảo đảm trong hộp sai số đã đăng ký. Không đề cử.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r27/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_R27_DESIGN.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r27/receipt.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r27/result.json) · [37 trường hợp](../../artifacts/10_extension/v5/post_c3b/r27/projection.csv).

## Lượt kiểm riêng

Đối chiếu Git, giao thức, thời gian cấp phiên, SHA, quyền, biên nhận, CSV và các dòng của [R25](../../artifacts/10_extension/v5/post_c3b/r25/result.json) mà không gọi hàm chiếu. Đủ 37 ứng viên trên hai tập đối chứng. Mỗi tập khớp điểm chính và 80 lần bỏ từng bản. Tổng cộng 5.994 so sánh khớp trong 10⁻⁹. Chương trình trên Kaggle đã kiểm 18 ca dựng và so hai cực trị có nghĩa với nghiệm quy hoạch tuyến tính. Lệch tối đa 5,21 × 10⁻¹⁷ sau làm tròn lên. Biên nhận riêng tư xác nhận một CPU, 12,167 giây trong chương trình, không GPU, không kết nối Internet. Không cấp quyền mới.

## Bốn trường hợp có còn đứng vững?

Với 10.000 mẫu ghép trên 80 bản, mức cực đại chuẩn hóa tại phân vị đã đăng ký bằng 4,157343. Có 9.501 lượt nằm trong ngưỡng, không tọa độ nào chạm sàn mẫu số. Đây là tỷ lệ trên các lượt dùng để lập miền. Không coi đây là độ phủ thực nghiệm trên bản thu mới.

| Hệ | Chênh cùng PQ với X trong tập | Biên dưới | Biên trên | Bảo đảm khớp PQ | Số lần bỏ một bản giữ cận dương và khớp |
|---|---:|---:|---:|---|---:|
| g100k5 | +0,000657 | −0,003449 | Chưa có | Không | 0/80 |
| n100k5 | +0,003340 | +0,000829 | +0,006629 | Có | 80/80 |
| h100k5 | +0,002747 | +0,000067 | +0,024723 | Có | 74/80 |
| f100k5 | +0,000600 | −0,003017 | +0,001668 | Có | 0/80 |

Không thể bảo đảm khớp cho g100k5 tại mọi điểm trong hộp dù có hỗn hợp tại điểm quan sát. Biên dưới của nó chỉ xét các cấu hình khớp được. Với f100k5 luôn có hỗn hợp, nhưng chênh có thể âm. Mọi lần bỏ một bản chỉ dời tâm trên cùng độ rộng. Không lấy tỷ lệ này làm xác suất thành công. Không loại sáu bản làm h100k5 mất bảo đảm.

## Tại sao thêm X lại giúp khớp nhưng không tăng số dấu dương?

Khi dùng cùng hộp sai số cho mỗi cặp cũ, thêm X có thể lấp khoảng PQ không có điểm đối diện. Có 14/37 trường hợp bảo đảm khớp ở tập gốc và 18/37 khi có X. Số cận dương ở cả hai tập bằng hai, cùng h100k5 và n100k5. Không có cận trên được xác định nào âm. Cần tránh kết luận những hệ còn lại kém hơn hay tương đương. Không nhầm thay đổi về bảo đảm với số mẫu bootstrap khớp ở [R25](SELF_REVIEW_R25.md).

## Đánh giá lại điểm yếu

[Hai ứng viên L](SELF_REVIEW_R16.md) đều trượt ngưỡng nhóm. h100k5 trượt tỷ số lỗi clip. n100k5 trượt PQ, airy và boom. Các phép chiếu không bù các vi phạm đó. Nghiên cứu chỉ bổ sung kiểm độ nhạy trên bảng quan sát đã biết. Các góc hộp có thể không tương thích với tín hiệu dùng chung. Hiệu chỉnh theo nhiều tọa độ không xử lý mọi lựa chọn dựa trên Val, quyền dữ liệu hoặc khái quát ra tập mới. Cần ghi các giới hạn này vào bản thảo. Chưa thể chốt V5 hoặc mở R3.

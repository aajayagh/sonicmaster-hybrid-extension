# Screen21 · Giải ghép các dải Mel có khác tổng hàng không?

**Qua phép kiểm kỹ thuật trên tín hiệu dựng.** Chỉ có bằng chứng cho mục tiêu bình phương đã tuyến tính hóa. [Đăng ký ban đầu](../../artifacts/10_extension/v5/post_c3b/screen21/protocol.json) · [Bản chạy](../../artifacts/10_extension/v5/post_c3b/screen21/preflight.json) · [Lý do thay đổi](SELF_REVIEW_SCREEN21_PREFLIGHT.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen21/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen21/receipt.json).

## Phản biện về tính đúng

Đã đối chiếu riêng hai bản ở commit 1fe423a, SHA mã từng tệp đã gắn, thứ tự đăng ký, LEASE, ACK, mã từ xa và đầu ra. Một phiên CPU riêng tư v1, 5,237 giây trong chương trình, không mạng, không gắn dữ liệu, không cấp quyền. Đủ năm phép thử và 24 tổ hợp. Kiểm lại từng điều kiện bằng các trường đo, gồm biên ở cả hai mức. Sai số dưới đây là cực đại trên hai cách giải và 12 tín hiệu. Đối với nghiệm dày, chỉ kiểm khung đầu, giữa và cuối của mỗi ca.

| Đại lượng | Cực đại |
|---|---:|
| Chênh so với giải dày | 6,66134 × 10⁻¹⁶ |
| Phần dư chuẩn hóa | 1,56310 × 10⁻¹⁵ |
| Phần dư sau co công suất 2⁻⁶⁴ | 3,96731 × 10⁻²³ |
| Độ lớn hệ số ở mức nhỏ, dB | 9,69566 × 10⁻⁸ |
| Cận độ lớn ở mức nhỏ, dB | 1,47022 × 10⁻⁷ |
| Sai số khi đổi kênh | 0 |
| Sai số PCM24 so với tín hiệu đã chặn | 1,19209 × 10⁻⁷ |

[Chương trình](../../scripts/v38/screen21_worker.py) kiểm hệ tam đường chéo trên mọi khung. Đối chứng với tổng hàng kiểm phần dư bằng chính mẫu số khi chia, nên riêng phép nhân ngược không loại trừ sai sót xây dựng mẫu số. Kiểm dày lập lại Gram từ toàn bộ ma trận, dùng chung các tam giác. Phép thử hình học ở năm kiểm tra bổ sung giúp phát hiện sai quy ước tần số trong hai cách lập hệ.

## Hiệu ứng lớn đến đâu?

Mức giảm mục tiêu ở từng khung được chia cho mục tiêu khi chưa hiệu chỉnh, có sàn 10⁻²⁴. Không có mức tăng dương ghi nhận so với tổng hàng hoặc không hiệu chỉnh. Mức giảm **lớn nhất** so với tổng hàng là 0,000100236 ở nhiễu ngắn 87 khung, 0,000128559 ở nhiễu dài 2.581 khung và 0,00301377 ở ca đa âm. Hai trường hợp nhiễu vượt yêu cầu ở ít nhất một khung. Không có trung bình theo khung hoặc chênh âm thanh giữa hai nghiệm trong kết quả này. Cả hai cách đều thay đổi dạng sóng so với đầu vào ở hai ca nhiễu. Biến đổi ở ca ngược pha là 1,19209 × 10⁻⁷ dù mono triệt tiêu. Cả hai có hai giá trị quá biên trong ca quá tải. Sai số sau chặn không đo mức méo vì cắt đỉnh.

## Có đáng thử trên nhạc không?

Lợi thế trên lệnh dựng nhỏ và phù hợp [cận lý thuyết](../../learn/v38_61_mel_after_export.md). Hướng có thể kiểm là học hình dạng phổ của bản sạch với cùng dự báo ở hai phép giải. Đo riêng sai số của dự báo, độ khác của lệnh và sai số của tệp sau xuất. Giữ đối chứng không học và các hệ đã đo. Không dùng kiểm này để chọn mức phạt, số dải, ứng viên hay tuyên bố chất lượng. Trước mọi phép đo trên bản thu cần một đăng ký R2 riêng. R35 và R36 vẫn xét trước theo thứ tự. Chưa có xác nhận mới.

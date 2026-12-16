# Kiểm tra qua tổng hợp và PCM24

**Đạt 36 ô kỹ thuật. Không có bảo đảm giữ nguyên ma trận trên đầu ra đã mã hóa.** [Thiết kế](SELF_REVIEW_SCREEN16_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen16/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen16/receipt.json) · [Từng ô](../../artifacts/10_extension/v5/post_c3b/screen16/result.json).

## Kiểm riêng từng điều kiện

Đã kiểm commit đăng ký b6051f9 trước LEASE, mã chương trình v1, tập gắn kèm rỗng, SHA ba tệp liên kết [screen15](SELF_REVIEW_SCREEN15.md) và chỉ hai tệp JSON kết quả trên đường thu. Một CPU, không mạng, không GPU, không cấp quyền, không có mẫu phát triển. Thời gian bên trong phiên 9,608 giây. Đủ 12 tín hiệu dựng và ba cách phân bổ cho mỗi tín hiệu, gồm cỡ dài 1.320.960 mẫu mỗi kênh.

| Điều kiện | Giá trị lớn nhất, làm tròn lên | Trần |
|---|---:|---:|
| Sai lệch tổng công suất từng dải | 1,147 × 10⁻⁷ | 10⁻⁶ |
| Sai lệch ma trận trước tổng hợp với phép chiếu và hệ số hằng | 9,103 × 10⁻⁹ | 10⁻⁶ |
| Trị tuyệt đối hệ số theo dB | 4,000000188 | 4,000001 |
| Đổi kênh rồi hoàn tác | 2,385 × 10⁻⁷ | 10⁻⁵ |
| Dạng sóng khi yêu cầu đồng nhất | 1,491 × 10⁻⁷ | 10⁻⁵ |
| PCM24 so với dạng sóng đã cắt vào miền biểu diễn | 1,193 × 10⁻⁷ | 2⁻²² |

## Có thể lẫn lỗi lượng tử với thay đổi cấu trúc không?

Có. Hàng cuối chỉ so mẫu sau cắt. Ở ca quá tải có hai mẫu vượt biên trong mỗi chế độ. Với phép chiếu, khoảng cách có trọng số tới ma trận nền là 0,000206246 sau tổng hợp và khớp mức, rồi 0,007429594 sau cắt và ghi PCM24. Không thể quy mức tăng này riêng cho lượng tử hóa. Với các xung ngắt không có mẫu vượt biên, khoảng cách 0,000649182 đã xuất hiện ngay khi phân tích lại dạng sóng. Đẳng thức miền hệ số không kéo theo đẳng thức trên âm thanh được tổng hợp lại.

Trong ca dài, khoảng cách sau xuất là 0,001083894 khi không chiếu, 0,000006941 với hệ số hằng và 0,000033897 với phép chiếu. Mức thấp của đối chứng hằng là lý do để giữ nó trong thí nghiệm tiếp theo. So sánh với nền cũng chưa trả lời sai số so với tín hiệu sạch hoặc người nghe thích đầu ra nào. Các khoảng cách sau tổng hợp đã được khóa là mô tả. Không xếp hạng hoặc đổi cách chọn sau khi biết số liệu.

## Quyết định

Có thể chuẩn bị so sánh trên Val theo giao thức riêng. Giữ đủ ba cách phân bổ và cùng đường chuẩn hóa, đo lại ma trận sau xuất so với nền và so với tham chiếu. Tách số mẫu vượt biên khỏi guard clip theo độ phẳng phổ. Chưa chạy thí nghiệm mới trên nhạc, chưa tác động đến R23 hoặc mở R3.

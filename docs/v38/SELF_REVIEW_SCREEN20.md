# screen20 · Kiểm sau khi đảo phép quay và xuất PCM24

**Qua kiểm kỹ thuật. Chưa có phép đo trên nhạc.** Xem [thiết kế](SELF_REVIEW_SCREEN20_DESIGN.md), [giao thức](../../artifacts/10_extension/v5/post_c3b/screen20/protocol.json), [kết quả](../../artifacts/10_extension/v5/post_c3b/screen20/result.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen20/receipt.json).

## Có thể đồng nhất bảo toàn năng lượng và bảo toàn stereo không?

Đã đọc lại 12 ca, ba chế độ và năm phép thử riêng. Mỗi chế độ có 3.526 khối. Sai số năng lượng tương đối lớn nhất trên cả ba chế độ dưới 3,83 × 10⁻¹⁵. Riêng cách chỉ giữ năng lượng, sai số Gram khối có thể tới 0,101808 khi tín hiệu gồm các cụm ngắn. Chuẩn hóa theo vết và dùng sàn như trong đăng ký.

| Sai số cực đại | Giữ năng lượng | Gram trực tiếp | Gram sau quay |
|---|---:|---:|---:|
| Gram khối trước PCM | 0,101808 | 2,68 × 10⁻¹⁵ | 1,55 × 10⁻¹⁵ |
| Gram toàn sóng trước PCM | 0,002995 | 1,76 × 10⁻¹⁵ | 2,18 × 10⁻¹⁵ |
| Đích tích vô hướng | 1,19 × 10⁻¹⁵ | 3,17 × 10⁻¹⁵ | 1,09 × 10⁻¹⁵ |
| Gram sau PCM, ca quá tải | 0,015466 | 0,014932 | 0,014863 |

Đảo phép quay trên sóng ban đầu có sai số đỉnh 2,22 × 10⁻¹⁶. Với cả hai cách giữ Gram có 258 khối hạng một và không khối nào phải trả lại nguồn do suy biến trong 12 ca chính. Kiểm lại mục tiêu bằng vết và định thức độc lập với SVD. Đổi kênh ở hai đầu vào bộ chiếu cho sai lệch nhỏ hơn 2,45 × 10⁻¹⁵. Ở ca wide độ dịch chuyển tương đối của cả ba cách đều trên 0,21 nên không thể giải thích bằng việc trả nguyên đầu vào.

## Kết quả có tồn tại ở tín hiệu nghe thực sự không?

Chưa biết. Ở nhánh quay, ràng buộc cục bộ chỉ đúng sau khi áp lại đúng phép phân tích. Tất cả nhánh có hai mẫu theo kênh bị chặn trong ca quá tải. Dù sai số ghi so với float32 đã chặn chỉ 1,20 × 10⁻⁷ trở xuống, Gram toàn sóng đổi rõ ở ca này. Với hai nhánh ma trận, sai số sau ghi ở các ca không chặn dưới 6,01 × 10⁻⁹. Đó là quan sát mô tả. Không suy ra mức thay đổi ở nhạc, không xếp hạng hai cách chia khối.

Phiên CPU v1 đăng ký tại 2414b46 trước LEASE 06:01:06, ACK 06:01:14, riêng tư không mạng và không tệp gắn kèm. Thời gian trong chương trình 9,693 giây. Đủ 36 ô và năm phép thử. Đối chiếu mã phiên, đầu ra, ngân sách và dấu vết nguồn với screen16. Không trừ các khối im khỏi kiểm bảo toàn. Cần kiểm tra trên đối chứng cùng đề xuất, cùng năng lượng và cùng nội dung trước khi nói đến lợi ích. Không có đề cử hoặc lần xác nhận nào từ dữ liệu dựng.

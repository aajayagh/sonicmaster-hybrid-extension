# Sau tổng hợp, bảo toàn trên hệ số có còn đúng?

**Đăng ký phép kiểm kỹ thuật tiếp theo.** [screen15](SELF_REVIEW_SCREEN15.md) chỉ kiểm hệ số. [Giao thức tiếp theo](../../artifacts/10_extension/v5/post_c3b/screen16/protocol.json) giữ nguyên [phép chiếu](../../scripts/v38/covariance_gain.py) và đưa vào [đường tổng hợp](../../scripts/v38/spatial_gain.py). Không có dữ liệu âm nhạc hoặc tham số học. Giữ công việc này độc lập với R23.

## Kiểm sai lệch ở đâu?

1. So tổng năng lượng mỗi dải với đề xuất và ma trận chuẩn hóa của dải với tín hiệu ban đầu khi còn ở miền hệ số. Cả ba cách phân bổ phải cho cùng tổng năng lượng. Chỉ phương án hằng và phương án chiếu có ràng buộc ma trận.
2. Biến đổi ngược, khớp RMS rồi phân tích lại. Tính khoảng cách trung bình có trọng số năng lượng ban đầu của từng dải. Chuẩn hóa theo vết như trong R17. Tại đây so với tín hiệu trước thay đổi, chưa so với bản sạch.
3. Cắt đỉnh và đi qua FLAC PCM24 trong bộ nhớ, kiểm lỗi mã hóa đối với mảng sau cắt. Phân tích lại các mẫu đã giải mã với chuẩn ban đầu. Báo riêng số mẫu vượt biên đầu vào của bộ mã hóa. Khoảng cách ở phần này chứa cả sai lệch trước đó. Không thể lấy hai khoảng cách vô hướng trừ nhau để suy ra độ lớn riêng của cắt đỉnh.

## Điều gì có thể đánh lừa người đọc?

Đồng thời có nền mono, chỉ một kênh, đối pha, trễ, di chuyển năng lượng, tín hiệu ngắt, điều hòa, nhiễu, im lặng, đồng nhất, cố ý vượt biên và một cỡ đúng độ dài triển khai. Phép hoán đổi kênh phải cho dạng sóng tương ứng. Các tín hiệu dựng và lệnh gain dùng chung cho cả ba chế độ. Không có kiểm định thống kê hoặc suy luận về người nghe.

[Bộ dựng](../../scripts/v38/screen16_worker.py) và [đối chiếu](../../scripts/v38/screen16_audit.py) tách điều kiện kỹ thuật khỏi quan sát sau tổng hợp. Tất cả 36 ô phải qua kiểm tra đầu vào, giới hạn hệ số, năng lượng và điều kiện riêng tương ứng. Phải hiện diện trường hợp cắt đỉnh thật ở cả ba chế độ quá tải. Không dùng các khoảng cách để chọn một chế độ thắng. Dùng một CPU riêng tối đa một giờ, không kho dữ liệu, không mạng, không gắn phiên khác. Chỉ lưu biên nhận và số liệu. Nếu đạt, việc thử tín hiệu thật còn cần đăng ký riêng.

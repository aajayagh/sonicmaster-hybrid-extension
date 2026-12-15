# R21 · Phản biện trước phép đo

**Chỉ balance21 có quyền được xem xét.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) · [cơ sở toán học và tài liệu](../../learn/v38_25_marginals.md) · [phép đổi tỷ lệ](../../scripts/v38/matrix21.py) · [bộ xử lý](../../scripts/v38/method21.py) · [kết xuất](../../scripts/v38/render21.py) · [bộ gộp](../../scripts/v38/summary21.py).

## Vì sao cần một vòng khác?

[R16](SELF_REVIEW_R16.md) cho phép thay cả mức trung bình theo tần số lẫn đường bao năng lượng. [R20](SELF_REVIEW_R20_DESIGN.md) chỉ giữ một tổng biên và học đích khác. Thay cả bộ dự báo và phép chuẩn hóa cùng lúc khiến khó quy chênh lệch cho ràng buộc năng lượng. R21 giữ nguyên bộ dự báo R16 và thay đúng các trục được chuẩn hóa. Chưa có kết quả gộp R18 hay R20 khi khóa đề xuất. Không chọn theo các tệp điểm từng cánh.

| Tổng năng lượng theo từng bin | Theo từng khung | Hệ | Nguồn |
|---|---|---|---|
| Tự do | Tự do | n100k5 | Đã đo ở R16, không chạy lại |
| Cố định | Tự do | band21 | Đối chứng mới |
| Tự do | Cố định | frame21 | Đối chứng mới |
| Cố định | Cố định | balance21 | Ứng viên duy nhất |

Giữ cả hai biên với đề xuất trung bình hai quan sát ở mean21 và đổi dấu lệnh ở inverse21. Nếu một trong hai đối chứng cũng đạt kết quả tương tự, không thể quy lợi ích cho bộ dự báo hay hướng lệnh chỉ từ điểm tuyệt đối. Cận SSIM ghép dương của từng phép so tương ứng và qua phép kiểm chính là điều kiện cần cho diễn giải về thành phần. Đánh giá cả tương tác giữa hai ràng buộc bằng hiệu của hai hiệu trong từng mẫu ghép. Các khoảng của phần này đều là mô tả.

## Có bảo toàn âm sắc hoặc không gian không?

Chỉ ràng buộc hai tổng của bình phương mô đun các hệ số phức một phía, gộp hai kênh trước tổng hợp. Một phân bố năng lượng có thể thay hoàn toàn cấu trúc cục bộ và vẫn giữ cả hai tổng. Dùng chung hệ số biên độ thực dương giữ tỷ lệ giữa hai kênh tại một ô, song không đảm bảo giữ quan hệ toàn băng, độ phẳng phổ hoặc chất lượng. Sau biến đổi ngược còn có khớp mức và mã hóa. [R17](SELF_REVIEW_R17.md) cho thấy ngay cả khi độ rộng tốt hơn, quan hệ phổ vẫn có thể xấu đi.

## Điều gì vô hiệu hóa phép đo?

- Không đạt dung sai trên một đoạn cũng phải giữ kỹ thuật. Không xóa bản thu hoặc quay về dạng sóng nền cho riêng đoạn đó. Lỗi L1 tương đối chuẩn hóa bằng tổng năng lượng, không phải sai số tương đối tối đa từng ô. Có thể sai lớn ở ô rất yếu. Ghi cả cực trị hệ số nhân cuối vì biên ±4 dB chỉ áp dụng cho lệnh trước cân bằng.
- [Kiểm cấu trúc](../../scripts/v38/test_r21_contract.py) không thực hiện số trên Mac. Cần kiểm số trong phiên Kaggle, gồm ma trận có hàng và cột im lặng, đề xuất tách được, một ví dụ tương tác thật và đề xuất sai. Chấp nhận kỹ thuật tách biệt với lợi thế SSIM.
- Một ứng viên, 183 đối chứng, 80 bản thu, 560 đoạn trên cùng Val. Giữ mọi đối chứng kể cả cánh trượt của R15 đến R20, không chấm lại phần đã có. Các mẫu ghép theo nguồn, 10.000 lượt với seed 42. Dùng 95% cho khoảng, ít nhất 9.500 lượt có miền tại phép so chính và cận dưới dương sau tính cả lượt thiếu miền. Kiểm đủ PQ, SSIM, KL và mọi tỷ số đủ mẫu. Không thay đổi ngưỡng hoặc dùng dữ liệu ngoài khi học.
- Tối đa 40 giờ CPU cộng dồn. Không học mạng mới. Ưu tiên R18 và R20. Chỉ khởi chạy sau khi gộp R18 và gửi đủ năm kết xuất R20. Chưa cấp quyền đọc embedding trước khi đóng đủ bốn quyền R20. Gộp sau bằng chứng Git của R20. Nếu trượt, đóng hướng này. Nếu đạt, cần phản biện riêng và xác nhận đăng ký mới.

# Phản biện riêng trước thiết kế R06

**Chưa đủ cho paper ICME.** Đây là lượt tự rà soát riêng của tác vụ chính theo [hướng dẫn ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Chưa có đánh giá của người hoặc tác vụ độc lập bên ngoài. Không có điểm nhận bài ở mốc này.

- Tính mới yếu nếu chỉ đặt M2 sau EnvA0. Cần tách lợi ích của quyết định theo bản khỏi lợi ích do chỉ điều chỉnh tỷ lệ can thiệp. Phải so cả hai cơ chế riêng và hỗn hợp tại PQ bằng nhau.
- Sai số thống kê nguy hiểm nhất là cắt bỏ các lượt không nội suy được. Khóa trước miền giao, ghi cả số lượt thiếu, CI bảo thủ và điều chỉnh đa biến thể. Không dùng đường gấp khúc nối một thứ tự r tùy ý khi PQ không đơn điệu.
- Có thể tính chính xác policy mới từ bản chấm cũ chỉ nếu mỗi đầu ra là một tệp đã đo độc lập. Không nội suy PQ hay embedding của audio mới. Với FAD phải dựng lại tập embedding thực tế theo nguồn trong từng lượt.
- Các khoảng trên 80 nguồn đã dùng nhiều vòng chỉ có ý nghĩa phát triển. Nhóm có ít mẫu, nhạy với một nguồn. Báo cả KTC, số lần đổi kết luận, ca ngoại lai và toàn bộ nguồn. Không dùng Val là xác nhận độc lập.
- Cần đối chứng ngoài họ nếu đưa ra tuyên bố vượt các phương pháp hiện đại. Thiếu kiểm nghe loại trừ tuyên bố người dùng thích hơn. Không có dữ liệu chính thức, chưa được ghi kết luận về Official Test.
- Mốc tiếp theo chỉ được đánh giá theo R2. Phải tạo bản tự phản biện mới trước khi chốt ứng viên. Bài cuối phải kiểm đủ năm bài ICME đã nhận, form, schema và hướng dẫn của năm tương ứng.

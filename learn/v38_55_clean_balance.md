# Dự đoán tỷ số công suất giữa hai thành phần stereo

[R16](../docs/v38/SELF_REVIEW_R16.md) cộng công suất hai thành phần trước khi dự đoán mức. Hai đoạn có cùng tổng có thể có tỷ lệ khác nhau. [R17](../docs/v38/SELF_REVIEW_R17.md) cho thấy ghép kênh ảnh hưởng đến độ rộng. [R18](../docs/v38/SELF_REVIEW_R18.md) dùng bộ lọc phức chung. [R29](../docs/v38/SELF_REVIEW_R29.md) và [R34](../docs/v38/SELF_REVIEW_R34.md) giữ mômen của đầu ra nền, vốn có thể khác mômen của bản sạch. Thử dùng tín hiệu sạch ở phần học để xác định hướng thay đổi cân bằng.

- [Hendel, Rafaely và Kolossa, 2026, §3 và §5.3](https://arxiv.org/pdf/2611.32910) so sánh mặt nạ riêng và chung trong các biểu diễn không gian cho lời nói. Tác dụng phụ thuộc cả phép biểu diễn lẫn cách dùng mặt nạ. Nhạc stereo và đích khôi phục của SC203 khác thí nghiệm đó.
- [Boyd và Vandenberghe, 2004, Convex Optimization, §6.3](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf) trình bày bình phương tối thiểu có điều chuẩn bậc hai. Dùng một hệ số phạt đã ấn định để ổn định khi số đo từ đầu vào và teacher gần đồng tuyến. Giữ hệ số tự do ngoài phần phạt. Nghiệm giải tích cho phép so hai tập biến trên cùng thống kê tích chéo.
- [Wisdom và cộng sự, bản arXiv 2018, tóm tắt](https://arxiv.org/abs/1811.08521) phân biệt tính nhất quán của phổ với các ràng buộc khác. Hệ số sau tổng hợp rồi phân tích lại có thể thay đổi. Đối chiếu tệp xuất là cần thiết.

Đã đối chiếu ba SHA với [danh mục](../docs/v38/source_checks.csv), các mục msp18-spatial, boyd-convex và quant16-consistency.

## Suy dẫn dùng trong R35

Đặt M = (L + R)/√2 và S = (L − R)/√2 cho từng ô phức. Với a = 10^(d/20), nhân M với a, rồi nhân cả hai thành phần với căn của (|M|² + |S|²)/(a²|M|² + |S|²). Tổng công suất của ô được giữ trong số học chính xác. Khi cả hai khác không, log tỷ số công suất tăng d dB. Nếu một thành phần bằng không, phép nhân không thể tái tạo nó. Giữ nguyên ô toàn số không.

Giá trị d là lệnh làm trơn từ một sai khác theo dải đã chặn, có sàn ở cả tử và mẫu. Đồng nhất thức ở cấp ô không bảo đảm đạt tỷ số đích theo dải, giữ độ rộng toàn bài hay giảm sai số SSIM sau tổng hợp. Khi gộp dải, những vùng gần im lặng cũng ảnh hưởng tới sai số trung bình. Chỉ coi tương tác với mức là hữu ích cho sai số cân bằng nếu cận trên của hiệu ghép với hồi quy cộng nhỏ hơn 0. Đây là mô tả phụ. Tách riêng điều kiện chọn, rủi ro chuyển miền và thiếu chứng cứ nghe.

# Phản biện riêng R14 trước khi đo

**Chấp nhận thiết kế như chẩn đoán phát triển. Không cho phép chọn ứng viên.** Xem [lập luận và giới hạn](FEASIBLE_FRONTIER.md), [nguồn](../../learn/v38_17_feasible.md) và [giao thức](../../artifacts/10_extension/v5/post_c3b/r14/protocol.json).

## Câu hỏi đáng kiểm

Một phản biện về R09 là phép chọn biết trước điểm tham chiếu có thể dành hết ngân sách chất lượng cho những đoạn vi phạm guard. Một phản biện về R11 là bao đối chứng có thể sử dụng những đầu mút không đạt tiêu chí. Hai sai khác có thể đi theo hướng ngược nhau. Lập hai chương trình với cùng PQ trong từng lượt và đo riêng từng phần thay đổi. Không thể suy phần chênh lệch tổng hợp từ số hệ đã trượt cổng.

Cố định bốn mức theo R09 và dùng đủ 114 đầu ra cùng luật của R11. Cả bốn mốc đã đạt mọi cổng ở điểm gốc và chính chúng có thể thực hiện bằng cách chọn A0 hoặc k05. Do đó ở điểm gốc cả hai chương trình phải có nghiệm. Không yêu cầu điều tương tự trong mọi mẫu lặp. Mỗi mẫu phải định rõ nguyên nhân thiếu miền. Nếu thuật toán không phân biệt được không có nghiệm với lỗi số thì giữ cổng kỹ thuật.

## Điều có thể bị hiểu sai

- Biên U và H không bao nhau. H có thể dùng dạng sóng ngoài hai hành động của U. Không dùng hiệu âm để bác bỏ mọi bộ chọn. Không dùng hiệu dương để tuyên bố một hệ thực tế đã thắng.
- Xác suất trộn áp dụng cho kỳ vọng của thống kê trên đầu ra rời rạc. Không cam kết bản trộn thực sự hoặc một lần bốc thăm đều đạt cổng. Giữ FAD theo embedding gộp của hệ thật. Không có FAD của nghiệm tối ưu giả định.
- Phép tính cần biết điểm PQ và bản sạch từng đoạn, nên chỉ dùng trong đánh giá. Không xuất trọng số từng đoạn. Không dùng nghiệm làm nhãn học hoặc đưa điểm vào suy luận.
- Việc dùng cả mẫu mà một guard trở nên hiếm không thay tiêu chí ban đầu. Giữ điều kiện đủ mẫu từ điểm gốc. Với mẫu số không dương, ghi thiếu và tính cận bảo thủ cho phần thiếu. Không thay đổi thành viên của 80 nguồn để cải thiện một cận.
- Quy tắc 0,005 chỉ điều phối nghiên cứu tiếp. Không phải ngưỡng nghe, biên tương đương hay luật sửa điểm của vòng đã có. Mục tiêu chính giữ toàn bộ đối chứng chưa ràng buộc của R11. Không thay bằng chênh lệch với đối chứng đã ràng buộc nếu có số thuận lợi.

## Kiểm kỹ thuật

Gói dùng các tệp phân tích đã khóa ở R11 và nguồn gốc của R09. Không dùng máy khác, tệp R12 hoặc R13, quyền mới hay dữ liệu ngoài. Kiểm dấu đối ngẫu cho cả bất đẳng thức và cận hộp, kiểm sai số khi nghiệm nằm sát biên và điều kiện chặt của từng nghiệm. Tập ràng buộc chặt có thể không duy nhất khi có nhiều nghiệm. Hai cách giải dùng chung thư viện HiGHS nên đây là kiểm chéo thuật toán. Không bảo đảm chứng nhận vô nghiệm bằng số học chính xác.

Chỉ kiểm tĩnh và logic đọc biên nhận trước đăng ký. Các phép thử số sẽ chạy trên Kaggle sau đăng ký. Chúng gồm một nghiệm cần ba đối chứng, một bài vô nghiệm và một biến có trọng số bằng không. Cần kiểm riêng một lần nữa trước mọi kết luận. Toàn bộ kết quả R14 vẫn là phát triển. Không cấp quyền R3, không dùng thay phép đánh giá độc lập.

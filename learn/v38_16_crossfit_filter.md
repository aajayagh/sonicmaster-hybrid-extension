# Dự phòng sau R12 · Học hiệu chỉnh ở từng vùng phổ

Phép dự báo rủi ro trên cả đoạn R10 không hơn các luật đã có. R11 điều chỉnh công suất tương đối theo teacher có cả PQ và SSIM thấp hơn hiệu chỉnh tĩnh ở cùng mặt nạ giữ đoạn. Nếu R12 không hơn, không nên thử tiếp bằng cách chỉ thay đổi hình dạng mặt nạ thủ công.

- [Schröter và cộng sự, DeepFilterNet, 2021, §2.2–2.6](https://arxiv.org/abs/2110.05588) tách điều chỉnh bao phổ theo dải khỏi bộ lọc phức. Đây là bài toán giọng nói. Không dùng các số cải thiện ở đó làm giả định cho nhạc.
- [Hu và cộng sự, DCCRN, 2020, tóm tắt](https://arxiv.org/abs/2008.00264) mô hình hóa quan hệ phần thực và ảo trong tác vụ giọng nói. Cần tránh quy mọi mất mát cấu trúc cho riêng biên độ hoặc pha.
- [Luo và Yu, 2022, tóm tắt](https://arxiv.org/abs/2209.15174) khai thác đặc trưng theo dải trong tách nguồn nhạc. Khác với tác vụ master đã trộn của nghiên cứu này.
- [Deng và cộng sự, MPASCNet, 2026, §2.2–2.5](https://arxiv.org/abs/2610.16416) dùng hiệu chỉnh biên độ dạng phần dư và khôi phục pha trong nhạc nén. Không tuyên bố việc học một phần dư phổ là đóng góp mới.

## Câu hỏi thử nghiệm

Trên nguồn huấn luyện, dùng bản kết xuất của từng fold đã bỏ nguồn đó ra khỏi cả khâu chọn epoch. Một mô hình nhỏ dự đoán phần dư log công suất sạch theo dải từ X, S và đầu ra hybrid. Bản sạch chỉ tạo đích khi học. Tách ảnh hưởng định vị theo thời gian và theo dải bằng đối chứng học hiệu ứng trung bình, bỏ đặc trưng chênh lệch theo cặp và dùng bộ dự đoán không phân biệt khung. Cùng đối chứng cường độ, R11, toàn bộ biên cùng PQ và ngưỡng nhóm. Không học PQ, không dùng nhãn suy hao và không dùng bản sạch ở suy luận. Kiểm giao giữa các nguồn của fold và Val trước khi tạo bất kỳ đặc trưng mới nào. Cùng nguồn vào một fold.

Khác biệt giữa crop huấn luyện 5 giây và suy luận trên đoạn dài có thể làm hỏng dự báo. Đặt đặc trưng trên cửa sổ cục bộ có thang thời gian cố định. Không coi dự đoán chéo ở lớp dưới là kết quả đánh giá độc lập của lớp trên. Cần khóa trước cách chuẩn hóa, trọng số theo nguồn, hàm mất mát, giới hạn biên độ, đối chứng và ngân sách. Chưa thực hiện phép đo nào theo hướng này.

# Chuyển quyền quyết định và miền so sánh

Khi bỏ qua nhánh phục hồi, vẫn phải chấm đầu ra teacher. Hệ phát ra một tín hiệu cho mọi đầu vào. Không báo rủi ro chỉ trên phần tự chọn.

- [Geifman và El-Yaniv, 2019, abstract](https://arxiv.org/abs/1901.09192) phân biệt độ phủ và rủi ro. Ngưỡng utility cố định ở SC203 không phải mạng selective được học theo loss của họ.
- [Mozannar và Sontag, 2020, abstract](https://arxiv.org/abs/2006.01862) mô hình hóa quyết định giao cho chuyên gia. Trong SC203, A0 cũng có lỗi. Phải so với tổng chi phí thực tế và điểm của đầu ra thay thế.
- [Angelopoulos và cộng sự, 2022, abstract](https://arxiv.org/abs/2208.02814) nêu điều kiện kiểm soát rủi ro với loss đơn điệu. Guard tỷ số và điểm PQ ở đây không thỏa giả định mặc định. Không gọi khoảng bootstrap là chứng nhận an toàn.
- [Khảo sát seed, 2021, abstract](https://arxiv.org/abs/2109.08203) nhắc nguy cơ chọn seed thuận lợi. Giữ seed gốc và phân biệt biến thiên huấn luyện với sai số theo bài.

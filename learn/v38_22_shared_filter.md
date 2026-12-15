# Bộ lọc phức trên hai quan sát đã căn thời gian

[Code cắt đoạn](../scripts/extension/v4_stage_pilot_kaggle.py) căn S với X trước khi lấy cửa sổ chung. Các tệp 5 giây dùng độ chính xác float16. Pha tương đối có thể mang thông tin về phần teacher thay đổi nhưng cũng có thể phản ánh trễ còn dư. Căn chỉnh một độ trễ chung không khử sai lệch pha phụ thuộc tần số.

- [Mack và Habets, 2019, v3, tóm tắt và §II](https://arxiv.org/abs/1904.08369v3) dùng lọc phức trên lân cận thời gian và tần số cho trích xuất tín hiệu. Chúng ta xét kết hợp hai tín hiệu tại cùng ô, thay vì lấy bộ lọc nhiều tap ở các khung kế cận.
- [Ni và Mandel, 2020, v2, §3](https://arxiv.org/abs/1911.02746v2) nghiên cứu ước lượng pha trong tách lời nói. Bài này gợi ý cần đối chứng giữ khả năng ước lượng mức nhưng tắt phép quay pha.
- [Hsieh và cộng sự, 2024, v1, §2](https://arxiv.org/abs/2401.07882v1) kết hợp mạng nhỏ với bộ lọc Wiener cho tiếng nói nhiều kênh. Không gọi bộ kết hợp dưới đây là nghiệm Wiener tối ưu. Hệ số bị giới hạn và mục tiêu gồm cả sai số log năng lượng.
- [Hendel và cộng sự, 2026, §3 và §6](https://arxiv.org/abs/2611.32910v1) so mặt nạ chung và riêng trong các biểu diễn khác. Với hai đầu vào có ảnh stereo khác nhau, dùng chung hệ số ở hai tai không đảm bảo bảo toàn tỷ số năng lượng.

## Cơ sở phép học

Trong một dải và một khung, viết G(A,B) là trung bình tích liên hợp của A với B, cộng cả hai kênh trực giao, cùng hệ số chuẩn hóa ở mọi tích. Cho H = aX + bS với a, b là hệ số phức vô hướng. Khi đó

$$P_H=|a|^2 P_X + |b|^2 P_S + 2\operatorname{Re}(a^* b G(X,S)),$$
$$P_{H-C}=P_H+P_C-2\operatorname{Re}(a^*G(X,C)+b^*G(S,C)).$$

Bốn số thực từ X và S đủ tính các quan sát cho mạng. Năm số tiếp theo chỉ phục vụ hàm mất mát khi có bản sạch C. Có thể kiểm công thức này với kết quả tính trực tiếp trên phổ trước khi tối ưu. Riêng việc rút gọn biểu thức không tạo thêm thông tin cho mô hình.

## Giới hạn để bác bỏ

Tách vai trò của khả năng quay pha, thông tin tương quan phổ, việc học so với trung bình cố định, và tác dụng bổ sung cho bộ chỉnh R13. Vẫn cần cận dương ở cùng PQ, đủ điểm các thuộc tính, kiểm bỏ từng nguồn và một lần xác nhận mới. Nếu không vượt, đóng họ lọc này. Không thay mức pha hay tỷ trọng theo kết quả phát triển.

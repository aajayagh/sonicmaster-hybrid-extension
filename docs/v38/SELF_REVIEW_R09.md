# R09 · Phản biện giới hạn theo từng đoạn

**Được phép nghiên cứu một bộ dự đoán mới trên tín hiệu quan sát. Không có ứng viên triển khai.** Đánh giá tách biệt theo [trục ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/), không phải kết luận tổng quát hóa.

1. Cận U cho phép biết tọa độ PQ và SSIM trên Val, trộn tùy đoạn và bỏ qua các ràng buộc KL, thuộc tính và khả năng suy ra từ đầu vào. Nó là cận lạc quan cho việc chọn A0 hoặc k05 tại bốn mức PQ. Nó không chặn trên một phương pháp sinh waveform khác, không phải lợi ích đạt được và không chứng minh có mô hình nào lấy được khoảng cách đó.
2. Ở mức t35k5, cận sàng lọc dưới 0,005864 lớn hơn mốc phát triển 0,005. Bỏ từng nguồn, 80/80 hiệu U−H vẫn lớn hơn mốc. Ở t50k5, chỉ 62/80 hiệu làm vậy và khoảng điều chỉnh cắt mốc. Không chọn t50 sau khi xem số. Không có phép bỏ nguồn nào làm hai mức còn lại vượt mốc.
3. Hai quy tắc dựa trên bản sạch đều trượt clip, bản thô trượt thêm bright. Bản có hiệu chỉnh có hiệu cùng PQ dương 0,000155 nhưng vẫn không hợp lệ. Nó dùng bản sạch, trượt guard và không được đăng ký để đề cử. Không biến oracle thành nhãn huấn luyện.
4. Sai khác lớn nhất khi kiểm H với mọi đoạn nối và U với quy hoạch tuyến tính lần lượt là 1,11×10⁻¹⁶ và 3,33×10⁻¹⁶. Điểm 73 mốc có trước không trôi. Kiểm đủ hash, 10.000 lượt theo nguồn, hướng hiệu, quyền riêng tư và sáu trường hợp dữ liệu sao bị cố ý làm sai. Chưa chứng minh độ phủ tại điểm đổi cặp hoặc giới hạn có ràng buộc.
5. Bước sau phải có đặc trưng sẵn ở suy luận, huấn luyện không có PQ, không có lựa chọn theo oracle, không đọc nhãn suy hao và kiểm nguồn hoàn toàn ngoài fold. M3 trước đây đã học rủi ro trên một số đặc trưng. Cần phân biệt mục tiêu, nguồn train và kiểu lỗi trước khi mở thử nghiệm.

# Đóng góp nào còn đứng vững nếu có lỗi stereo?

[Hendel, Rafaely và Kolossa, 2026, §3.2, §5–6](https://arxiv.org/abs/2611.32910v1) đã đối chiếu mặt nạ dùng chung và mặt nạ riêng từng kênh trong tăng cường giọng nói trên các biểu diễn không gian. Bối cảnh là mô phỏng phòng vang và mảng micro. Không thể nhận là phát hiện đầu tiên rằng điểm chất lượng và bảo toàn không gian có thể khác chiều. Cũng chưa có căn cứ chuyển mức tăng trong môi trường đó sang bản nhạc stereo.

[Zang và cộng sự, MMSP 2025](https://doi.org/10.1109/MMSP64401.2025.11324269), [bản v1, §2 và §5](https://arxiv.org/abs/2505.21827v1) bàn về sai khác giữa SI-SDR và Mel-SSIM khi phục hồi nguồn nhạc đã qua nhiều hiệu ứng. Công trình này đánh giá từng nguồn trong bản phối. Nghiên cứu ở đây đánh giá bản phối cuối cùng có teacher theo prompt, dùng một ràng buộc stereo và so với đường biên ở cùng PQ.

[Steinmetz và cộng sự, 2020, §2.3](https://arxiv.org/abs/2010.10291v1) phân tích tính bất biến khi đổi kênh của phổ biên độ tổng và hiệu. [Evans và cộng sự, 2024, §4.1](https://arxiv.org/abs/2407.14358v2) bổ sung mất mát trái phải để xử lý mơ hồ về hướng trong bộ tự mã hóa. Thao tác tách kênh và sự mất hướng trong phép đo biên độ đều có tiền lệ.

## Cam kết về phạm vi

- Điểm có thể bảo vệ ở [R15](../docs/v38/SELF_REVIEW_R15.md) là việc tính cả stereo thay đổi quyết định đối với chính hệ duy nhất vượt biên, sau khi đã kiểm soát PQ và số ứng viên trong vòng. Không khẳng định chất lượng nghe hoặc khả năng chuyển miền.
- [R17](../docs/v38/SELF_REVIEW_R17_DESIGN.md) giúp phân biệt lỗi triệt tiêu trong trung bình với ảnh hưởng của hiệu chỉnh phía sau. Nếu không đủ ba dấu đã khóa, chỉ báo chênh lệch quan sát và giữ mở cơ chế. Nếu có, phép kiểm vẫn chưa tách từng tầng của mạng.
- Hướng tiếp theo đáng xét nếu chưa qua R2 là học một bộ lọc dùng chung giữa hai kênh trên phần sai khác có pha của hai đầu vào. Phải có đối chứng loại thông tin pha, loại một đầu vào và tách riêng ảnh hưởng giữ cùng bộ lọc. Kiểm dữ liệu học về độ trễ trước đăng ký. Không lặp hoặc chỉnh trọng số trung bình của R15.

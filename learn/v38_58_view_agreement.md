# Khi các lần dự đoán nhất trí, có nên hiệu chỉnh nhiều hơn?

Ngày 17/12/2026. Đọc phần tóm tắt, lịch sử phiên bản và tài liệu API dưới đây. Đối chiếu nội dung lưu với [sổ nguồn](../docs/v38/source_checks.csv), các mục trust36-0, 1, 2 và 4.

- Wang và cộng sự, 2018, [arXiv 1807.07356v3](https://arxiv.org/abs/1807.07356v3), Abstract và Submission history (2019). Tác giả phân tích độ biến thiên của phân đoạn ảnh khi biến đổi đầu vào tại thời điểm dự đoán. Câu hỏi chuyển sang âm thanh được là khi hoàn nguyên biến đổi, những phần nào của đầu ra còn nhạy với cách biểu diễn đầu vào.
- Shanmugam và cộng sự, 2020, [arXiv 2011.11156v2](https://arxiv.org/abs/2011.11156v2), Abstract và Submission history (2021). Việc gộp dự đoán có thể làm sai một số trường hợp đã đúng dù độ chính xác chung tăng. Vì vậy cần kiểm từng nhóm suy hao kể cả khi điểm gộp tốt.
- Lakshminarayanan và cộng sự, 2016, [arXiv 1612.01474v3](https://arxiv.org/abs/1612.01474v3), Abstract và Submission history (2017). Bài này đánh giá bất định dự đoán bằng tập hợp mạng. Bốn lần dùng cùng trọng số ở đây phụ thuộc nhau. Không xem độ nhất trí là xác suất đúng hay ước lượng đã hiệu chuẩn.
- [librosa 0.11.0, util.softmask](https://librosa.org/doc/0.11.0/generated/librosa.util.softmask.html), Parameters và Returns, kiểm năm 2026. Công thức dùng tỷ số lũy thừa không âm và quy ước riêng khi cả hai bằng không. Ở đây tích chéo có dấu, do đó phải quy định riêng cách xử lý triệt tiêu và cửa sổ rỗng.

Trong [R15](../artifacts/10_extension/v5/post_c3b/r15/result.json) cả năm phương án trượt stereo dù g100k5 có cận dưới SSIM cùng PQ dương. [R17](../artifacts/10_extension/v5/post_c3b/r17/result.json) tách cách gộp hai thành phần. Cả b100k5 và e100k5 hết vi phạm nhưng cận dưới đều âm. Hai phép thử này chưa tách ảnh hưởng của thời điểm can thiệp khỏi tổng mức hiệu chỉnh.

Đặt bốn phần dư so với A0 đã căn chỉnh là rᵢ, E là tổng bình phương chuẩn của chúng. Khi E dương, (‖Σrᵢ‖²/E − 1)/3 bằng 2Σᵢ<ⱼ⟨rᵢ,rⱼ⟩/(3E). Cauchy cho cận trên 1. Giới hạn dưới là −1/3. Lấy phần dương và cho bằng 0 khi E bằng 0. Hệ số giảm khi các phần dư khác nhau về hướng **hoặc độ lớn**. Bốn dự đoán có thể cùng sai vì cùng lệch so với A0 hoặc cùng checkpoint.

Dùng hệ số này để điều tiết thay đổi từ A0 sang free29. Đối chứng nhân toàn bộ thay đổi của từng đoạn với một hằng số để giữ cùng năng lượng cập nhật trước ép kiểu. Phép so này cô lập tác dụng của phân bố theo thời gian với cùng mức hiệu chỉnh. Nó không giữ cùng PQ hay bảo toàn năng lượng đầu ra. Cần thêm phép so cùng PQ và khoảng tin cậy theo nguồn. Không dùng điểm phát triển nào để chọn ngưỡng cắt mới.

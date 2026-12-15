# Rà thiết kế kiểm năng lượng và độ phẳng

**Kiểm trên ma trận dựng, chưa thử trên âm thanh.** [Cơ sở](../../learn/v38_29_flatness.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen12/protocol.json) · [Bộ giải](../../scripts/v38/frame_contrast.py) · [Phép so](../../scripts/v38/screen12_worker.py).

- Tính đơn điệu chỉ chặt với đề xuất không hằng và hệ số dương. Bộ giải không chia cho biên độ bằng không. Với khung im lặng, một ô, đích phẳng hoặc đề xuất phẳng, yêu cầu giữ nguyên. Kiểm thêm việc triệt tiêu một hệ số chung trong miền log.
- Đối chiếu phép chia đôi với nghiệm Brent vô hướng trên một khoảng tạo độc lập. Kiểm bảo toàn tổng và trung bình log công suất, đổi thứ tự tần số, nhân toàn bộ mức và áp hệ số cho hai kênh phức. Có khung gần phẳng làm độ dốc cần thiết tăng cao. Đặt giới hạn 8 dB bằng độ rộng miền lệnh −4 đến +4 dB của R16. Nếu vượt, giữ nguyên cả khung thay vì chặn từng ô. Đòi hỏi trường hợp đỉnh đổi thành hõm phải kích hoạt nhánh này.
- Dùng sai số 10⁻⁸ cho số thực kép, 10⁻⁶ sau khi ép hệ số biên độ sang float32. Kiểm phát hiện sáu loại dữ liệu không hợp lệ. Không có âm nhạc, điểm phục hồi, nhãn, bước STFT nghịch hay tệp xuất. Chưa biết ảnh hưởng của sự chuyển tiếp giữa khung được chỉnh và khung được giữ nguyên. Không đồng nhất độ phẳng này với trường clip của bộ chấm.
- Một CPU riêng trên tài khoản đã đóng quyền học. Không cấp quyền đọc mới. Đạt kiểm số học không cấp phép chạy trên Val. Cần một giao thức phát triển riêng với đủ đối chứng và tiêu chí trước bất kỳ phép đo thực nào.

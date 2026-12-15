# Biên so sánh có ràng buộc

Điểm R09 là giới hạn lạc quan cho phép nhìn từng đoạn. Phép chọn trực tiếp dựa vào bản sạch còn trượt guard. Cần kiểm cả hai phía của phép trừ nếu buộc đáp ứng mọi điều kiện kỹ thuật. Chỉ phân tích nhóm đã khóa. Không dùng lời giải làm nhãn huấn luyện.

- [Boyd và Vandenberghe, 2004, §4.3, §5.2 và §5.5](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf). Điều kiện tuyến tính trên trọng số của các điểm hữu hạn cho một quy hoạch tuyến tính. Nghiệm khả thi ở bài toán gốc và đối ngẫu cung cấp hai cận giá trị tối ưu.
- [Agarwal và cộng sự, ICML 2018, abstract](https://proceedings.mlr.press/v80/agarwal18a.html). Tối thiểu hóa lỗi của bộ phân loại ngẫu nhiên dưới ràng buộc là tiền lệ về lựa chọn ngẫu nhiên có điều kiện trên kỳ vọng. Ở đây đại lượng và đơn vị đánh giá là bản ghi, không có giả định chung về phân loại.
- [Cotter và cộng sự, ALT 2019, abstract](https://proceedings.mlr.press/v98/cotter19a.html). Số mô hình trong hỗn hợp hữu hạn phụ thuộc số ràng buộc. Không tự giới hạn hỗn hợp ở hai đầu mút khi thêm bất đẳng thức. Không chuyển nguyên định lý của bài này sang xác suất trên mỗi đoạn.
- [SciPy 1.16.2, linprog, mục Returns và Notes, tra năm 2026](https://docs.scipy.org/doc/scipy-1.16.2/reference/optimize.linprog-highs.html), [đơn hình đối ngẫu](https://docs.scipy.org/doc/scipy-1.16.2/reference/optimize.linprog-highs-ds.html) và [điểm trong](https://docs.scipy.org/doc/scipy-1.16.2/reference/optimize.linprog-highs-ipm.html). Đối chiếu dấu của giá biên và phương án giải độc lập. Phiên bản tài liệu khác bản vá 1.16.3 dùng khi đo R09. Ghi phiên bản chạy thực tế và thử điều kiện đối ngẫu trên Kaggle.
- [Fang và Santos, 2016, v2, định lý 3.1](https://arxiv.org/abs/1404.3763v2). Khi tập ràng buộc đang chặt thay đổi, không mặc định khoảng phân vị có độ phủ chính xác. Giữ cỡ mẫu hữu hiệu, số lần ngoài miền và kết quả bỏ từng nguồn.

## Hệ quả

Mẫu số của từng guard chỉ phụ thuộc đầu vào, tập con và số lần lặp của bản ghi. Với mẫu số dương cố định trong từng lượt, ràng buộc tỷ số trở thành tuyến tính theo xác suất chọn đầu ra. Phải tính tổng sai số trước phép chia. Không suy từ cờ đạt của từng thành phần. Cũng không lấy trung bình FAD theo trọng số. So cả biên giữ nguyên đối chứng không ràng buộc để tránh thay đổi phép xét ứng viên sau khi đã xem kết quả.

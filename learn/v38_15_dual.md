# Đối chiếu ở một hệ số cố định

Vấn đề cần giải quyết là đổi đoạn thẳng tối ưu và thiếu miền giao làm khó diễn giải khoảng bootstrap trên biên. Một hướng kiểm bổ sung cho tập độc lập là chọn một hệ số ở phát triển, khóa nó trước khi hình thành cohort, rồi kiểm các hiệu ghép tuyến tính. Cả hai cách phải báo cả khi không thống nhất.

- [Boyd và Vandenberghe, 2004, §5.2.2–5.2.3](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf) trình bày đối ngẫu yếu và mạnh. Một đường thẳng nằm trên mọi mốc sẽ nằm trên mọi tổ hợp lồi. Cùng hệ số phải áp dụng cho mọi đối chứng.
- [Fang và Santos, 2016, v2, định lý 3.1](https://arxiv.org/abs/1404.3763v2) giải thích rủi ro của bootstrap thông thường khi ánh xạ có đạo hàm theo hướng. Không suy ra bootstrap luôn sai. Việc đổi cặp cực đại là lý do cần kiểm thêm.
- [Berger và Hsu, 1996, tóm tắt và bản ghi DOI](https://doi.org/10.1214/ss/1032280304) dùng nguyên tắc intersection–union trong một bài toán khác. Chứng minh cho trường hợp SC203 ở ghi chú kèm theo. Không mượn kết quả thực nghiệm của công trình đó.
- [Chernozhukov, Chetverikov và Kato, 2018, bản v6, tóm tắt](https://arxiv.org/abs/1312.7614v6) nghiên cứu kiểm định nhiều bất đẳng thức khi số điều kiện có thể lớn hơn số quan sát. Không đánh đồng kiểm định toàn cục với khoảng đồng thời cho từng hệ.

Áp dụng cho câu hỏi phụ chỉ sau đăng ký. Không thay bootstrap theo nguồn, biên cùng PQ hoặc ngưỡng nhóm đã khóa. [Chứng minh và giới hạn](../docs/v38/FIXED_SLOPE_CHECK.md).

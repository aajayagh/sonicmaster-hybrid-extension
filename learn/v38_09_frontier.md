# Phạm vi suy luận trên biên

Cần tách hai tập phương án khác nhau. Một hỗn hợp chọn luật với xác suất chung cho cả bộ. Một giới hạn lạc quan hơn cho phép xác suất tùy từng clip và biết trước điểm tham chiếu. Biên của tập thứ hai chỉ giúp chẩn đoán dư địa. Không dùng nó chấm tính khả thi của đầu ra thật hoặc train.

- [Boyd và Vandenberghe, 2004, Convex Optimization, §2.1 và §4.3](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf) trình bày bao lồi và chương trình tuyến tính. Lấy tổng có trọng số của các đoạn cho miền đạt được khi cho phép ngẫu nhiên từng clip. Đối chiếu hai cách giải ở mức điểm để bắt lỗi.
- [Provost và Fawcett, 2000, §3.1](https://arxiv.org/abs/cs/0009007) xét cách chọn phân loại trên bao lồi ROC khi điều kiện vận hành thay đổi. Hai trục của bài nhạc khác hẳn. Không nhận phép nội suy đoạn thẳng là phát minh.
- [Fang và Santos, 2014, Theorem 3.1](https://arxiv.org/abs/1404.3763) chỉ ra điều kiện cho bootstrap chuẩn trên ánh xạ khả vi theo hướng. Biên có thể đổi cặp cực đại. Chưa xác lập các giả thiết để tuyên bố độ phủ danh nghĩa ở điểm gãy. Dùng phân vị như kiểm sàng lọc phát triển, không diễn giải kết luận âm thành bằng chứng tương đương.

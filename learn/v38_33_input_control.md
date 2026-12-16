# Đưa đầu vào suy hao vào tập so sánh có thể thay đổi điều gì?

Một lựa chọn luôn có sẵn trong triển khai là trả lại tín hiệu X. Tập đối chứng phát triển trước đây gồm các bộ phục hồi và luật chuyển mạch. Đã biết chỉ số trung bình của X từ C3b. Câu hỏi còn thiếu là hiệu quả khi được phép chọn X với cùng một xác suất cho mọi đoạn.

- [Boyd và Vandenberghe, Convex Optimization, 2004, §2.1.4 và §4.3](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf). Với hai kỳ vọng hữu hạn, xác suất không tùy đoạn cho các tổ hợp lồi. Khóa một hoành độ rồi tối đa hóa tung độ cho điểm trên biên trên. Tại hoành độ khả thi, một đỉnh hoặc một cạnh là đủ. Trùng hoành độ thì lấy tung độ lớn hơn.
- [Provost và Fawcett, 2000, Định lý 7](https://arxiv.org/abs/cs/0009007). Tiền lệ trong phân loại là chọn ngẫu nhiên giữa hai hệ trên cùng cạnh. Ở đây chỉ có tính tuyến tính của kỳ vọng là chung. Không suy diễn kết quả phân loại cho phục hồi nhạc.
- [Blau và Michaeli, CVPR 2018, Định lý 1](https://openaccess.thecvf.com/content_cvpr_2018/papers/Blau_The_Perception-Distortion_Tradeoff_CVPR_2018_paper.pdf). Định lý về bài toán tối ưu trên phân phối có điều kiện cần giả thiết về hàm đo phân phối. Hai trị trung bình PQ và SSIM trên Val không đủ để nhận dạng giới hạn phổ quát của phục hồi nhạc.
- [Fang và Santos, bản arXiv 2014, Định lý 3.1](https://arxiv.org/abs/1404.3763). Khi nghiệm cực đại đổi cạnh hoặc nhiều cạnh hòa nhau, không mặc định phân vị bootstrap chuẩn có độ phủ danh nghĩa. Giữ cách sàng lọc cũ để kiểm độ nhạy.

Trên cùng lượt đã có đoạn thẳng đi qua PQ đích, thêm X chỉ có thể giữ hoặc nâng mức SSIM đối chứng. Vì vậy khoảng cách ứng viên trừ đối chứng không thể tăng. Nhưng số lượt có đoạn thẳng khả thi có thể tăng. Nếu trước đó dùng giá trị phạt cho lượt thiếu, cận dưới có thể tăng khi có thêm hỗ trợ. Phải báo riêng thay đổi trên phần giao và số lượt mới khả thi.

[R25](../docs/v38/SELF_REVIEW_R25_DESIGN.md) dùng lại toàn bộ thứ tự cũ, giữ xác suất độc lập với nội dung. Tuyệt đối không nội suy mẫu sóng hay lấy trung bình FAD giữa các hệ. X có phép tính FAD gộp riêng từ embedding sạch và suy hao.

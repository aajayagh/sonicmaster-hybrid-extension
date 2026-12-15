# Điều biến theo thời gian và giới hạn của phép đo

Một đoạn có thể rất giống X cả khi còn dư âm. R07 cho thấy trọng số theo độ giống không hơn mốc utility. Giả thuyết tiếp theo là A0 khôi phục biến động nhanh bị nhòe. Đo chênh lệch nhịp điều biến giữa hai tín hiệu sẵn có để xem lúc nào nên giữ A0. Không gán sự khác biệt này thành nhãn reverb hoặc thời gian vang.

- [Santos, Peters và Falk, 2013, tóm tắt JASA](https://doi.org/10.1121/1.4805886) so sánh năng lượng điều biến dải cao và thấp trên tín hiệu ngoài lời nói, gồm nhạc cụ đơn và hòa tấu. Đây là căn cứ xem xét vùng trên 20 Hz. Không lấy kết quả của họ làm ngưỡng cho SC203.
- [Falk, Zheng và Chan, 2010, IEEE TASL](https://doi.org/10.1109/TASL.2010.2052247) nghiên cứu đánh giá lời nói trong điều kiện có vang. [SRMRpy, hàm srmr, mã truy cập 2026](https://github.com/jfsantos/SRMRpy/blob/master/srmrpy/srmr.py) triển khai năng lượng trên dải điều biến. Phương pháp thử ở đây dùng chênh lệch của hai tín hiệu nhạc và phổ Mel. Không gọi nó là SRMR.
- [Xiong, Goetze và Meyer, 2015, phần đặc trưng](https://arxiv.org/abs/1510.04620) xét điều biến phổ thời gian để ước lượng T60 và tỷ lệ trực tiếp trên vang trong lời nói. Đổi sang nhạc, nhịp trống và méo do thuật toán có thể làm đổi dấu. Vì vậy phải giữ đối chứng đảo chiều và một biến, không lựa chiều sau khi chấm.

Dùng trung vị qua các dải để giảm ảnh hưởng của một dải có cymbal. Không lọc theo tên thể loại hay nhãn. Đăng ký phép đổi từ dB trước khi lấy đặc trưng và so với toàn bộ r07.

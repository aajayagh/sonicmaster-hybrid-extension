# Học phân bố năng lượng theo thời gian trong mỗi dải

[Phản biện R16](../docs/v38/SELF_REVIEW_R16.md) nêu một trở ngại. Dự đoán mức tuyệt đối tốt hơn theo SSIM cùng PQ vẫn có thể sai màu phổ. [Phân tích nồng độ](../docs/v38/SELF_REVIEW_R19.md) cũng cho thấy rủi ro thiết kế luật theo riêng một bản thu. Cần một ràng buộc không đọc thống kê đánh giá của từng bài.

- [Wang và cộng sự, 2016, tóm tắt](https://arxiv.org/abs/1607.05666) dùng điều khiển mức và nén động cho nhận dạng từ khóa ở các mức tín hiệu khác nhau. [Lostanlen và cộng sự, 2019, IEEE Signal Processing Letters](https://doi.org/10.1109/LSP.2018.2878620) đặt câu hỏi về cách chuẩn hóa năng lượng theo kênh. Đây là tiền lệ về biểu diễn đầu vào. Chuẩn hóa năng lượng trong từng dải chưa giải quyết việc tổng hợp lại dạng sóng.
- [Zeghidour và cộng sự, 2021, tóm tắt](https://arxiv.org/abs/2101.08596) học biểu diễn âm thanh cho phân loại trên nhiều miền. Ở đây giữ phân hoạch tần số cố định để kiểm trực tiếp ràng buộc và đóng góp của phép học.
- [Uriostegui-Hernandez và cộng sự, 2025, tóm tắt](https://doi.org/10.3390/app15063038) tìm cộng hưởng bằng cách so cực đại trong dải với một đường ngưỡng và sửa qua các bộ lọc IIR. Khác biệt có thể kiểm ở đây là giữ nguyên tổng năng lượng của từng bin trước tổng hợp.
- [Wisdom và cộng sự, 2019, tóm tắt](https://arxiv.org/abs/1811.08521) nhắc đến nhất quán của STFT. Cần giới hạn mệnh đề bảo toàn ở tensor trước biến đổi ngược. Phép chồng khung, chuẩn hóa và lượng tử hóa có thể làm thay đổi phổ khi đo lại.

## Hai phép kiểm tách biệt

Lấy phân bố thời gian của năng lượng sạch trong từng dải làm đích. Tối thiểu hóa nửa bình phương khoảng cách Euclid giữa các căn bậc hai của hai phân bố, tức bình phương khoảng cách Hellinger. Với một dải có năng lượng dương, nhân toàn bộ năng lượng dải đó với một hằng số dương trước chuẩn hóa không đổi phân bố, trừ tác động sàn ổn định số. Mô hình không phải dự đoán cân bằng mức tuyệt đối giữa các dải. Thời gian tích lũy ở huấn luyện và đánh giá khác nhau. Một proxy sai có thể làm giảm chất lượng dù khoảng cách ở train giảm.

Cho Z là phổ stereo của đầu ra nền, g là lệnh nhân biên độ dương theo thời gian cho từng bin. Với mỗi bin có tổng năng lượng dương, chọn h = g nhân căn bậc hai của tỷ số tổng năng lượng Z trên tổng năng lượng gZ, cộng theo thời gian và hai thành phần. Khi đó tổng năng lượng hZ bằng tổng năng lượng Z theo định nghĩa. Bin bằng không giữ nguyên. Hệ số h dương giữ tỷ lệ phức giữa hai thành phần tại một ô có mẫu số khác không. Không khẳng định giữ tỷ số toàn bài hoặc tỷ số sau tổng hợp.

So với lệnh g không chuẩn hóa để tách tác dụng của ràng buộc. So với trung bình hình học của hai phân bố không có mạng để kiểm tác dụng của mô hình. Hai đối chứng cùng số tham số chỉ nhận một loại quan sát khi dự báo. Cả năm hệ chỉnh cùng một tín hiệu paired. Giữ toàn bộ đối chứng đã đăng ký và kiểm từng điều kiện trên kết quả xuất. Không dùng nhãn, PQ, dấu hiệu định danh hoặc ngưỡng khớp riêng bài để học.

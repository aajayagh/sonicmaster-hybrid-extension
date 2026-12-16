# Nghệ sĩ xuất hiện ở nhiều tập

- [Sturm, arXiv 1306.1461v2, 2013, §2.3 và §4](https://arxiv.org/abs/1306.1461v2) tách lặp bản thu, người biểu diễn và phiên bản khi kiểm GTZAN. Tác động báo ở đó thuộc phân loại thể loại. Không dùng độ lớn hoặc chiều tác động ấy cho phục hồi.
- [MTG-Jamendo, mã tách tập năm 2019, hàm _split_artists và ánh xạ bài về nghệ sĩ](https://github.com/MTG/mtg-jamendo-dataset/blob/cafd8e20c265ed84f1e61f1c875327971f43a62f/scripts/data_split.py#L34-L108) chia trên mã nghệ sĩ. Tên hiển thị chưa cho phép làm điều đó chính xác. [Bản ghi thay đổi](https://github.com/MTG/mtg-jamendo-dataset/commit/0b2d00735e04e7adb7a85ef336fdb472317f4309) đề ngày 02/05/2019.
- [Koh và cộng sự, ICML 2021, WILDS, tóm tắt](https://proceedings.mlr.press/v139/koh21a.html) nêu nhiều dạng dịch chuyển tự nhiên giữa quần thể dùng học và đánh giá. Tên nghệ sĩ trùng giữa hai tập chưa xác lập dịch chuyển, rò rỉ âm thanh hay mức độ phụ thuộc.

Một tên có thể ứng với nhiều nghệ sĩ và một nghệ sĩ có thể có nhiều tên. [Kiểm liên thông](../docs/v38/SELF_REVIEW_CREDIT_LINKS.md) gộp qua tất cả liên kết tên hay mã quan sát được, kể cả đường qua tập học. Nếu mỗi nhóm có tên chỉ đóng góp một bản Val thì lấy mẫu theo nhóm này vẫn lấy từng bản. Chia lại dữ liệu sau khi có điểm không giải quyết được việc mô hình đã học từ tập ban đầu.

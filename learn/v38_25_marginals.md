# Giữ hai phân bố năng lượng khi sửa cấu trúc phổ

[R16](../docs/v38/SELF_REVIEW_R16.md) cho phép lệnh chỉnh mức thay đổi đồng thời cấu trúc cục bộ, màu phổ trung bình và đường bao năng lượng. [R20](../docs/v38/SELF_REVIEW_R20_DESIGN.md) giữ tổng năng lượng theo từng tần số nhưng dùng một bộ dự báo và đích học khác. Chưa có kết quả gộp R18 hay R20 khi lập giả thuyết này. Có thể tách riêng vai trò của hai tổng biên, với cùng đề xuất mức và cùng dạng sóng nền.

## Tiền lệ và giới hạn

- [Idel, 2016, Định lý 3.1 và Thuật toán 3.2](https://arxiv.org/pdf/1609.06349#page=5) nêu điều kiện tồn tại phép đổi tỷ lệ theo hàng và cột cho ma trận không âm có tổng biên cho trước. Có thể dùng chính ma trận năng lượng ban đầu làm nhân chứng vì đề xuất hữu hạn, dương nên không thay đổi các ô bằng 0. Điều này không đảm bảo đạt dung sai sau một số bước cố định.
- [Cuturi, 2013, tóm tắt](https://arxiv.org/abs/1306.0895) dùng đổi tỷ lệ ma trận để tính vận tải có điều chuẩn entropy. Ở đây các ô vẫn gắn với cùng hệ số phức. Phép đổi tỷ lệ không chuyển pha hoặc tính khoảng cách giữa hai bản thu.
- [Peyré và Cuturi, 2018, bản cập nhật 2020, tóm tắt](https://arxiv.org/abs/1803.00567) khảo sát các thuật toán vận tải tối ưu. Cần phân biệt mục tiêu tối ưu trên một ma trận với kết luận thực nghiệm trên tín hiệu.
- [Wisdom và cộng sự, 2019, tóm tắt](https://arxiv.org/abs/1811.08521) nêu vấn đề nhất quán STFT. Không tuyên bố giữ năng lượng khi phân tích lại tệp xuất. Các biên thuộc phổ một phía, không áp hệ số hai cho các tần số ở giữa. Vì vậy tổng theo khung không đồng nhất với năng lượng miền thời gian.

## Lập luận và phép kiểm

Đặt $E_{ft}=\sum_c |Z_{cft}|^2$ cho phổ phức stereo của paired và $Q_{ft}=E_{ft}g_{ft}^2$ với $g>0$ là đề xuất R16. Giữ nguyên tổng theo hàng và cột của $E$. Trong các ma trận không âm thỏa cả hai biên, cực tiểu hóa $\sum_{ft}(P_{ft}\log(P_{ft}/Q_{ft})-P_{ft}+Q_{ft})$ trên hỗ trợ của $E$. Nhân tử Lagrange cho $P_{ft}=u_fQ_{ft}v_t$. Tính lồi nghiêm ngặt trên phần dương cho nghiệm ma trận duy nhất. Các thừa số có thể không duy nhất. Đặt các hàng và cột im lặng bằng 0, không bơm năng lượng nền. Cùng một thừa số biên độ dương nhân vào cả hai kênh.

Nếu $g^2$ chỉ gồm tích của một hệ số theo tần số với một hệ số theo thời gian thì $E$ thỏa điều kiện dừng. Với bốn ô dương tạo thành hình chữ nhật, tỷ số tích hai đường chéo của $P$ bằng tỷ số của $Q$ do các thừa số hàng và cột triệt tiêu. Hai tổng biên giống nhau vẫn cho phép đổi cấu trúc bên trong. Đây là dự đoán kiểm được trên ví dụ dựng, không suy ra SSIM nhất thiết tăng.

Phép thử chính so với toàn bộ biên đã đăng ký. Phân tích phụ dùng bốn ô cùng đề xuất. Giữ cả hai biên, chỉ biên tần số, chỉ biên thời gian và bỏ cả hai. Ô cuối dùng n100k5 đã đo. Đảo chiều đề xuất hoặc thay bằng trung bình hai quan sát cho hai đối chứng nữa. Kiểm đủ từng bản thu, không học theo PQ, nhãn suy hao hay nguồn từng đảo quyết định. Nếu không qua, đóng cách kết hợp này.

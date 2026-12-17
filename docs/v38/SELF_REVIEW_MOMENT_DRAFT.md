# Phản biện riêng cho bản thảo đến R34

**Dự đoán reject ở ICME.** Bản thảo có ví dụ định lượng cho một rủi ro khi chọn đối chứng. Chưa biết kết luận có lặp lại trên bản thu mới. Không đủ căn cứ chốt cấu hình, đề cử cho xác nhận hoặc tự chấm đạt R6.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn số](paper/SOURCE_MAP.md) · [R30](SELF_REVIEW_R30.md) · [R34](SELF_REVIEW_R34.md) · [Đối chiếu năm bài đã nhận](ICME_COMPARISON_UDMGQ.md)

## Đóng góp khoa học nằm ở đâu?

Thêm đối chứng không thể làm giảm SSIM tối ưu của hỗn hợp ở một PQ đã ghép được. Sự đơn điệu này có thể chứng minh từ định nghĩa. Câu hỏi thực nghiệm là mức độ thay đổi, khi nào dấu đảo và khi nào người đọc nhầm mất miền hỗ trợ với thất bại trước một hệ tốt hơn.

- Bảng 6 giữ nguyên hệ số hiệu chỉnh của họ mở rộng. Khi chỉ thêm X, số ứng viên luôn ghép được tăng từ 17 lên 21. Khi dùng mọi đối chứng, số này lên 30 trong 42, đồng thời số cận dưới dương giảm từ hai xuống không. 12 ứng viên còn lại vẫn ghép được tại điểm quan sát. Không gọi các trường hợp chưa bảo đảm có nghiệm là đã thất bại ở mọi PQ.
- Bảng 64 cho thấy hai điểm đổi dấu mà vẫn ghép được trong cả miền. Cận trên của h100k5 âm. Khoảng của n100k5 chứa 0. Không thể nói cả hai đều thua có ý nghĩa hoặc quy kết cho một đối chứng duy nhất. Bảng 59 xét câu hỏi khác, mất nghiệm của cặp gốc trong mẫu bootstrap dù vẫn có thể tìm cặp khác.
- Bảng 73 là một phép kiểm chống diễn giải quá mức. Thêm hai đối chứng làm đổi dấu điểm của lapped34. Cận dưới đã âm từ trước. Kết luận chọn giữ nguyên, cả 10.000 lượt đều có nghiệm với 205 và 207 đối chứng. Chỉ đánh giá lapped34. Không chuyển sang chọn energy34 dù nó cao hơn ở cả hai trục tại điểm quan sát.

## Có thể suy ra lợi ích về âm thanh không?

Sai số mômen trên cửa sổ sau xuất giảm khi tham chiếu nền và tăng khi tham chiếu sạch. Bảng 75 dùng mẫu số riêng cho mỗi tham chiếu. Tối ưu ma trận trong tọa độ đã xoay không bảo đảm giữ đặc trưng sau chồng cửa sổ, đổi hệ tọa độ, chặn biên và lượng tử hóa. Thiếu đối chứng chỉ giữ năng lượng trên khối rời để tách tương tác. Chưa có người nghe. Tỷ số clip ở nhóm gắn nhãn dùng sai số độ phẳng phổ. Số mẫu bão hòa không trả lời câu hỏi này.

Bảng 74 báo hiệu FAD từ embedding gộp trong từng lượt. Với A0, phân vị [−0,075867, −0,053978] bao điểm −0,055403. Mục 38.1 tách tâm giả trị −0,040403 và khoảng t [−0,052577, −0,028228] khi bỏ nhóm. Khoảng thứ hai không bao điểm đầu tiên. Không chọn cách cho độ lớn thuận lợi hơn. Cả hai đều ngoài điều kiện đề cử.

## So với năm bài ICME 2026

Phạm vi, nguồn DOI, phiên bản và bảng gốc nằm trong [hồ sơ đối chiếu](ICME_COMPARISON_UDMGQ.md). Đây là đánh giá lại khoảng cách của bản mới, không xếp hạng chéo các tác vụ.

| Công trình | Điều cần chứng minh thêm ở V38 |
|---|---|
| SongFormer | Kiểm trên nguồn mới, khóa trước phép so và điều kiện lặp lại, kiểm phụ thuộc nghệ sĩ và độ nhạy seed. |
| GAANet | Chỉ ra phần cải thiện do kiến trúc hoặc phép chiếu so với đối chứng có cùng chi phí. Tách thời gian suy luận khỏi chấm và phân tích. |
| SenSE | Kiểm hỏng nội dung âm nhạc ngoài SSIM đơn kênh. Bốn bảng mômen không đo mất nốt hoặc đổi nhạc cụ. |
| AudioMoG | Ghép cùng PQ dự đoán chưa bảo đảm ngang chất lượng cảm nhận. Chưa có đánh giá nghe. |
| Robust Generative Audio Quality Assessment | Cần kiểm khả năng chuyển miền của kết luận khi tiêu chuẩn ghép cũng có thể đổi độ chính xác theo miền. |

## Tự chấm và điều kiện đi tiếp

Phù hợp chủ đề khá, độ mới trung bình, kỹ thuật khá trong miền đã đo, thực nghiệm ngoài mẫu yếu, trình bày trung bình, tái lập trên máy hiện tại tốt. Tin cậy cao về quyết định chưa đạt. Phần phương pháp vẫn dày ký hiệu. Nghiên cứu tới cần tạo dự đoán có thể bác bỏ, phân biệt lợi ích của một đối chứng mới với lợi ích chỉ nhờ có thêm mức PQ. Đăng ký trước và giữ toàn bộ đối chứng, kể cả kết quả bất lợi. Chưa có phiếu chấm ICME 2027 đã kiểm, nên đây là tự chấm giữa kỳ.

Đã xem sáu trang chính và trang 21–28 phụ lục. Phần văn bản trích từ 27 trang đầu phụ lục khớp lần dựng 01 sau sửa cuối. Ba lần dựng cách ly 04–06 trùng byte, 143 từ trong tóm tắt, 25 trích dẫn, 24 CSV, 142 tệp sinh và 368 tệp nguồn lưu đã đối chiếu. Chưa đối chiếu được SHA của lớp gốc. Còn cảnh báo epstopdf khi tắt shell escape và trang 9 phụ lục chỉ gồm bảng. Xem [hướng dẫn tái lập](REPRODUCE.md).

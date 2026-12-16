# Phản biện bản có kiểm tra ghép lại đối chứng

**Dự đoán reject tại ICME.** Đây là lượt đọc riêng sau khi dựng bản có Bảng 59. Mức tự chấm dựa trên [hướng dẫn kỳ 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Chưa xác minh phiếu thật 2027. Chưa đủ điều kiện lập SELF_REVIEW_FINAL.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn số](paper/SOURCE_MAP.md) · [Kết quả R33](SELF_REVIEW_R33.md) · [Bản trước](SELF_REVIEW_SHAPE_DRAFT.md).

## Nếu chỉ đọc trang 6 thì có hiểu sai không?

Dòng kết quả cho shape23 nói rõ đây là kiểm tra sau khi biết kết quả. Trong 2.224 lượt dương khi giữ hỗn hợp nhưng không dương khi ghép lại, 2.208 lượt không thể dùng hai đầu mút cũ để đạt PQ đích. Con số này không phải tỷ lệ thất bại trên nhạc mới. Nó mô tả các mẫu lại từ cùng 80 bản. Bằng chứng mạnh nhất chỉ là sự khác nhau giữa hai phép so trong một trường hợp sát biên.

Đối chiếu độc lập các ô trong [Bảng 59](paper/generated/r33_rematch.tex) với [bảng gốc](../../artifacts/10_extension/v5/post_c3b/r33/gap_intervals.csv) và [phân nhóm](../../artifacts/10_extension/v5/post_c3b/r33/gap_partition.csv). Mỗi phương pháp tính khoảng đều có cận dưới dương khi giữ hỗn hợp và cận dưới âm khi ghép lại. Hai cách tính trên cùng một mẫu không tạo bằng chứng độc lập. So trực tiếp với sum23 và đóng băng hỗn hợp đều cho phép PQ lệch. Chỉ tiêu quyết định của R23 vẫn là cận phân vị sau ghép lại toàn bộ.

## Có thể giải thích bằng riêng việc đổi cặp tối ưu không?

Không. Khi hai đầu mút có PQ khác nhau và bao quanh đích, trừ hai tổ hợp tuyến tính cho đúng số hạng độ dốc nhân với chênh PQ. Phần tăng thêm của đối chứng khi mở rộng tập cặp không âm vì tập lớn chứa cặp cũ. Công thức không áp dụng khi PQ hai đầu bằng nhau. Dòng cuối §33.3 xử lý riêng trường hợp này và trường hợp đích ngoài miền. Có 5.120 lượt giữ được cặp cũ ở cùng PQ. Khoảng trên nhóm đó có điều kiện. Không cộng các cận khoảng hay gán toàn bộ 7.995 lần đổi cặp cho việc đảo dấu. Chỉ 16 lượt thuộc nhóm còn lợi thế sau đổi tỷ lệ và mất lợi thế sau khi mở rộng tập đối chứng.

## Đối chiếu năm bài đã nhận

Đọc theo [hồ sơ đã kiểm](ICME_COMPARISON_UDMGQ.md), đối chiếu câu hỏi và cách kiểm soát sai số. Các tác vụ khác nhau nên không xếp hạng chung bằng điểm số.

| Bài ICME 2026 | Tiêu chuẩn đối chiếu | Đánh giá bản có R33 |
|---|---|---|
| SongFormer | Thử trên dữ liệu tách biệt, nhiều lần khởi tạo | Phân tích lại cùng 80 bản không xử lý phụ thuộc vào tập đã dùng để phát triển hoặc biến thiên giữa lần train |
| GAANet | Tháo thành phần và kiểm ngân sách | Tách được đóng góp của thay tỷ lệ trong miền có nghiệm. Thiếu đối chiếu chi phí suy luận độc lập thời gian chấm |
| SenSE | Kiểm giữ nội dung bên cạnh chất lượng | SSIM và sai lệch stereo chưa chứng minh giữ đúng nốt và nguồn âm |
| AudioMoG | Đối chứng cùng ngân sách và kiểm cảm nhận trong bản tác giả | Cùng PQ trung bình chưa xác lập cùng chất lượng người nghe. Không có phiếu nghe |
| Robust Generative Audio Quality Assessment | Độ tin cậy khi đổi miền | Chưa kiểm PQ và đối chứng cùng mức trên nguồn độc lập |

## Điểm tự chấm giữa kỳ

| Tiêu chí | Đánh giá | Căn cứ |
|---|---|---|
| Phù hợp | Khá | Khôi phục nhạc stereo và giới hạn của điểm tổng hợp |
| Mới | Trung bình | Có bằng chứng về mất miền ghép. Đẳng thức nội suy là đại số sơ cấp. Chưa chứng minh tính phổ biến của hiện tượng |
| Kỹ thuật | Khá | Tách đầy đủ trường hợp không có nghiệm và điều kiện khoảng. Phần hiệu chỉnh trong vòng chưa xử lý lựa chọn qua nhiều vòng |
| Thực nghiệm | Yếu | Thiếu xác nhận độc lập. Bốn cận dương và 29 ứng viên đạt ngưỡng nằm ở hai nhóm rời nhau. 37 trường hợp ở Bảng 46 chưa bao trùm 41 ứng viên |
| Trình bày | Khá | Câu hỏi cụ thể và bảng cùng mẫu giúp đọc kết quả. Nhiều tên hệ, phụ lục dài, Bảng 59 cần được đọc cùng Bảng 58 |
| Tái lập | Khá | Ba bản dựng khớp trên cùng máy, còn thiếu SHA lớp gốc và kiểm ở môi trường khác |
| Độ tự tin | Cao về thiếu sót | Chưa qua R3, thiếu phiếu thật và chưa có bằng chứng mới về giá trị ngoài tập phát triển |

## Kiểm bản dựng và ưu tiên

Ba bản rematch-iso-03, 04 và 05 có cùng hai PDF và ZIP. 119 tệp sinh gồm bản đồ, 137 từ tóm tắt, 25 khóa trích dẫn, 17 CSV, 6 trang chính và 23 trang bổ sung. Kiểm bố cục trang 6 và 23. Phụ lục trang 9 chỉ có bảng. Có cảnh báo khoảng trắng và epstopdf khi shell escape tắt. Không tràn hộp, thiếu nhãn hoặc lộ định danh theo bộ kiểm. Bằng chứng R33 ở 85aa0fb, sổ đã kiểm 230 phiên. Chưa có biên nhận đầu vào TeX cho phiên bản này trước khi đẩy mã bài.

Ưu tiên xử lý project29 khi hoàn tất, sau đó joint31 và common32. Giữ nguyên nghĩa của các cận, không đưa thêm các phân tích sau khi xem điểm vào luật chọn. Nếu đủ điều kiện, cần kiểm chứng trên nguồn mới, kể cả xác minh quyền và kiểm trùng. Không coi kết quả chẩn đoán là ứng viên.

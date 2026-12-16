# Phản biện bản có miền bất định chung

**Dự đoán reject tại ICME.** Đây là lượt đọc riêng của tác vụ chính sau khi dựng và xem bài, tách khỏi [kiểm kết quả R27](SELF_REVIEW_R27.md). Chưa có phiếu chấm thật của kỳ 2027. Chỉ dùng [hướng dẫn reviewer ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) để xác định các tiêu chí tạm thời. [Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ](paper/SOURCE_MAP.md).

## Điều đã cải thiện

Đoạn cuối phần kết quả nêu được hai vấn đề khác nhau khi so cùng mức PQ. Bảng 45 tách trường hợp không bảo đảm có hỗn hợp khớp với trường hợp có hỗn hợp nhưng miền chênh SSIM chứa 0. Cả hai ứng viên còn cận dương đều không đạt tiêu chí điểm. Đã kiểm tọa độ, hướng hiệu, thứ tự ứng viên và dấu thiếu cận. Trong mục dữ liệu, liên kết ghi công giữ mọi bản. Không dùng hai bản Val thiếu tên để khẳng định tách theo nghệ sĩ.

## Những câu hỏi còn khó

1. **Có đang thay phép kiểm sau khi biết kết quả?** R27 được đăng ký sau R25 và chỉ cho biết độ nhạy. Giữ phép chọn ban đầu. Hộp độc lập theo tọa độ cho phép nhiều cấu hình không hiện thực, kể cả khi cực đại được lấy trên các lượt ghép. Không dùng cận này để tuyên bố độ phủ thật hay nhược điểm tất yếu của một mô hình.
2. **Gọi hệ là đối chứng mạnh có hợp lý?** Số cấu hình nhiều nhưng cùng một teacher và lõi Hybrid. R26 đã học từ dạng sóng, chưa có kết quả gộp trong bản này. Cần tách hiệu của mạng khỏi hiệu của phối tín hiệu, báo chi phí theo tuyến và tránh ngoại suy cả họ từ một mạng nhỏ.
3. **Bằng chứng ngoài tập có không?** Chưa có ứng viên đủ điều kiện R3. Các kết quả trên phân hoạch phát triển dùng lại cùng bản thu. Kiểm tiêu đề FLAC chỉ xác minh metadata. Không suy ra người nghe hoặc nguồn mới.
4. **Bố cục có cản người đọc?** Bài chính dày ký hiệu và nhiều bảng. Phần đóng góp thực nghiệm nên được giữ ở bài chính khi đưa thêm hệ mới. Có thể giảm các hàng lặp giữa bài và phụ lục, giữ đầy đủ từng dòng trong CSV.

## Mốc so ICME

Theo [năm bài cùng venue](ICME_COMPARISON_UDMGQ.md), mức phân tích bất định và ghép cùng điểm hoạt động là điểm mạnh. Đối chiếu với SongFormer vẫn thiếu kiểm qua khởi tạo và miền. So với GAANet cần làm rõ đối chứng thành phần ở chi phí tương đương. SenSE nhấn mạnh độ rộng điều kiện. So với AudioMoG còn thiếu nghe thật. Đối chiếu với Robust Generative Audio Quality Assessment đòi hỏi chứng cứ ở miền khác cho quan hệ giữa thước đo và kết quả. Không cộng các thiếu sót này thành thang điểm tự đặt.

| Mục | Đánh giá tạm |
|---|---|
| Phù hợp | Cao, âm thanh stereo và đánh giá phục hồi |
| Độ mới | Trung bình. Phép chiếu là kiểm độ nhạy, chưa có bằng chứng đóng góp khái quát được |
| Kỹ thuật | Khá. Kiểm chéo bằng quy hoạch tuyến tính. Chưa xác lập độ phủ sau tìm kiếm |
| Thực nghiệm | Yếu về tính độc lập và đa dạng mô hình |
| Tái lập | Khá trên cùng hệ thống. Cần quyền dữ liệu và chưa kiểm SHA lớp gốc Overleaf |
| Trình bày | Khá. Bảng chính dày |
| Công trình trước | 25 trích dẫn khớp danh mục, không quy kết tiên phong |
| Tự tin | Cao với giới hạn của bộ hiện có |
| Khuyến nghị | Reject, không đề cử giải |

## Kiểm bản dựng

Ba thư mục projection-iso-03, 04 và 05 cho kết quả trùng byte. Kiểm tóm tắt 142 từ, trích dẫn, ẩn danh, phông, nhãn và trang, nội dung ZIP, 37 dòng CSV mới và xem bố cục 6 trang chính cùng 17 trang phụ lục. Bản dựng thử 01 thiếu phông Courier ở tên CSV, đã đổi cách đặt tên tệp trong văn bản. Bản 02 có tiêu đề ngắt từ và tên tệp bị chia dòng. Bản sau thu ngắn tiêu đề, giữ tên tệp liền nhau và giải thích trực tiếp hai kiểu mất dấu. Trong ba bản cuối không còn lỗi LaTeX hoặc tràn hộp do bộ kiểm phát hiện.

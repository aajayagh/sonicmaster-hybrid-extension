# Phản biện bản thảo có T và đối chiếu trong bản thu

**Dự đoán reject ở ICME.** Kết quả mới làm rõ vì sao một chỉ số stereo có thể gây hiểu nhầm. Hiện tượng vẫn chỉ được kiểm trên một họ mô hình và tập phát triển được xem nhiều lần. Đây là lượt tự phản biện riêng của tác vụ chính, không phải quyết định của hội đồng.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Ánh xạ Git](paper/SOURCE_MAP.md) · [R20](SELF_REVIEW_R20.md) · [R24](SELF_REVIEW_R24.md) · [Nguồn trích dẫn](paper/CITATION_CHECK.md).

## Có đóng góp đủ khác một bảng chấm hệ không?

Bảng 4 cho thấy time20 có hiệu SSIM dương khi khớp PQ, nhưng cận dưới âm. So trực tiếp với free20 ở Bảng 41 cho thấy giữ năng lượng theo bin đi kèm giảm SSIM. Không quy lợi ích cho bộ lọc. Cả 37 ứng viên vẫn chưa có trường hợp vượt cả cận và ngưỡng tuyệt đối. Điều này có thể phản ánh độ khó của bộ đối chứng thay đổi hoặc độ bất định của phép dựng biên. Không suy ra mọi thuật toán đều thất bại. Phép so M1 ở mức PQ của T không khả dụng tại điểm gốc.

Phản ví dụ đại số và Bảng 35 của phụ lục tạo câu hỏi có thể kiểm ngoài SC203. So sánh các phiên bản thuộc cùng bản thu thay cho so một nhóm con với tổng có chứa nó. Trong 47 bản có đủ hai trạng thái, hiệu tần suất bằng 0,3255 [0,1825, 0,4573]. Đổi biên và trọng số vẫn cho cùng hướng. Không gán chênh lệch cho riêng thao tác stereo, không suy ra nghe tốt hơn hoặc có đa số tại cả hai biên. R22 và R24 đều hình thành sau khi đã thấy kết quả trước. Cần thử lại cặp dấu trên một tập chưa chạm và có phép kiểm không gian ở một hệ khác họ trước khi nói về khả năng khái quát.

## Đánh giá cùng venue

Đối chiếu lại [năm công trình ICME 2026 và các bảng thực nghiệm](ICME_COMPARISON_UDMGQ.md).

| Bài | Tiêu chí đặt ra cho bản T | Nhận xét |
|---|---|---|
| SongFormer | Đánh giá ngoài dữ liệu học và qua seed | Có ghép theo bản thu, thiếu kiểm ngoài tập phát triển và độ nhạy theo seed của T |
| GAANet | Tách hiệu ứng thành phần và chi phí | Có so trực tiếp với free20 và mean20. Thời gian bộ lọc trong worker chưa đo độ trễ ứng dụng |
| SenSE | Độ rộng điều kiện phục hồi | Cùng bảy suy hao nguồn và một teacher, chưa đủ cho nguồn thu ngoài miền |
| AudioMoG | So cùng tài nguyên và kiểm nghe | Khớp PQ là phép so thống kê. Không có đánh giá người nghe thật hoặc so cùng chi phí toàn tuyến |
| Robust Generative Audio Quality Assessment | Giá trị chỉ số dự đoán khi thay miền | Chưa kiểm PQ giữ thứ hạng cảm nhận khi đổi nguồn nhạc |

## Chấm thử

| Tiêu chí | Đánh giá |
|---|---|
| Phù hợp | Cao đối với phục hồi nhạc đa kênh |
| Độ mới | Trung bình. Phản ví dụ và phân tích theo bản thu có giá trị. Cần chứng minh chúng thay đổi quyết định trên một hệ khác |
| Đúng kỹ thuật | Khá trên Val. Cần kiểm thêm khi nghiệm đường biên đổi và khi mẫu nhỏ chi phối tỷ số |
| Thực nghiệm | Chưa đạt. Thiếu nguồn độc lập R3 và đối chứng khác họ |
| Tái lập | Khá cho bảng, nhãn số và PDF. Muốn chấm lại cần nguồn có quyền và checkpoint ghim |
| Trình bày | Khá. Nhiều tên rút gọn ở Bảng 4, cần chọn trọng tâm khi có ứng viên cuối |
| Độ tự tin | Khá về giới hạn dữ liệu và trạng thái của T |
| Khuyến nghị | Reject, không đề nghị giải thưởng |

Dùng các mục tham khảo từ [hướng dẫn ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Lần kiểm [sơ đồ ICME 2027](https://2027.ieeeicme.org/sitemap.xml) và [tài liệu SPS](https://signalprocessingsociety.org/events/how-be-good-reviewer) ngày 16/12 chưa xác minh được phiếu review ICME 2027. Không dùng tài liệu dành cho tạp chí hoặc mẫu của ICASSP để chốt R6.

## Kiểm bản dựng

Sau khi ghim kết quả tại 6e5571a, bộ sinh đối chiếu 92 tệp. Ba lần dựng stereo-t-iso-01, 02 và 03 bằng HOME trống trên cùng máy cho PDF và ZIP giống nhau từng byte. Đã xem ảnh cả sáu trang chính và 15 trang phụ lục. Số dòng, bảng, công thức, nhãn ẩn danh và khai báo AI hiển thị được. Phụ lục cuối có khoảng trắng giữa các bảng. Tóm tắt 129 từ, 24 trích dẫn, phông nhúng đầy đủ, ZIP chứa PDF phụ lục và các bảng CSV ẩn danh. [Biên nhận và cách dựng](REPRODUCE.md). Chưa xác thực byte lớp SPS từ Overleaf hoặc dựng trên máy thứ hai.

Giữ trạng thái nghiên cứu. P đang thiếu hai kết xuất. Chỉ chuyển R3 sau khi một ứng viên đạt điều kiện và có phản biện riêng. Không tạo SELF_REVIEW_FINAL từ bản này.

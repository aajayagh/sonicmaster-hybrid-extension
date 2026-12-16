# Phản biện bản thảo sau khi thêm khả năng trả đầu vào

**Dự đoán reject tại ICME.** Đây là lần đọc riêng sau khi kết quả R25 và hai kiểm tra quyết định đã vào bản thảo. Chưa đủ điều kiện R6 cuối. [Bài](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ số](paper/SOURCE_MAP.md) · [Đối chiếu R25](SELF_REVIEW_R25.md).

## Câu hỏi quyết định

**Bỏ phương án giữ nguyên âm thanh có tạo ra cả bốn lợi thế không?** Bảng 44 trả lời được câu hỏi này trong phạm vi hệ đã thử. Không mất cận dương. Dù vậy, n100k5 có mức chênh thu hẹp trong mọi lượt ghép. Trong bài chính đã thêm mức chênh trước và sau, tránh dùng kết quả về dấu để ám chỉ bất biến độ lớn. Không có lựa chọn mới từ phân tích sau khi xem dữ liệu.

**Vì sao cần một mô hình khác?** Các phép phối giữ nguyên X kiểm lựa chọn mốc tham chiếu. Kết luận liên quan tới phục hồi trên mô hình mới vẫn cần thí nghiệm độc lập với đầu ra của Hybrid và teacher. [R26](SELF_REVIEW_R26_DESIGN.md) mới có đăng ký và phiên học. Chưa cho phép suy luận gì về kết quả. Các phép dùng S vẫn nhận thông tin từ prompt của teacher. Không được dùng điểm trực tiếp so với A0 để thay lợi thế cùng PQ.

**Có thể tái lập không?** Các bản input-x-iso-04, 05 và 06 dùng HOME riêng trên cùng máy, trùng byte ở bài, phụ lục và ZIP. Đã xem bố cục 22 trang, kiểm 24 trích dẫn, độ dài abstract 129 từ, 12 CSV và nội dung PDF. Bảng cuối cùng nằm cùng trang với phần giải thích. Các số trong phần thêm lấy từ biên nhận, kết quả và giao thức trong Git. Tên tài khoản, đường dẫn, mã nguồn bản nhạc và khóa riêng không đi vào gói. Người ngoài vẫn cần dữ liệu có quyền để tái chạy từ nhạc. Kiểm chung giữa screen04 và screen06 chỉ loại trừ một số lỗi truyền dữ liệu.

## Đối chiếu cùng venue

Theo [đối chiếu năm bài ICME 2026](ICME_COMPARISON_UDMGQ.md), các điểm còn thiếu là thay đổi theo seed và chuyển miền như câu hỏi đặt ra từ SongFormer, đối chứng thành phần và chi phí toàn tuyến như GAANet, độ rộng điều kiện của SenSE, phép kiểm nghe và chi phí tương đương của AudioMoG, và độ tin cậy khi đổi miền của Robust Generative Audio Quality Assessment. R25 tăng sức mạnh về lựa chọn đối chứng và kiểm tra lại thống kê trên cùng tập. Chưa xử lý được các thiếu sót về xác nhận.

## Chấm thử theo hướng dẫn công khai

| Tiêu chí | Nhận xét |
|---|---|
| Phù hợp | Cao, đánh giá hệ phục hồi nhạc stereo |
| Độ mới | Trung bình, cần bằng chứng chuyển được sang mô hình khác |
| Tính đúng | Khá, có so độ nhạy khi đối chứng mạnh hơn. Chưa chứng minh độ phủ ở chỗ đường biên đổi nghiệm |
| Thực nghiệm | Chưa đủ, chưa có R3 và chưa đo đối chứng học khác họ |
| Tái lập | Khá, có mã, biên nhận và bản dựng khớp trên cùng máy |
| Trình bày | Khá, phần chính dày bảng và có nhiều ký hiệu |
| Tự tin | Cao về dữ liệu đã đo, thấp về khái quát hóa |
| Khuyến nghị | Reject |

Chấm thử dựa trên [hướng dẫn ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Chưa xác minh được phiếu thật ICME 2027. Cần kiểm lại trước phản biện cuối. Còn thiếu xác nhận R3 mới và kiểm lớp mẫu tại nguồn gốc. Không chấm Official Test, không nộp hay phát hành.

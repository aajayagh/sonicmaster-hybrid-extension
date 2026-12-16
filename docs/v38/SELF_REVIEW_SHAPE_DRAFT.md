# Phản biện riêng bản có 41 ứng viên

**Dự đoán reject tại ICME.** Lượt đọc riêng của tác vụ chính. [Bài chính](paper/main.pdf) và [phụ lục](paper/supplement.pdf) trình bày một vấn đề đánh giá có thể tái hiện trên Val. Chưa có bằng chứng trên nguồn mới. Chưa xác minh được phiếu phản biện ICME 2027. Điểm dưới đây chỉ để định hướng sửa bài theo [hướng dẫn kỳ 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/).

## Lập luận chịu được phép kiểm nào?

1. Ở Bảng 4–5, bốn ứng viên có cận dưới dương khi ghép cùng PQ. Cả bốn đều trượt ít nhất một tiêu chí tuyệt đối. 29 trong 41 ứng viên đạt tiêu chí tuyệt đối. Kết luận về hai nhóm rời nhau chỉ áp dụng cho các phép so đã đăng ký, mỗi vòng có tập đối chứng riêng.
2. [shape23](SELF_REVIEW_R23.md) là phép thử khó cho nhận định rằng lợi thế ổn định khi bỏ từng bản sẽ đủ thuyết phục. Khi bỏ lần lượt từng bản, chênh lệch luôn dương. Trong cả 10.000 mẫu ghép đều có đối chứng, nên thiếu miền so khớp không giải thích được cận dưới −0,000212. Mỗi lần lấy lại mẫu thay đổi đồng thời trọng số của nhiều bản và nghiệm so khớp được tính lại. Không thể quy toàn bộ chênh lệch cho riêng việc đổi nghiệm khi chưa tách tác động đó.
3. Hỗn hợp trên mẫu đầy đủ đặt xác suất 0,998313 vào sum23. Ở Bảng 58, so trực tiếp với sum23 cho hiệu SSIM +0,000122 với khoảng danh nghĩa [0,000012, 0,000237]. Phép so trực tiếp giữ hệ đối chứng cố định và cho phép PQ khác nhau. Nó trả lời câu hỏi khác với Bảng 4. Chưa đủ căn cứ cho kết luận hai hệ tương đương hoặc ràng buộc thứ hai có lợi cho cảm nhận.
4. Phép chiếu ở Bảng 46 chỉ bao gồm 37 ứng viên. Chưa được gán hai cận bền vững cho toàn bộ 41 ứng viên. [R30](SELF_REVIEW_R30_DESIGN.md) có phạm vi khác và cần kết quả R29. Ngay cả khi hoàn tất, nó không giải quyết việc đã dùng Val để đặt giả thuyết.

## So với năm bài được nhận cùng venue

Đối chiếu theo [hồ sơ DOI và phiên bản tác giả đã kiểm](ICME_COMPARISON_UDMGQ.md). Không chuyển điểm giữa các tác vụ khác nhau.

| Bài ICME 2026 | Mức đối chiếu có ích cho phản biện | Khoảng trống ở bản này |
|---|---|---|
| SongFormer | Dữ liệu ngoài phần học và nhiều khởi tạo tách độ nhạy theo tập và theo mô hình | Lấy mẫu theo bản thu không bao quát biến thiên lúc huấn luyện. Cần xác nhận trên nguồn chưa dùng |
| GAANet | Tách vai trò từng thành phần, so chi phí | Bảng 57–58 có đối chứng từng ràng buộc. Thời gian gồm cả chấm nên chưa so được tốc độ suy luận ngang ngân sách |
| SenSE | Kiểm phục hồi cùng với việc bảo toàn nội dung trên nhiều điều kiện | Chênh lệch hai chỉ số stereo là bằng chứng bổ sung. Chưa kiểm được mất nốt, sai nguồn hay ảnh hưởng ngoài miền |
| AudioMoG | So ở cùng ngân sách và có đánh giá chủ quan trong bản tác giả | Hai hệ cùng PQ trung bình vẫn có thể khác trên từng bản và khác với ý kiến người nghe. Không có phiếu nghe thật |
| Robust Generative Audio Quality Assessment | Kiểm thay đổi hành vi thước đo khi đổi miền | Chưa kiểm độ tin cậy của PQ khi chuyển từ Val sang kho nhạc mới. Không dùng PQ như điểm nghe thật |

## Điểm tự chấm giữa kỳ

| Mặt | Mức | Lý do |
|---|---|---|
| Mức liên quan | Khá | Kiểm phục hồi stereo với đối chứng ở cùng chất lượng dự báo |
| Độ mới | Trung bình | Ví dụ thực nghiệm về hai phép kiểm khác nhau. Chưa chứng minh đóng góp phương pháp ngoài một chuỗi phục hồi |
| Kỹ thuật | Khá | Tách đối chứng cố định, biên cùng PQ và ảnh hưởng theo nguồn. Hiệu chỉnh trong vòng chưa xử lý chọn qua nhiều vòng |
| Thực nghiệm | Yếu | Val được dùng lại, có giao tên nghệ sĩ, thiếu xác nhận mới |
| Trình bày | Khá | Nêu đúng giới hạn 37 trường hợp. Quá nhiều mã hệ và phụ lục dài so với đóng góp chính |
| Tái lập | Khá | Khớp tệp trên cùng một máy. Chưa kiểm SHA lớp gốc và cần quyền cho dữ liệu |
| Tự tin | Cao về thiếu sót | Còn thiếu điều kiện xác nhận độc lập bất kể kết quả các phép đo Val tiếp theo |

## Kiểm công bố và việc tiếp

Đã đối chiếu [nguồn số liệu](paper/SOURCE_MAP.md), 118 tệp sinh, hai bản shape-iso-04 và shape-iso-05, 6 trang chính và 22 trang phụ lục, 137 từ tóm tắt, 25 trích dẫn có đối chiếu bộ đệm, 17 CSV và hai PDF trong thư mục bài. Phụ lục trang 9 chỉ có bảng. Có cảnh báo khoảng trắng và epstopdf do tắt shell escape, không có tràn hộp hoặc thiếu nhãn trong kiểm tra. Lớp gốc và phiếu 2027 còn mở. Đây chưa phải xác minh đa nền tảng.

Ưu tiên xét project29 rồi joint31 theo thứ tự đã khóa. Nếu có ứng viên đạt trên Val, kiểm quyền, chống trùng và đăng ký trước một lần xác nhận mới. Nếu chưa đạt, giữ nguyên tiêu chí và kiểm cơ chế khác có đối chứng trực tiếp. Không mở R3 bằng lập luận hậu nghiệm về shape23.

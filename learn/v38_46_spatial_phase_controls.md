# Hướng pha chung có thể kiểm được gì trên nhạc?

## Đối chiếu các công trình

- [Deleforge và Kellermann, ICASSP 2015, thuật toán 2 dòng 9](https://arxiv.org/pdf/1410.2430) dùng tích trong phức đã chuẩn hóa để cập nhật pha một nguyên tử đa kênh với phần dư cố định. Đây là tiền lệ trực tiếp cho phép tìm góc. Đối tượng ở SC203 là phổ stereo sau chỉnh mức và phổ phân tích lại của cùng bản phối. Không nhận công thức góc làm đóng góp mới.
- [Magron và Virtanen, EUSIPCO 2023, II-C, II-D và bảng I](https://arxiv.org/pdf/2303.01864) phân biệt ràng buộc nhất quán, độ lớn và tổng các nguồn. Phép cập nhật độc lập từng kênh của SC203 tương ứng lấy pha phổ phân tích lại trên độ lớn đã khóa khi góc xác định. Hai kênh của một bản phối không có ràng buộc tổng nguồn.
- [Průša, Balazs và Søndergaard, 2017, thuật toán 1 và 2](https://arxiv.org/pdf/1609.00291) tích phân gradient pha, kể cả khi biết sẵn một phần pha. Không coi việc dùng một bước và không học thêm là đủ chứng minh tính mới. Ở đây đã có pha ở mọi ô không triệt tiêu.
- [Lee và cộng sự, RIPPLE, bản arXiv năm 2026, phương trình 2 và 11](https://arxiv.org/pdf/2607.27775) phân biệt khởi tạo có thông tin pha, cập nhật độc lập từng kênh và giám sát chênh pha giữa các kênh. Bài dùng mô hình sinh trên các miền khác. Không chuyển số đo đó sang bài toán phục hồi nhạc. Đây là bản thảo công khai, chưa xác minh phản biện.

Đã kiểm toàn văn, trang tóm tắt RIPPLE và ba cặp bản ghi DOI ở các dòng phase32- trong [sổ nguồn](../docs/v38/source_checks.csv). Đây là đối chiếu có giới hạn. Không khẳng định đã tìm hết tiền lệ.

## Giả thuyết và đối chứng

Giữ nguyên đề xuất chưa chiếu free29 của [R29](../docs/v38/SELF_REVIEW_R29_DESIGN.md) và thứ tự tổng hợp. Đó là nhánh giữ trực tiếp mỗi lệnh độ lớn, không chịu tác động trung bình hoặc phép co ma trận. Chọn trước kết quả gộp R29, R31. Dùng đúng một bước theo [phép xoay chung](v38_45_shared_phase.md). Góc liên hợp có cùng độ dịch hệ số ở mỗi ô. Góc độc lập cho phép đổi chênh pha. Các đối chứng này lần lượt thử ảnh hưởng của việc thay đổi hệ số, hướng thay đổi và ràng buộc giữa hai kênh. Cần kiểm mã băm của 560 bản free29 tái tạo so với lần chấm R29. Chỉ dùng điểm gốc cho đối chứng này.

Một phép đo bổ sung sau xuất có thể dùng tích chéo $c=L\bar R$ của bản sạch và $d$ của đầu ra. Đặt $p(c)=c/|c|$ nếu $c\ne0$, bằng 0 khi $c=0$. Tính trung bình của $1-\mathrm{Re}(p(c)\overline{p(d)})$ với trọng số $|c|$ trên các ô từng đoạn. Bên ước lượng mất một kênh ở ô có trọng số dương thì nhận chi phí 1. Nếu toàn bộ mẫu số bằng không, báo riêng số trường hợp và dùng quy ước ghi trước, không bỏ nguồn. Trọng số làm yếu ảnh hưởng các ô không có tín hiệu ở một kênh. Đại lượng này không phản ánh sai số mức và không suy ra chất lượng nghe. Phải tách đối chiếu với bản sạch khỏi việc giữ nguyên pha của đề xuất trước tổng hợp.

## Mức bằng chứng cần có

Tách kiểm cơ chế trên tệp xuất khỏi kết luận tại cùng PQ. Nếu chênh lệch pha đối với bản sạch không giảm thì không dùng đẳng thức trước tổng hợp để giải thích lợi ích sau xuất. Nếu không qua cả ngưỡng tuyệt đối và cận trên biên đối chứng đã khóa thì dừng hướng một bước này. Không thử thêm số vòng lặp, không loại bản ghi hoặc chọn đối chứng sau khi xem điểm. Việc dùng lại Val làm đây là nghiên cứu phát triển. Cần xác nhận mới trước khi đưa phương pháp vào kết luận chính.

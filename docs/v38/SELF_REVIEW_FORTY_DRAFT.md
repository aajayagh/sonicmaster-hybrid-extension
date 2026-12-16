# Phản biện bản thảo qua 40 ứng viên

**Dự đoán reject tại ICME.** Lượt đọc riêng của tác vụ chính sau kiểm số và bố cục. Chưa có phiếu chấm thật ICME 2027 được xác minh. Dùng [hướng dẫn kỳ 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) để định hướng, đánh giá tạm thời theo từng mặt. Không dùng đánh giá này để mở R3 hoặc kết thúc nghiên cứu.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ chứng cứ](paper/SOURCE_MAP.md) · [Đối chiếu cùng venue](ICME_COMPARISON_UDMGQ.md)

## Đóng góp nào có thể bảo vệ?

Trên cùng tập phát triển, một hệ có thể tăng SSIM so với tổ hợp đối chứng ở cùng PQ và vẫn trượt tiêu chí kỹ thuật. Bảng 4 và 5 của bài chính cùng Bảng 45 và 46 của phụ lục phân biệt ba phát biểu. Bốn cận dương thuộc các phép so đăng ký trước. Thêm quyền trả X giữ bốn dấu trong 37 trường hợp đầu. Xét bất định đồng thời ở cả hai trục chỉ còn hai cận dương trong cùng 37 trường hợp. Bản thảo đã chỉ rõ mẫu số ở abstract, phần kết quả và phụ lục. Chưa có phép chiếu đồng thời mới trên toàn bộ 40 ứng viên.

Kết quả chéo kênh ở C giải thích giới hạn của tiêu chí đo trên kênh tổng. Phép thay riêng kênh hiệu giúp đối chiếu sai số độ rộng với sai số hiệp phương sai. Kiểm trong cùng bản thu vẫn có thể lẫn các suy hao khác. Không suy từ hai khoảng này ra đánh giá của người nghe.

## Ba kết quả mới có làm đổi kết luận?

- [R21](SELF_REVIEW_R21.md) có ΔPQ −0,049992. Làm tròn hai số thập phân che khuất khoảng dư rất nhỏ. Chỉ 34 trong 80 lần bỏ riêng một bản giữ ngưỡng PQ. Bài báo giữ sáu chữ số cho hiệu, tách rõ điểm và khoảng. Mọi lần bỏ vẫn trượt ít nhất một yêu cầu.
- [R26](SELF_REVIEW_R26.md) đã có đối chứng thay riêng đầu ra mạng bằng X trong phép phối. Đổi sang đầu ra mạng giúp SSIM nhưng làm giảm PQ. Mạng có 57.568 tham số với một khởi tạo. Kết quả này chưa đại diện cho các mô hình phục hồi dạng sóng độc lập. Bảng 54 dùng khoảng có điều kiện cho direct26 ở 58 lượt có hỗ trợ, không có điểm so khớp gốc.
- [R28](SELF_REVIEW_R28.md) tăng SSIM trực tiếp khi so với bộ xử lý khoảng, đồng thời giảm PQ. Điểm so khớp dương ở mọi lần bỏ bản nhưng cận lấy mẫu lại âm. Không thay phép chọn bằng luật đảo. Miền sai số riêng của rise28 có ít cặp so sánh hơn R27.

## Phản biện còn nặng đến đâu?

| Tiêu chí | Đánh giá giữa kỳ | Căn cứ |
|---|---|---|
| Phù hợp | Cao | Đánh giá phục hồi nhạc stereo và tác động của biểu diễn hai kênh |
| Tính mới | Trung bình | Phân rã tác động có ích. Chưa chứng minh quy luật ở hệ thứ hai |
| Kỹ thuật | Khá | So cùng PQ, lấy mẫu theo bản, tính lại tỷ số và FAD. Hiệu chỉnh trong từng vòng chưa giải quyết tìm kiếm qua các vòng |
| Thực nghiệm | Yếu | Không có xác nhận mới. Trùng tên ghi công giữa các phần, dùng lại Val, một teacher có prompt |
| Trình bày | Khá | Bài vừa sáu trang nhưng nhiều tên hệ. Giữ phép hình học có ràng buộc ở phụ lục để tập trung vào không gian và ảnh hưởng từng bản |
| Khả năng kiểm lại | Khá | Ba bản dựng trên cùng máy khớp, đối chiếu trích dẫn và tệp. Cần dữ liệu được phép để chạy lại. Chưa đối chiếu SHA của class gốc |
| Mức tự tin | Cao về hạn chế hiện tại | Đã đọc cả các kết quả âm và kiểm sự khác biệt về phạm vi |
| Khuyến nghị | Reject | Cần kiểm tra khả năng khái quát trước một kết luận mạnh |

So với SongFormer còn thiếu kiểm qua khởi tạo và miền. So với GAANet, phép thay một thành phần ở R26 tách được tác động nhưng không cân bằng chi phí suy luận. Độ rộng điều kiện còn kém thuyết phục so với SenSE. Chưa có chứng cứ nghe thật như AudioMoG. Đối chiếu Robust Generative Audio Quality Assessment cho thấy cần tách ảnh hưởng miền dữ liệu lên chỉ số. Các công trình trên có nhiệm vụ khác nhau, không dùng điểm của họ làm mốc so chất lượng trực tiếp.

## Kiểm tra tài liệu và hướng tiếp

Ba bản forty-iso-07, 08 và 09 trong ba HOME trống trên cùng hệ thống khớp byte. Tóm tắt 128 từ. Bài 6 trang có 5 bảng và một hình. Phụ lục 21 trang có 56 bảng. Đã xem 27 trang, kiểm tệp nén với 16 CSV, 25 trích dẫn cùng bộ nguồn lưu, nhãn và phông. Trang 9 phụ lục toàn bảng. Cảnh báo epstopdf do khóa shell escape. Không có lỗi thiếu nhãn hoặc tràn hộp theo bộ kiểm. Biên nhận dựng mới phải đối chiếu với Git sau khi lưu nguồn.

Ưu tiên hoàn tất [R23](SELF_REVIEW_R23_DESIGN.md) với đủ 188 đối chứng. Kết quả trên Val dù dương cũng không giải quyết yêu cầu xác nhận trên nguồn mới. Nếu R23 âm, cần giả thuyết mới về bảo toàn thông tin hai kênh và sai số phổ. Không thay ngưỡng theo từng bản hoặc bỏ bản có ảnh hưởng lớn.

# R26 · Phản biện mạng phục hồi từ dạng sóng và phép phối

**Không đề cử blend26.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r26/protocol.json) · [Huấn luyện](../../artifacts/10_extension/v5/post_c3b/r26/training.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r26/receipts.json) · [Điểm gốc](../../artifacts/10_extension/v5/post_c3b/r26/result.json) · [Bảng so sánh](../../artifacts/10_extension/v5/post_c3b/r26/review_tables.md) · [80 lần bỏ nguồn](../../artifacts/10_extension/v5/post_c3b/r26/omissions.csv).

## Lượt đọc độc lập

Đối chiếu gói gộp với SHA đăng ký trong Git và biên nhận cuối. Xác nhận lại cùng danh sách R20 và X trước khi thêm hai đối chứng. Lượt tính lại điều kiện trên đúng 182 đối chứng cho cùng danh sách lý do bác. Đã đối chiếu ba phiên với đồng hồ ghi trong chương trình, 906,385 giây GPU và 10.687,574 giây CPU. Bộ đọc huấn luyện mất quyền với HTTP 403. Phiên gộp không mạng và chỉ gắn hai kho số riêng cùng chủ. Không có cấp quyền mới.

## Có thể khẳng định lợi ích của nhánh học không?

Ngược với đối chứng linear26 dùng X, blend26 phối trực tiếp dự báo của mạng với cùng teacher và dùng cùng cách cân mức. So với linear26, SSIM tăng 0,006241 [0,003412, 0,008566], nhưng PQ giảm 0,013421 [0,005328, 0,022249] tính theo độ lớn. KL × 1000 tăng 0,031292 [0,000900, 0,060726] và FAD tăng 0,006688 [0,000241, 0,017590]. Không đánh đồng thay đổi SSIM thô với cải thiện ở cùng PQ.

Đầu ra trực tiếp direct26 có PQ 6,882989. Điểm này nằm ngoài miền so sánh của bảng qua T và X, chỉ 58/10.000 lượt có đối chứng. Không suy từ khoảng có điều kiện ra độ mạnh của cả họ mô hình. Tín hiệu đầu vào của direct26 không gồm teacher. Cả hai phép phối có dùng teacher được cấp prompt.

## Các cổng có thể đảo khi đổi một bản thu không?

Trên 80 bản và 560 đoạn, hiệu của blend26 so A0 là −0,293697 [−0,338407, −0,251945] ở PQ, +0,118428 [0,109151, 0,127932] ở SSIM, +0,927909 [0,806441, 1,065327] ở KL × 1000. Hiệu FAD gộp +0,009637 có khoảng BCa [−0,005360, 0,023901] và phân vị ghép [−0,003683, 0,026228]. Trượt cả ba ngưỡng chính và 12 thuộc tính. Ngưỡng PQ và KL trượt trong mọi lần bỏ bản. Chỉ một lần bỏ làm SSIM đạt, không lần nào đảo kết luận bất kỳ thuộc tính nào.

Chênh SSIM ở cùng PQ so với đường nối direct18 và f100k5 là −0,104811 [−0,112040, −0,097870]. Đủ 10.000 lượt với seed 42. Mọi lần bỏ riêng một bản cho chênh âm. M1 không khớp được ở điểm gốc hoặc ở lượt lấy mẫu nào cho cả ba đầu ra. Không đề cử đầu ra đối chứng, không loại nguồn và không tối ưu lại hệ số phối.

## Giới hạn của đối chứng

Mạng có 57.568 tham số, được học với 2.940 đoạn năm giây từ 420 bản. Một khởi tạo, thời lượng học và bối cảnh crop cố định không đại diện mọi kiến trúc xử lý dạng sóng. Đây là một đối chứng nội bộ học độc lập, chưa phải phép kiểm chuyển miền hoặc tái hiện một hệ ngoài đã tiền huấn luyện. Đóng phép phối đã đăng ký, giữ toàn bộ kết quả và thứ tự xét.

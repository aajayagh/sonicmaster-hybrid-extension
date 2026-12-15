# Điểm cấu trúc tăng nhưng sai số stereo vẫn vượt ngưỡng

**Chưa chốt V5.** Trong 31 ứng viên đã phân tích đầy đủ, 26 đạt ngưỡng điểm của nhóm. Chỉ g100k5 có cận dưới dương sau hiệu chỉnh khi so ở cùng chất lượng sản xuất dự đoán (PQ). Hệ này trượt yêu cầu stereo. Chưa ứng viên nào đạt cả hai điều kiện để chuyển sang xác nhận độc lập.

## Vì sao hai kết quả đi cùng nhau?

Trong R15, g100k5 chạy lõi hybrid bốn lần trên cặp tín hiệu gốc, đảo dấu, đổi kênh trái phải và kết hợp cả hai. Sau khi hoàn tác từng biến đổi, hệ lấy trung bình rồi chỉnh phổ trên mọi đoạn. So với đường biên từ 154 đối chứng ở cùng PQ, độ tương đồng cấu trúc trên phổ log-Mel (SSIM) tăng 0,000657. Khoảng 95% theo bản thu là [0,000185, 0,001128]. Cận dưới sau hiệu chỉnh là 0,000138. Mức tăng nhỏ và chưa cho biết người nghe thích bản nào.

SSIM ở đây được tính sau khi lấy trung bình hai kênh. Bước này loại phần chênh lệch giữa trái và phải. Chỉ số stereo lại so tỷ số RMS của kênh hiệu và kênh tổng với bản sạch. Trên 81 đoạn của 47 bản thu mang nhãn stereo, phần sai số vượt A0 chia cho tổng sai số đầu vào là **0,331704** [0,269781, 0,393919]. Ngưỡng là 0,05. Bỏ lần lượt từng nguồn vẫn trượt. Tỷ số này không cho biết âm hình rộng hơn hay hẹp hơn.

## Bộ chọn đóng góp gì?

R13 cải thiện cả PQ và SSIM trong 24 phép so giữ nguyên quyết định chọn đoạn. Các phép so dùng chung dữ liệu. Khi áp dụng bộ chỉnh trên mọi đoạn, chính đầu ra này trở thành đối chứng mạnh. R14 khảo sát giới hạn của một bộ chọn biết trước bản sạch. Một số lượt lấy mẫu lại có mục tiêu PQ dưới sàn cho phép nên kết quả chưa phân định. R15 cho thấy lợi ích về SSIM có thể xuất hiện ngay cả khi bỏ bước chọn đoạn.

## Giới hạn và bước tiếp

- R06–R15 có 169 biến thể đăng ký, 153 được đo ít nhất một phần và 149 được phân tích đủ. [R12](../SELF_REVIEW_R12.md) gặp lỗi kỹ thuật. R16 đã đăng ký riêng, chưa đưa vào bài này.
- Cả mười vòng dùng chung 560 đoạn từ 80 bản thu phát triển. Phần học gồm 420 bản thu khác của SonicMaster. [Có 15 bản đánh giá](../R3_SOURCE_AUDIT.md) trùng tên ghi công với phần học. Chưa thể suy rộng sang nghệ sĩ mới.
- A0 dùng prompt biết suy hao. Bộ chọn phía sau không đọc nhãn suy hao. Chưa có xác nhận độc lập mới, phiếu nghe thật hoặc điểm Official Test.

[Bài tiếng Anh](main.pdf) · [Phụ lục](supplement.pdf) · [Nguồn số liệu](SOURCE_MAP.md) · [Kiểm trích dẫn](CITATION_CHECK.md) · [Phản biện](../SELF_REVIEW_V_DRAFT.md) · [Báo cáo](../REPORT_V38.md)

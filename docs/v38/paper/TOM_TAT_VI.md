# Bộ chọn giúp được gì khi giữ cùng chất lượng dự đoán?

**Chưa chốt cấu hình V5.** Qua R14 có 26 ứng viên được phân tích đầy đủ. Cả 26 qua ngưỡng điểm của nhóm trên 560 đoạn thuộc 80 bản thu Val. Chưa ứng viên nào chứng minh được lợi thế về độ tương đồng cấu trúc (SSIM) so với toàn bộ đối chứng đã đăng ký ở cùng chất lượng sản xuất dự đoán (PQ).

## Vì sao đạt điểm vẫn chưa đủ?

Có hai cách tăng điểm. Ta có thể tạo ra dạng sóng tốt hơn, hoặc chọn đúng đoạn nên dùng dạng sóng đó. Ở R13, nhóm thử bộ chỉnh phổ học từ 420 bản thu SonicMaster tách khỏi 80 bản đánh giá. Khi giữ nguyên quyết định chọn đoạn, bộ chỉnh tăng cả PQ và SSIM trong 24 phép so. Các phép so này dùng chung dữ liệu.

Khi dùng chính bộ chỉnh trên mọi đoạn, không cần bộ chọn, đầu ra đó đã có PQ cao hơn M0 khoảng 0,019057 và SSIM cao hơn 0,002391. Nó tham gia cả bốn hỗn hợp đối chứng được chọn ở cùng PQ. Trong bốn ứng viên mới, chỉ y40k5 có hiệu SSIM dương ở điểm ước lượng, +0,001295. Khoảng 95% theo nguồn là [−0,004512, +0,003499]. Cận dưới sau điều chỉnh là −0,006933. Không nâng hệ đối chứng thành ứng viên sau khi xem kết quả.

R14 đặt câu hỏi khác. Nếu được xem bản sạch, một bộ chọn giữa A0 và k05 còn có thể làm tốt hơn bao nhiêu? Ở mức PQ của t35k5, chênh lệch tối ưu có ràng buộc so với biên đối chứng là +0,009803. Trong 10.000 lần lấy mẫu lại, 325 lần mục tiêu PQ nằm dưới sàn. Chưa thể kết luận có dư địa đủ chắc chắn. Phân tích này dùng tập đối chứng R11, không bao gồm R13.

## Phạm vi bằng chứng

- Chín vòng phát triển từ R06 đến R14 có 144 biến thể đăng ký. Đã đo ít nhất một phần 128 biến thể và phân tích đầy đủ 124. [R12](../SELF_REVIEW_R12.md) dừng ở kiểm tra kỹ thuật, không đưa điểm riêng vào so sánh chính.
- Hai nhóm học và đánh giá cùng thuộc phần validation chính thức, tách theo mã bản thu. [Có 15 bản Val](../R3_SOURCE_AUDIT.md) trùng tên ghi công với nhóm học. Không suy ra trùng âm thanh hoặc khả năng khái quát sang nghệ sĩ mới.
- A0 dùng prompt biết suy hao. Bộ chọn phía sau không cần nhãn suy hao. Điểm dự đoán chưa chứng minh người nghe thích hơn. Chưa có xác nhận mới, phiếu nghe thật hoặc điểm Official Test. R15 thuộc đợt tiếp theo, chưa vào bài này.

[Bài tiếng Anh](main.pdf) · [Phụ lục](supplement.pdf) · [Nguồn số liệu](SOURCE_MAP.md) · [Kiểm trích dẫn](CITATION_CHECK.md) · [Phản biện](../SELF_REVIEW_YF_DRAFT.md) · [Báo cáo](../REPORT_V38.md)

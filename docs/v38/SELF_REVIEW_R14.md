# R14 · Phản biện sau phân tích ràng buộc

**Chưa thể kết luận còn dư địa đủ tin cậy cho một bộ chọn nhị phân mới.** Đây là quyết định về ưu tiên nghiên cứu. Không có ứng viên để xét R3 từ R14. Kiểm riêng từ [giao thức](../../artifacts/10_extension/v5/post_c3b/r14/protocol.json), [mã bài toán](../../scripts/v38/feasible14.py), [kết quả đầy đủ](../../artifacts/10_extension/v5/post_c3b/r14/result.json), [20 hàng số](../../artifacts/10_extension/v5/post_c3b/r14/diagnostic.csv) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/r14/receipts.json).

## Giá trị tối ưu có đáng tin về mặt số học không?

Đã kiểm lại SHA gói và kết quả trả về so với bản chỉ đọc của phiên riêng v1. Khớp 114 hệ R11, độ trôi cực đại ghi nhận bằng 0 trên PQ, SSIM, KL và FAD. Các tỷ số thuộc tính chênh tối đa 4,44 × 10⁻¹⁶. Có 66.832 lần giải bằng đơn hình đối ngẫu và 8 lần đối chiếu bằng thuật toán điểm trong trên mẫu gốc. Hai thuật toán cùng thư viện nên đây là đối chiếu cách giải, không phải hai nguồn độc lập. Kiểm thêm chênh mục tiêu với cận đối ngẫu có xét hộp ở mọi nghiệm. Giá trị lớn nhất 1,21 × 10⁻¹². Sai số bất đẳng thức lớn nhất 1,99 × 10⁻⁹, dưới mức kiểm 10⁻⁷. Ở t75k5 có H−Hg = −1,11 × 10⁻¹⁶. Giữ số gốc. Không suy diễn một ràng buộc làm tăng cực đại.

## Có đang đánh giá sai vì dùng đối chứng không khả thi?

Ở bốn mức PQ đã chọn, khi áp dụng mọi điều kiện cho hỗn hợp trong kỳ vọng, cực đại toàn cục bằng cực đại không ràng buộc trong sai số tính toán. Cả bốn nghiệm toàn cục dùng hai chính sách. Không suy ra từng đầu mút đạt chuẩn. Kết luận này cũng không áp dụng cho mọi ứng viên hoặc mọi lượt lấy mẫu. Khoảng 95% có điều kiện của H−Hg tại t35k5 có đầu trên 0,001775.

Ở bài toán được nhìn bản sạch, thuộc tính clip chặt tại cả bốn nghiệm gốc. Giá trị U−Ug nằm trong 0,00000452 đến 0,00000599 ở các điểm đó. Không suy ra thuộc tính này luôn ít quan trọng. Tại t35k5, đầu trên khoảng có điều kiện của U−Ug là 0,000863. Không thể diễn giải nghiệm như một phép chọn đã triển khai. Không tính FAD cho hỗn hợp giả định.

## Điều gì làm mất khả năng kết luận?

Tại t35k5, Ug−H là +0,009803. Khoảng có điều kiện +0,006288 đến +0,011381. Khi lần lượt bỏ một nguồn, đủ 80 hiệu từ +0,009250 đến +0,009997. Tất cả đều cao hơn mốc phân bổ 0,005. Tuy vậy 325 trong 10.000 lần lấy mẫu có mức PQ đích thấp hơn sàn so với A0. Ở ba mốc còn lại lần lượt có 1.461, 2.265 và 2.857 trường hợp như vậy. Không có lần thiếu mẫu số hoặc trường hợp chỉ một bài toán có nghiệm. Không có lỗi chương trình tuyến tính giải thích số thiếu.

Điều kiện về số lượt có giao và điều kiện về cận dưới có vai trò khác nhau. Với phân vị 0,025 chia bốn, chỉ cần 64 lượt bị gán giá trị biên là cận dưới bảo thủ bằng −2. Việc 9.675 lượt còn miền tại t35k5 không bảo vệ khỏi điều này. Cận [−2, 2] ở cả bốn điểm là hệ quả của quy tắc xử lý thiếu miền, không phải KTC cho chất lượng của một đầu ra. Không loại lượt trượt sàn, đổi mức đích hay lấy khoảng có điều kiện làm bằng chứng đạt.

## Hệ quả cho hướng tiếp

R09 so với 73 hệ. R14 dùng 114 hệ. Chỉ các hiệu có và không ràng buộc trong R14 mới cô lập chi phí áp dụng điều kiện. Chưa thể nói lợi ích đã cạn hoặc có thể thu được 0,009803 bằng tín hiệu quan sát. Không mở lại phép quét ngưỡng trên cặp A0 và k05. R13 thay đổi đầu ra và có luật chọn riêng. Nếu không có ứng viên, thử cơ chế đầu ra mới sau khi đăng ký trước và kiểm nguồn. Tất cả kết luận hiện tại giới hạn ở tập phát triển.

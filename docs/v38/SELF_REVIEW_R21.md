# R21 · Phản biện kết quả ràng buộc hai tổng năng lượng

**Không đề cử balance21.** Trượt tỷ số clip và cận dưới SSIM khi so cùng PQ. [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) · [14 biên nhận](../../artifacts/10_extension/v5/post_c3b/r21/receipts.json) · [Số gốc](../../artifacts/10_extension/v5/post_c3b/r21/result.json) · [Phụ lục](../../artifacts/10_extension/v5/post_c3b/r21/review_tables.md) · [FAD](../../artifacts/10_extension/v5/post_c3b/r21/fad_intervals.csv).

## Đối chiếu độc lập

Kiểm lại SHA gói kết quả, danh sách phiên riêng biệt, 184 hệ và điều kiện chọn từ bản ghi. Tất cả thuộc 80 bản Val, 560 đoạn. Chỉ một ứng viên, giữ đủ 183 đối chứng. Phiên mean21 r1 không chấm được đoạn nào, dùng đúng bản sửa và bằng chứng dịch vụ đã đăng ký. Không tính HTTP 429 thành phép đo. Đồng hồ 14 phiên hợp lệ là 28.293,897 giây CPU, tách dự phòng 3.600 giây. Đủ bốn biên nhận thu hồi và kiểm riêng HTTP 403. Chủ kho xác nhận không còn cộng tác viên.

## Tăng SSIM có đủ không?

| Hiệu so A0 | Điểm | Khoảng ghép theo nguồn 95% |
|---|---:|---:|
| PQ | −0,049992 | [−0,085150, −0,020169] |
| SSIM | +0,204628 | [+0,191544, +0,217418] |
| KL × 1000 | −0,109373 | [−0,141753, −0,074286] |
| FAD gộp | −0,050970 | [−0,071382, −0,047776] |

Ba dòng đầu dùng BCa. Dòng cuối dùng phân vị của hiệu từng lượt trên embedding gộp. Cách dự phòng dùng tâm jackknife −0,037272 và khoảng [−0,050442, −0,024103]. Không gắn khoảng này vào tâm của mẫu đầy đủ.

Đủ 10.000 lượt có đối chứng ở cùng PQ, seed 42. Chênh SSIM là −0,000677 [−0,001564, +0,000191]. Hai đầu của đoạn tối ưu là h100k5 và frame21, xác suất chọn frame21 bằng 0,901093. Mọi lần bỏ một bản đều không cho chênh dương. M1 chỉ có 2.316 lượt với hỗ trợ, không thể khớp điểm gốc. Khoảng dương có điều kiện của M1 không đủ để bảo vệ ứng viên.

## Điều kiện nào quyết định?

Tỷ số clip trên 96 đoạn của 63 bản là 0,170597 [−0,040992, 0,196448]. Bỏ riêng 1458848 đưa tỷ số xuống −0,027615, nhưng PQ trượt và chênh SSIM ở cùng PQ vẫn −0,000626. PQ đầy đủ qua ngưỡng theo điểm ở độ chính xác gốc. Khi lần lượt bỏ một bản, chỉ 34/80 trường hợp giữ được ngưỡng PQ. Không lần bỏ nào làm tất cả điều kiện điểm cùng đạt. Giữ mọi bản, không đổi ngưỡng hoặc xem đây là bằng chứng không thua kém PQ.

## Hai ràng buộc có bổ sung nhau không?

Tương tác trên SSIM, tính bằng hiệu balance21 trừ band21 rồi trừ hiệu frame21 trừ n100k5, là −0,000588 [−0,001188, −0,000309]. Trực tiếp so với frame21 là −0,001024 [−0,001524, −0,000487], còn so với band21 là +0,000224 [−0,000128, +0,000695]. Chênh dương so mean21 và inverse21 không bù cho phép kiểm chính. Không có đủ căn cứ quy ưu thế cho việc giữ hai tổng.

[R20](SELF_REVIEW_R20.md) cũng đã bác đề cử. Hai điều kiện để chạy [R23 dự phòng](SELF_REVIEW_R23_DESIGN.md) đều được đáp ứng. Không mở R3 hoặc thay đổi thiết kế đã chốt.

# R29 · Phản biện phép chiếu công suất trong dải stereo

**Không đề cử project29.** Chênh SSIM có cận dương khi so tại cùng PQ với 192 đối chứng. Tỷ số lỗi thuộc tính clip vượt ngưỡng đã đăng ký. Không thay bằng một trong hai hệ đối chứng. [Thiết kế](SELF_REVIEW_R29_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r29/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r29/receipts.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r29/result.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r29/review_tables.md)

## Có đủ cơ sở dùng phép so không?

Đọc riêng đầu ra đã kiểm và đối chiếu lại với danh sách khóa. Mẫu chính gồm 80 bản Val, mỗi bản bảy phiên bản, đủ 560 đoạn. Có 190 hệ cũ, hai đối chứng cùng vòng và một ứng viên duy nhất. Kiểm đủ 15 thuộc tính có ít nhất 10 đoạn. Hai phiên CPU riêng tư không mạng dùng 17.635,643 giây theo đồng hồ chương trình, dưới 12 giờ cộng dồn. Ghi nhận hai thay đổi vận hành sau khi bắt đầu dựng. [Mốc X](SELF_REVIEW_R29_REFERENCE.md) lấy FAD từ R25, không chép một giá trị ước lượng cho đầu ra mới. [Nơi tổng hợp](SELF_REVIEW_PRIMARY_REDUCTION.md) chuyển về chủ của phiên dựng trước khi gộp. Chương trình tính toán giữ nguyên. Hai kho số không có cộng tác viên. PQ và SSIM của 190 hệ khớp, sai số tuyệt đối lớn nhất ghi được bằng 0.

| project29 trừ A0 | Điểm | Khoảng ghép 95% |
|---|---:|---:|
| PQ | −0,027495 | [−0,061295, +0,002006] |
| SSIM | +0,201236 | [+0,187914, +0,214440] |
| KL × 1.000 | −0,143995 | [−0,174278, −0,112724] |
| FAD gộp | −0,056738 | [−0,077233, −0,055876] |

Ba dòng đầu dùng BCa. Khoảng FAD dùng phân vị hiệu từng lượt theo bản từ embedding gộp. Khoảng t jackknife 20 nhóm [−0,053090, −0,029536] ứng với tâm hiệu chỉnh −0,041313. PQ qua cổng điểm dù cận dưới thấp hơn −0,05. So M0, hiệu PQ +0,018268 [0,010977, 0,026572], SSIM +0,010270 [0,009214, 0,011291]. Trên 214 đoạn có vang thuộc 79 bản, hiệu PQ so A0 là −0,094581 và hiệu SSIM +0,061016. Nhóm này chỉ dùng để mô tả.

## Có phải lợi thế do bỏ hai đối chứng gần nhất?

Không. Với 190 hệ trước, chênh SSIM +0,004008. Khi thêm free29 và flat29, hỗn hợp tối ưu toàn mẫu dùng xác suất 0,381324 cho flat29, còn lại cho free29. Kiểm riêng nội suy PQ và SSIM từ hai điểm. Chênh còn +0,001639 [0,000311, 0,002902]. Đủ 10.000 lượt ghép theo bản với seed 42 có hỗ trợ. Cận điều chỉnh +0,000311. Mọi lần bỏ một bản có chênh dương, từ +0,001354 đến +0,001787. Đây là so sánh theo giao thức riêng, chưa bao gồm R23 hoặc kiểm độ nhạy chung R30. Không suy ra kiểm soát đồng thời mọi lựa chọn phát triển.

## Tại sao vẫn bị loại?

Tỷ số clip trên 96 đoạn của 63 bản là +0,189428 [−0,038500, +0,217440]. Cổng điểm là 0,05. Khoảng rộng và chứa 0 không thay quy tắc. [Kiểm 80 lần bỏ bản](../../artifacts/10_extension/v5/post_c3b/r29/omissions.csv) cho 78 lần chỉ trượt clip, một lần trượt clip và bright, một lần đạt mọi điều kiện điểm. Kiểm từng cờ với tỷ số đã lưu, đủ cả hai chiều thay đổi. [Trích các hàng gốc](../../artifacts/10_extension/v5/post_c3b/r29/guard_changes.json) bằng [mã sao chép](../../scripts/v38/guard_changes.py) sau kết quả.

- Chỉ khi bỏ bản 1458848, clip giảm về −0,025133. Đoạn 1458848_deg7 có sai số độ phẳng phổ 0,00501524 ở đầu vào, 0,00046733 ở A0 và 0,00157998 ở project29. Cùng đầu vào, flat29 có sai số 0,00013368. [R19](SELF_REVIEW_R19.md) đã đo tỷ phần mẫu số 86,87%. Riêng mẫu số không xác định hướng chênh lệch. Giữ bản này trong kết luận.
- Bỏ 632410 làm bright tăng từ +0,018746 lên +0,050745. Trên 632410_deg5, sai số của project29 là 0,03430880 và A0 là 0,04431563. Giữ nguyên nguồn. Số 931.616 mẫu vượt biên ở bước xuất là đại lượng riêng, không dùng thay tỷ số clip.

## Có thể kết luận giữ cấu trúc stereo tốt hơn không?

Chỉ trong nghĩa hẹp. So với free29, thay đổi ma trận so với nền sau xuất giảm 0,003056 [0,002638, 0,003562]. Khi so sai số với tham chiếu sạch, hiệu sai số hiệp phương sai lại tăng 0,000300 [0,000129, 0,000463] và sai số độ rộng tăng 0,001304 [0,000705, 0,001927]. 7.821 trong 13.440 dải phải co phần biến thiên. Không suy từ ràng buộc trước tổng hợp sang ưu thế nghe hoặc bảo toàn mọi quan hệ cục bộ.

Đóng thiết kế này ở R2. Giữ nguyên R30 chẩn đoán và trình tự R31, R32. Chưa có ứng viên R3. Không dùng việc xóa bản thu, đổi ngưỡng hay chọn flat29 sau khi biết điểm để tạo đề cử.

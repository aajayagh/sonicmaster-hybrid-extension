# R18 · Phản biện bộ lọc phức dùng chung giữa hai kênh

**Không đề cử f100k5.** Mức PQ không đạt và sáu tỷ số thuộc tính vượt ngưỡng. Mặc dù chênh SSIM dương so với đường biên ở cùng PQ, điểm vận hành nằm quá thấp để dùng làm phương pháp chính.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r18/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_R18_DESIGN.md) · [Học](SELF_REVIEW_R18_TRAINING.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r18/result.json) · [Các bảng](../../artifacts/10_extension/v5/post_c3b/r18/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r18/receipts.json).

## Căn cứ quyết định

Rà soát riêng của tác vụ chính. Đã kiểm cả 17 phiên theo d783d81, mã băm gói và kết quả 9a71134e1a97a56f3e00b1826b80ade9f4e1331eac7587fd6da556db85e37e08. Đối chiếu 174 hệ, 579 phép so trực tiếp và tập con có nhãn với [mã kiểm](../../scripts/v38/audit18.py). Tính lại quyết định từ các trường gốc bằng [eligibility](../../scripts/v38/eligibility.py) và kiểm hai điều kiện diễn giải bằng [component_claims](../../scripts/v38/component_claims.py). Trên Val 80 bản thu, 560 đoạn, xét đủ 15 thuộc tính. Không thay cánh sau khi xem điểm.

| Hệ so sánh | ΔPQ [KTC 95%] | ΔSSIM [KTC 95%] |
|---|---|---|
| A0 | −0,173290 [−0,220672, −0,131996] | +0,218309 [0,205458, 0,231190] |
| M0-PCM24 | −0,127527 [−0,150357, −0,107615] | +0,027343 [0,024823, 0,029891] |
| real18 | −0,005767 [−0,009501, −0,002564] | +0,000855 [0,000626, 0,001079] |
| level18 | +0,003864 [0,001755, 0,005880] | +0,000435 [0,000143, 0,000677] |

Mọi hiệu đều lấy f100k5 trừ hệ ghi ở cột đầu. Khoảng ghép theo bản thu, 10.000 lượt, seed 42. PQ của f100k5 bằng 7,473562, SSIM bằng 0,816422 và KL × 1.000 bằng 0,823583. Hai đại lượng sau đạt cổng. Cả khoảng PQ so với A0 đều thấp hơn sàn −0,05.

## Biên cùng PQ có thực sự chặt?

Tại PQ này, direct18 ghép với real18, xác suất dùng real18 bằng 0,969310. Cả hai đều vi phạm cổng. Biên vẫn giữ đúng 173 đối chứng. ΔSSIM +0,000600 với khoảng có điều kiện [0,000300, 0,000816] và cận dưới hiệu chỉnh +0,000300. Đủ miền ở cả 10.000 lượt. Độ lợi tại cùng PQ vẫn dương trong cả 80 lần bỏ một bản thu. M1 lại không có miền giao dù chỉ ở một lượt. Không diễn giải giá trị phạt −2 thành sai khác SSIM quan sát được. Không dùng kết quả này để tuyên bố vượt những hệ hoạt động gần mức A0.

## Có thể quy lỗi cho một bản thu không?

Các tỷ số vi phạm gồm boom 0,058811, bright 0,056507, clarity 0,115599, clip 0,231778, stereo 0,306523 và vocal 0,061618. Cả 80 lần bỏ riêng vẫn trượt đồng thời PQ, clarity và stereo. Tám lần làm thay đổi danh sách lý do trượt. Bỏ 1458848 đảo riêng lỗi clip, không giải quyết các lỗi kia. Giữ nguyên mọi bản thu. Dùng cùng một hệ số cho hai kênh không đảm bảo cùng hình ảnh stereo khi ghép hai quan sát có quan hệ kênh khác nhau. Không suy ra nguyên nhân duy nhất từ tỷ số này.

## Khả năng gán tác dụng cho thành phần

Hai khoảng SSIM trực tiếp với real18 và level18 đều có đầu dưới dương. Cả hai vẫn thiếu điều kiện chính đã khóa. Hơn nữa PQ thay đổi trái dấu ở hai đối chứng. Không tuyên bố lợi ích của pha hay quan sát tương quan chéo, không thay ứng viên bằng một đối chứng.

[Hiệu FAD](../../artifacts/10_extension/v5/post_c3b/r18/fad_intervals.csv) từ hình nhúng gộp so với A0 là −0,045533, khoảng phân vị ghép [−0,066670, −0,041355]. Có dùng khoảng jackknife nhóm dự phòng cho cặp này, giữ cả phương pháp và tâm riêng trong CSV. So với M0, FAD tăng +0,008357 [0,004919, 0,013642] theo khoảng phân vị ghép. Không chọn một mốc có lợi để kết luận. Chi phí 27.815,9961 giây CPU và 1.724,2728 giây GPU theo đồng hồ trong các phiên. Bốn lần thu quyền tính FAD và hai lần thu quyền học đều đã kiểm 403.

## Kết luận phản biện

Đóng hướng H theo đăng ký. Giữ năm hệ trong tập so sánh R20 và không thay quy tắc P. Kết quả cho một giới hạn thực nghiệm của so khớp theo PQ khi thiếu ngưỡng tuyệt đối. Chưa có xác nhận độc lập, chưa đủ sức thuyết phục ICME cho một phương pháp mới.

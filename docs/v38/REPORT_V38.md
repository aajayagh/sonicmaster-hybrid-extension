# Kết quả V38

Chưa có phương pháp V38 nào được xác nhận. [V37](../v37/NO_C4_REPORT.md) kết thúc với hai tiêu chí không đạt. Sáu luật ở r06 qua các ngưỡng điểm trên Val nhưng chưa chứng minh được lợi thế tại cùng PQ.

## R0 · Dữ liệu và nguồn chứng cứ

[Đã lập bản đồ](EVIDENCE_MAP.md) cho các phép so chính, tách sự kiện chạy khỏi số biến thể. Không xem Dev có gốc Official Test là nguồn hợp lệ cho quyết định V38. [Ảnh pool](pool_r0.csv) chưa cấp bất kỳ quyền đọc tạm nào. [Sổ phiên](LEASE.md) ghi riêng trường hợp trạng thái không rõ. Tại thời điểm R0 chưa có phép đo mới.

## R06 · Gate tuyệt đối và so sánh cùng PQ

**Cả sáu cấu hình mới đạt ngưỡng nhóm trên Val phát triển, không cấu hình nào vượt đối chứng đầy đủ tại cùng PQ theo tiêu chí đã đăng ký.** Không chọn ứng viên và không mở R3. [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r06/protocol.json) ở 320ae32 trước khi chạy, [phản biện](SELF_REVIEW_R06.md), [kết quả thô](../../artifacts/10_extension/v5/post_c3b/r06/result.json), [bảng chính](../../artifacts/10_extension/v5/post_c3b/r06/policies.csv).

### Đơn vị và đối chứng

Tái sử dụng đúng phép đo từng clip của 80 nguồn, 560 clip thuộc Val sạch. Không sinh tín hiệu mới. Luật t35k5 giữ EnvA0 κ=0,5 nếu u nhỏ hơn 0,35, còn lại dùng A0 gốc. t50 và t65 lần lượt dùng 0,50 và 0,65. k0 giữ M0, k10 dùng κ=1. Chỉ u của radar mù từ lượt suy luận đã đóng được dùng để định tuyến. Tất cả clip đều được chấm. Tên nhãn được mở ở bước đánh giá. Mỗi lượt bootstrap theo nguồn giữ đủ bảy biến thể. FAD dùng các embedding tương ứng thật rồi mới lấy hiệu ghép cặp.

| Luật | ΔPQ so A0 [KTC95] | SSIM | KL×1000 | FAD | Clip | Bright | Qua gate tuyệt đối |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | −0,04576 [−0,08143, −0,01634] | 0,78908 | 0,75479 | 0,07887 | +0,08409 | +0,06282 | Không |
| t35k0 | −0,02059 [−0,05338, 0,00511] | 0,77643 | 0,76231 | 0,07497 | −0,00365 | +0,04561 | Có |
| t50k0 | −0,03243 [−0,06631, −0,00541] | 0,78207 | 0,76146 | 0,07640 | −0,00372 | +0,05694 | Không |
| t65k0 | −0,03705 [−0,07158, −0,00884] | 0,78565 | 0,75675 | 0,07666 | −0,00404 | +0,05846 | Không |
| t35k5 | −0,02157 [−0,05486, 0,00444] | 0,77730 | 0,74444 | 0,07463 | −0,00356 | +0,02489 | Có |
| t35k10 | −0,02536 [−0,05963, 0,00115] | 0,77693 | 0,77810 | 0,07513 | −0,00354 | +0,00605 | Có |
| t50k5 | −0,03336 [−0,06761, −0,00582] | 0,78309 | 0,73894 | 0,07590 | −0,00360 | +0,03100 | Có |
| t50k10 | −0,03740 [−0,07266, −0,00938] | 0,78273 | 0,77233 | 0,07633 | −0,00354 | +0,00619 | Có |
| t65k5 | −0,03787 [−0,07320, −0,00946] | 0,78684 | 0,73266 | 0,07611 | −0,00377 | +0,03192 | Có |
| t65k10 | −0,04193 [−0,07839, −0,01270] | 0,78656 | 0,76662 | 0,07651 | −0,00363 | +0,00620 | Có |

t50k0 kiểm lại M2. Sai khác PQ so r05 là 4.65e-07, KL×1000 là 4.25e-07. Guard và FAD khớp. Không có thay đổi lớn hơn dung sai đã khóa. Gate gồm ΔPQ ≥ −0,05, ΔSSIM ≥ 0,12, KL không vượt 1,05 lần A0 và mọi guard đủ mẫu ≤ 0,05. Kết luận theo điểm, KTC của ΔPQ cả sáu luật còn bao gồm mức dưới −0,05.

### Đối chiếu tại cùng mức vận hành

| Luật | ΔSSIM so M1 [KTC95 có giao] | Lượt M1 | ΔSSIM so biên đầy đủ [KTC95 có giao] | Lượt đầy đủ | Cận dưới hiệu chỉnh |
| --- | ---: | ---: | ---: | ---: | ---: |
| t35k5 | +0,050608 [0,004672, 0,138606] | 9404 | +0,000310 [−0,001051, 0,009419] | 9859 | −2,000000 |
| t35k10 | +0,033580 [−0,000090, 0,124538] | 9639 | −0,002176 [−0,005630, −0,000100] | 9991 | −0,008141 |
| t50k5 | +0,008913 [0,001312, 0,077816] | 9907 | −0,000490 [−0,002493, 0,000802] | 10000 | −0,003257 |
| t50k10 | +0,003690 [−0,003287, 0,047698] | 9914 | −0,003107 [−0,005726, −0,001169] | 10000 | −0,006696 |
| t65k5 | +0,007237 [0,001905, 0,043520] | 9950 | +0,000753 [−0,000621, 0,001546] | 10000 | −0,001102 |
| t65k10 | +0,002086 [−0,002128, 0,016850] | 9290 | −0,001684 [−0,003604, −0,000026] | 10000 | −0,004201 |

Hỗn hợp được định nghĩa bằng xác suất chọn độc lập với đầu vào. Với mỗi điểm PQ, lấy SSIM kỳ vọng lớn nhất trên mọi dây cung hợp lệ. Không trộn waveform mới hoặc nội suy FAD. Mỗi cột số lượt có mẫu số 10.000. Biên đầy đủ có 11 điều khiển gồm cả phương án chỉ chuyển về A0. KTC có điều kiện là phân vị trên những lượt có miền chung. Cận quyết định dùng phân vị 0,025/6 sau khi đặt −2 cho lượt thiếu miền.

t50k5 có hiệu dương nếu chỉ so M1, nhưng so với biên đầy đủ, hiệu là −0,000490 [−0,002493, 0,000802]. t65k5 cho lợi thế điểm lớn nhất trên biên đầy đủ, song cận dưới −0,001102 không đạt. Không tuyên bố cải thiện chỉ từ việc qua ngưỡng. Tất cả luật ghép vẫn qua gate tuyệt đối trong 80 lần bỏ từng nguồn. Riêng t35k0 có tám lần đảo kết luận bright. Giữ nguyên mọi nguồn ở điểm chính.

### Tham số, số lần thử và chi phí

Trên lưới 3 × 3, PQ trung bình theo ngưỡng từ thấp đến cao là 7,62435, 7,61246, 7,60790. SSIM tương ứng là 0,77689, 0,78263, 0,78635. Theo κ từ 0 đến 1, SSIM biên là 0,78138, 0,78241, 0,78207. Đây là thống kê mô tả, không suy ra độ quan trọng ngoài lưới. Chi tiết mọi ô và phần tương tác ở trường importance. Đã ghi 1 vòng V38, 6 ứng viên và 2 đối chứng mới, thêm 9 mốc có trước. Không cộng các tổ hợp bootstrap thành biến thể.

[Chín phiên Kaggle](../../artifacts/10_extension/v5/post_c3b/r06/receipts.json) gồm tám phần lấy mẫu và một bộ gộp. Tổng thời gian bên trong worker là 337,17 giây, dùng 0 giờ GPU. Không cộng thời gian chờ, khởi tạo hay tải tệp. Không diễn giải số này thành thời gian chạy nối tiếp hoặc CPU core-hour. Đã thu đủ ba quyền tạm và kiểm HTTP 403. SHA-256 kết quả ff9e9f596ed2c1f1a796020e8195f5c47df770e0459d9f5987c6e75ccd6f3047.

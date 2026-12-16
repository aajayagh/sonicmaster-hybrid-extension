# R31 · Phản biện dự báo mức và sai phân có dấu

**Không đề cử joint31.** Cùng mức PQ với hỗn hợp đối chứng, chênh SSIM âm và khoảng ghép 95% nằm dưới 0. Tỷ số lỗi clip cũng trượt. Đóng hướng này theo giao thức.

[Thiết kế](SELF_REVIEW_R31_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r31/protocol.json) · [Huấn luyện](../../artifacts/10_extension/v5/post_c3b/r31/training.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r31/receipts.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r31/result.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r31/review_tables.md).

## So với hệ cố định, có thực sự cải thiện?

| joint31 trừ A0 | Điểm | Khoảng ghép 95% |
|---|---:|---:|
| PQ | −0,046608 | [−0,080845, −0,016464] |
| SSIM | +0,204285 | [+0,191138, +0,217268] |
| KL × 1.000 | −0,128632 | [−0,162802, −0,091246] |
| FAD gộp | −0,053483 | [−0,074079, −0,051881] |

Ba chỉ số đầu dùng BCa theo bản thu. FAD dùng phân vị hiệu trên từng lượt ghép sau khi gộp embedding. Kiểm thêm tâm jackknife −0,038460 với khoảng t [−0,050982, −0,025938]. Hiệu PQ qua ngưỡng điểm −0,05 dù khoảng chưa bảo đảm biên này. So với M0, SSIM tăng 0,013320 [0,012109, 0,014537] và PQ giảm 0,000845 [−0,010108, +0,009000]. Trên 214 đoạn có vang, chênh PQ với A0 là −0,132651. Đây là phân nhóm mô tả.

Khi so với local31, damp31 và edge31, chênh SSIM đều dương nhưng PQ đều giảm. Chẳng hạn với damp31, thêm sai phân dự báo tăng SSIM 0,007406 [0,006718, 0,008102] và giảm PQ 0,021705 [−0,028260, −0,016893]. Bốn nhánh cùng một mạng nên không tách tác động của việc học nhiều đầu ra hay hạt giống. Teacher dùng prompt.

## Có phải do đưa thêm đối chứng vào cùng vòng?

Không. M1 không ghép được PQ tại tâm, chỉ 4.329 trong 10.000 lượt có hỗ trợ. Không dùng khoảng có điều kiện của M1 làm bằng chứng. Với 198 hệ trước, chênh SSIM −0,001817 [−0,002783, −0,001111]. Thêm ba đối chứng cùng mạng cho kết quả giống hệt trên tất cả các trường, đủ 10.000 lượt. Kiểm riêng xác suất 0,804370 của median23, còn lại free29, bằng cả hai tọa độ. Sai số nội suy thấp hơn 10⁻⁹. Đây là hỗn hợp ở cấp chính sách. Không phối lại dạng sóng để tính điểm.

## Kết luận có phụ thuộc một bản thu?

[Bỏ lần lượt 80 bản](../../artifacts/10_extension/v5/post_c3b/r31/omissions.csv) cho khoảng chênh SSIM từ −0,001922 đến −0,001645. Tất cả đều âm. Ngược lại, cờ clip nhạy với một bản. Trên 96 đoạn của 63 bản, tỷ số +0,376946 [−0,038918, +0,429507] vượt 0,05. Trong 15 thuộc tính đủ điều kiện, chỉ clip trượt. [Hai cờ thay đổi](../../artifacts/10_extension/v5/post_c3b/r31/guard_changes.json) được kiểm riêng với bảng sai số từng đoạn.

- Bỏ 1458848 đưa clip về −0,025382 và làm các ngưỡng điểm cùng đạt. Ở đoạn 1458848_deg7, sai số độ phẳng phổ của đầu vào là 0,00501524, A0 là 0,00046733 và joint31 là 0,00266275. Chênh SSIM cùng PQ vẫn âm khi bỏ bản này.
- Bỏ 632410 làm bright đổi từ +0,026393 sang +0,055186. Khi đó cả clip và bright trượt. Còn 78 lần chỉ trượt clip. Giữ mọi bản trong phép so chính và không chọn lại hệ từ kiểm tra này.

## Kiểm tra nguồn và giới hạn

Một GPU riêng tư 514,362 giây, 420 bản train SonicMaster, 2.940 đoạn, seed 42, 10 epoch, 2.100 bước, mạng 26.457 tham số. Không dùng PQ trong loss. Đã kiểm nạp lại và đóng quyền đọc tạm, xác minh HTTP 403. Ba CPU dùng 20.591,810 giây cộng dồn, trong ngân sách 18 giờ. [Điều phối một chủ](SELF_REVIEW_PRIMARY_REDUCTION.md) chỉ đổi đường dẫn kho và chủ phiên tổng hợp, mã tính giữ nguyên. Cả hai lượt dựng gồm 560 đoạn, cùng SHA trọng số và chẩn đoán chu trình khớp. Điểm PQ và SSIM 198 hệ lịch sử có sai lệch ghi nhận bằng 0. Đủ 25 so sánh ghép, 80 bản Val, bảy phiên bản mỗi bản, lấy lại theo bản với seed 42.

Chỉ joint31 được xét trước khi chạy. Việc xét lặp trên Val và dùng cùng teacher khiến các khoảng không cho biết khả năng khái quát sang bản thu mới. Không chỉnh hệ số của bộ giải sau khi biết điểm. Tiếp tục common32 theo giao thức đã khóa riêng. Không dùng R31 để chọn tham số R32.

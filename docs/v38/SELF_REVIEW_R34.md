# R34 · Phản biện riêng sau khi đo mômen trên dạng sóng

**Không đề cử lapped34.** Phép chiếu đưa dạng sóng gần mômen của nền hơn, đồng thời tăng sai khác với bản sạch. Hai điều kiện chọn đều trượt. Đóng hướng này theo [thiết kế](SELF_REVIEW_R34_DESIGN.md). Không đổi kích thước khối, đổi sang đối chứng hoặc sửa theo một nguồn.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r34/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r34/receipts.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r34/result.json) · [Bảng đối chiếu](../../artifacts/10_extension/v5/post_c3b/r34/review_tables.md)

## Việc giữ mômen có thực sự thành công?

Đã kiểm đăng ký 53dc1f5 trên origin. [Sửa điều phối](SELF_REVIEW_R34_PREFLIGHT.md) chỉ tác động cách giữ biến biên nhận trên máy chủ khi cấp ba phiên dựng. Khâu tổng hợp giữ nguyên. Đã kiểm bốn phiên CPU v1, riêng tư, tắt mạng, sổ cấp, gói đã gửi và hai kho số chỉ chủ đọc. Thời gian cộng dồn 22.112,411 giây theo đồng hồ chương trình, dưới 18 giờ. Không huấn luyện thêm. Mỗi nhánh dựng lại đúng mã của 560 đầu ra free29. Độ lệch PQ và SSIM lớn nhất ghi nhận trên 205 hệ trước bằng 0.

Mỗi nhánh xử lý 1.444.800 khối, không có khối nào cần giữ nền do thiếu hạng đích. Sai số Gram từng khối của lapped34 trước xuất dưới 4 × 10⁻¹⁵ trong hệ tọa độ đã quay. Không thể suy từ đó ra tính bất biến khi dịch cửa sổ, thay độ dài hoặc lượng tử hóa. Đo lại ở hệ tọa độ thời gian gốc trên cửa sổ Hann, lấy tổng sai khác Frobenius chia tổng vết ma trận tham chiếu. Không có đoạn tham chiếu im hoàn toàn.

| lapped34 trừ free29 sau xuất | Hiệu | Khoảng ghép 95% |
|---|---:|---:|
| Khoảng cách tới b100k5 | −0,0520914 | [−0,0567136, −0,0476600] |
| Khoảng cách tới bản sạch | +0,0016489 | [+0,0002423, +0,0032547] |
| Sai số độ rộng | +0,0021048 | [+0,0012697, +0,0030404] |

Hai mẫu số khác nhau, không so trực tiếp độ lớn giữa hai dòng đầu. Cả hai dấu đều bền khi bỏ lần lượt từng bản. So với energy34, giữ thêm quan hệ kênh làm khoảng cách tới bản sạch tăng 0,001034 [0,000689, 0,001506]. So với direct34, chênh nhỏ theo hướng ngược lại, −0,000012 [−0,000020, −0,000004]. Thiếu nhánh chỉ giữ năng lượng trên khối rời để ước lượng tương tác đầy đủ. Không có kết luận về nghe, pha hay lợi ích ở miền mới.

## Đối chứng nào đổi dấu kết quả?

| So lapped34 với A0 | Hiệu | Khoảng ghép 95% |
|---|---:|---:|
| PQ | −0,031799 | [−0,066137, −0,001728] |
| SSIM | +0,203073 | [+0,189991, +0,216123] |
| KL × 1.000 | −0,142463 | [−0,171461, −0,113760] |
| FAD gộp | −0,055403 | [−0,075867, −0,053978] |

80 bản, 560 đoạn, 10.000 lượt ghép theo bản, seed 42. Ba dòng đầu dùng BCa. Dòng FAD dùng phân vị hiệu từ embedding gộp từng lượt. Tâm jackknife 20 nhóm −0,040403 có khoảng t [−0,052577, −0,028228]. Hai cách khác rõ về độ lớn. So với M0, PQ tăng 0,013964 và SSIM tăng 0,012107. Điểm PQ vượt sàn nhưng cận dưới so với A0 dưới −0,05. Trên 214 đoạn có vang của 79 bản, hiệu PQ −0,100715 [−0,139656, −0,066112], chỉ mô tả.

- M1 cho cận +0,015872 với 9.809 lượt có hỗ trợ. Với 205 hệ cũ, hỗn hợp free29 và mirror32 cho chênh +0,000259 [−0,000470, +0,000834]. Dù chưa đưa hai hệ mới vào, cận đã âm.
- Với đủ 207 đối chứng, điểm đổi dấu trong khi cả 10.000 lượt vẫn ghép được. Xác minh lại cả hai tọa độ từ xác suất 0,9376676713504786 cho energy34 và phần còn lại cho median23, sai khác dưới 10⁻⁹. Chênh −0,000255 [−0,000483, −0,000152], cận quyết định −0,000483. Riêng energy34 cũng cao hơn lapped34 ở cả PQ và SSIM. Nó trượt clip và chỉ là đối chứng. Không tuyên bố một phương pháp khả dụng thay thế từ hỗn hợp này.

## Có phải chỉ một bản gây thất bại?

Chỉ thuộc tính clip trượt, +0,108033 [−0,039311, +0,125513] trên 96 đoạn từ 63 bản. Ngưỡng áp ở điểm. Số 972.329 mẫu vượt biên trước khi chặn là đại lượng khác. [Kiểm cờ đổi](../../artifacts/10_extension/v5/post_c3b/r34/guard_changes.json) cho thấy chỉ khi bỏ 1458848 thì tỷ số đổi phía, còn −0,025971. Sai số độ phẳng của đoạn 1458848_deg7 đã ghi là 0,00501524 ở đầu vào, 0,00046733 ở A0 và 0,00111071 ở lapped34. Sai số tuyệt đối không cho biết hướng lệch.

Đọc riêng [80 lần bỏ bản](../../artifacts/10_extension/v5/post_c3b/r34/omissions.csv). Chênh SSIM luôn âm, từ −0,000273 đến −0,000224. Loại một bản không thể giải quyết cả hai điều kiện. Giữ toàn bộ nguồn, không điều chỉnh theo tên bản. Đã kiểm 19 phép so ghép, đủ 15 thuộc tính và hai quyết định từ các trường gốc. 45 ứng viên qua 19 vòng gồm 29 đạt điểm, 5 vượt cận và 0 đạt cả hai. Kết quả phát triển có lặp lại dữ liệu, chưa có phép xác nhận mới.

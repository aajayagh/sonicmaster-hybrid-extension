# Phản biện riêng R16 sau khi thu đủ 17 phiên hợp lệ

**Không đề cử ứng viên.** Cả hai cách dùng mức dự đoán đều vượt đường biên ở cùng PQ. n100k5 trượt điều kiện PQ, airy và boom. h100k5 trượt clip. Không thay độ rộng, giới hạn dB hoặc quy tắc xếp hạng. Không dùng kết quả từ lần bỏ nguồn làm quyết định.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/r16/receipts.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/r16/result.json) · [bảng ghép cặp](../../artifacts/10_extension/v5/post_c3b/r16/review_tables.md) · [khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r16/fad_intervals.csv) · [đối chiếu điểm ảnh hưởng](../../artifacts/10_extension/v5/post_c3b/r16/influence.json).

## Đối chứng và độ bền

Đã đọc lại [điều kiện](../../scripts/v38/eligibility.py) và đối chiếu đầu ra với bản ghi đã gộp. Không có đề cử. Mốc cũ gồm 159 hệ, sai lệch cực đại bằng 0 ở PQ, SSIM, KL, FAD và các tỷ số thuộc tính. Không có điểm từ [lần lỗi](../../artifacts/10_extension/v5/post_c3b/r16/failure_onlyx16.json). Bản [sửa chẩn đoán](../../artifacts/10_extension/v5/post_c3b/r16/repair_onlyx16.json) giữ gói số và kiểm SHA, xuất đủ 560 đoạn ở lần r2. Chỉ lần r2 có trong bảng đo. Sổ chi phí dự phòng một giờ cho lần lỗi, không ghi đó là thời gian đo thực.

1. **Mức tăng có do đối chứng yếu?** So với toàn bộ 162 đối chứng, n100k5 có hiệu SSIM 0,005483 [0,004150, 0,006935] và cận 0,003961. h100k5 có 0,002747 [0,001687, 0,004633] và cận 0,001557. Cả 10.000 lượt mỗi hệ có miền. Cả 80 lượt bỏ từng bản thu giữ dấu dương, lần lượt trong [0,005209, 0,005675] và [0,002500, 0,002948]. Hai cặp đầu mút đều gồm các hệ trượt ít nhất một cổng. Biên này cho biết độ khó ở cùng điểm kỳ vọng, không phải danh sách triển khai. Riêng M1 không có đoạn phù hợp tại điểm gốc n100k5, chỉ 1.324 lượt có miền. Không dùng khoảng có điều kiện đó để kết luận.
2. **Trung vị có phải phương án an toàn?** ΔPQ của n100k5 là −0,054183 với khoảng [−0,088511, −0,023333]. Điểm thấp hơn sàn −0,05. Trên 27 đoạn thuộc 26 nguồn, airy đạt 0,201012 [0,059309, 0,369410]. Trên 12 đoạn thuộc 12 nguồn, boom đạt 0,069777 [0,030509, 0,103452]. Bỏ từng nguồn không đủ đảo hai quyết định này. Việc một khoảng đi qua ngưỡng không thay luật xét tại điểm.
3. **Độ rộng thay đổi theo thời gian có được kiểm chứng riêng?** h100k5 hơn fixed16 về PQ 0,005543 [0,004218, 0,007255], còn hiệu SSIM là 0,000058 [−0,000244, 0,000268]. So với n100k5, h100k5 tăng PQ 0,019851 nhưng giảm SSIM 0,002695. Tiêu chí quy đóng góp riêng cho độ rộng không đạt. Ba đầu phân vị không phải bằng chứng về độ phủ của khoảng trên bản thu mới.

## Một nguồn có quyết định toàn bộ kết quả không?

Đã kiểm từng dòng gốc cho **mọi lần thay đổi kết luận tuyệt đối** khi bỏ một nguồn của hai ứng viên. [Mã trích](../../scripts/v38/influence16.py) chỉ đối chiếu mã băm và sao chép giá trị đã đo. Đây là phân tích hậu kiểm. Không có lần chấm mới.

h100k5 có tỷ số clip 0,105700 [−0,038448, 0,122794] trên 96 đoạn thuộc 63 nguồn. Chỉ khi bỏ bản thu 1458848 thì tỷ số xuống −0,025396 và hệ qua các điều kiện điểm. Hiệu SSIM ở cùng PQ tại lần bỏ đó vẫn dương 0,002832. Chỉ một đoạn trong bảy phiên bản của nguồn có thẻ clip, mã 1458848_deg7.

| Sai số tuyệt đối đã ghi | Đầu vào | A0 | M0 | paired | n100k5 | h100k5 | fixed16 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Độ phẳng phổ | 0,00501524 | 0,00046733 | 0,00097698 | 0,00056344 | 0,00035769 | 0,00109680 | 0,00101238 |

**Đính chính ngày 16/12.** Ô M0 ở trên dùng [bản PCM24](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json) từ panel0. Bản trích cũ dùng trường cùng tên của c3b, 0,00240076. Giữ nguyên tệp trích gốc để kiểm toán. Hàm score_inputs trong [bộ gộp](../../scripts/v38/summary.py) vốn đọc panel0 cho M0. Phép bỏ nguồn đổi kết luận riêng ở chỉ số clip của M0. M0 vẫn trượt bright.

Nguồn này cũng từng đảo quyết định của M0 ở [V37](../v37/NO_C4_REPORT.md). Trên cùng mẫu, R13 paired và R15 g100k5 vẫn qua cổng clip, fixed16 cũng trượt và cũng đảo nếu bỏ riêng nguồn đó. Dữ liệu xác định tính nhạy với bản thu và phép xử lý. Không có bằng chứng bản thu sai, hỏng nhãn, hoặc số mẫu bão hòa tăng. [Bộ chấm](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py#L389-L402) lấy sai số độ phẳng phổ. Không suy ra chiều sai lệch từ trị tuyệt đối. Không loại bản thu, không xây bộ nhận dạng đoạn này và không thay tỷ số bằng trung vị.

## Quyết định

Giữ cả năm hệ trong tập đối chứng. Đóng cách điều chỉnh mức theo phân vị đã đăng ký, không chỉnh lại khi biết điểm. R17 và R18 đã đăng ký trước khi thu điểm gộp này. Tiếp tục cả hai theo thứ tự ưu tiên. Có thể nghiên cứu độ nhạy của phép đo trên toàn bộ dữ liệu đã chạm theo một giao thức chẩn đoán riêng. Không sửa giao thức R16, không bỏ phép thử vì một ngoại lai, không xác nhận R3 hoặc chấm chính thức.

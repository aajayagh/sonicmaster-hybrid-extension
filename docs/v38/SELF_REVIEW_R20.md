# Phản biện riêng R20 · Phân bổ năng lượng theo thời gian

**Không đề cử time20.** Hai lý do độc lập là tỷ số clip vượt giới hạn trên toàn mẫu và cận dưới SSIM tại cùng PQ âm. Không thể giải quyết cả hai bằng cách bỏ một bản thu. Giữ đủ mọi nguồn và đóng hướng T theo đăng ký.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r20/protocol.json) · [Thiết kế](SELF_REVIEW_R20_DESIGN.md) · [Số liệu](../../artifacts/10_extension/v5/post_c3b/r20/review_tables.md) · [Kết quả gốc](../../artifacts/10_extension/v5/post_c3b/r20/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r20/receipts.json) · [Khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r20/fad_intervals.csv).

## Liệu điểm SSIM dương có bền?

Khớp PQ trên 178 đối chứng cho hiệu +0,000263 [−0,000899, +0,000640]. Đủ 10.000 lượt có miền, cận quyết định −0,000899. Mọi lần bỏ riêng một nguồn đều dương nhưng không mô tả được việc thay đồng thời nhiều trọng số nguồn và dựng lại biên trong mỗi lượt. Hai đầu mút n100k5 và h100k5 đều trượt điều kiện riêng của chúng. Không diễn giải phép so thành thắng một cấu hình triển khai được. M1 không có điểm khớp tại mẫu quan sát, chỉ có 4.932 lượt có miền. Khoảng điều kiện dương của M1 không thay được kiểm tra chính.

| So với A0 | Hiệu | Khoảng 95% ghép theo bản thu |
|---|---:|---:|
| PQ | −0,045944 | [−0,081210, −0,016368] |
| SSIM | +0,203985 | [+0,190645, +0,216994] |
| KL × 1000 | −0,071832 | [−0,112353, −0,028802] |
| FAD | −0,050273 | [−0,071011, −0,048262] |

Bảng dùng BCa cho ba hàng đầu và phân vị hiệu FAD trên embedding gộp từng lượt cho hàng cuối. Bảng FAD đầy đủ giữ cả khoảng BCa [−0,052443, −0,040334] và khoảng t bỏ nhóm [−0,047933, −0,022892]. Giá trị trung tâm theo jackknife là −0,035413, khác hiệu trên mẫu gốc. Chưa thể coi độ lớn của hiệu FAD là ổn định theo cách ước lượng. Điểm PQ nằm trên sàn, cận dưới qua phía dưới sàn. Không suy ra bảo đảm không thua kém.

## Có thể giải thích kết quả bằng một bản thu không?

Clip là thuộc tính duy nhất trượt. Trên 96 đoạn của 63 bản, tỷ số bằng 0,579400 [−0,044603, 0,659103]. [R19](SELF_REVIEW_R19.md) đã xác định 1458848 đóng góp 86,87% mẫu số lỗi đầu vào. Chỉ khi bỏ bản này tỷ số mới qua, xuống −0,029862 và cổng điểm tổng thể đổi sang đạt. Tại lần bỏ đó hiệu SSIM trên biên là +0,000229. Đây vẫn là một điểm bỏ nguồn, không phải cận bootstrap mới. Không dùng lần bỏ này để thay số chính hoặc sửa mô hình. Phép kiểm độ phẳng phổ không đếm mẫu waveform bão hòa.

## Có bằng chứng cho từng thành phần không?

So với free20, bảo toàn tổng năng lượng theo bin cho ΔPQ +0,003797 [0,002847, 0,005002] nhưng ΔSSIM −0,000197 [−0,000288, −0,000075]. So với mean20 không học, ΔSSIM +0,009418 [0,008367, 0,010218]. [Luật diễn giải](../../scripts/v38/component_claims.py) yêu cầu cả tiêu chí chính và phép so trực tiếp. Không thành phần nào đủ điều kiện kết luận lợi ích riêng. Không thay time20 bằng đối chứng. Dung sai bảo toàn đạt ở 560 đoạn, sai lệch lớn nhất 3,16 × 10⁻⁷. Đó là tính chất trước tổng hợp, không phải cam kết về thuộc tính clip sau xuất.

## Kiểm tra bằng chứng và quyết định

[Kiểm biên nhận](../../scripts/v38/audit20.py) và [kiểm độc lập điều kiện](../../scripts/v38/eligibility.py) cùng cho tập đề cử rỗng. Có đủ 174 hệ cũ, 5 dạng sóng mới trên 80 bản và 560 đoạn. Bootstrap ghép theo bản thu với seed 42. Kết quả có SHA-256 `c88c9bce01de164a0ba42abba6bbea39740f360d72677a6a77eae7c4c9a6dbc8`. 17 phiên v1 riêng tư, tổng đồng hồ worker 29.145,056 giây CPU và 1.350,724 giây GPU. Sáu quyền tạm đóng, đã xác nhận 403 gồm hai quyền học và bốn quyền FAD. Chủ kho không còn cộng tác viên. Chưa có bằng chứng ngoài miền. Chuyển ưu tiên sang P, vẫn giữ điều kiện khởi động R23. Chưa mở R3, R4 hoặc hai tập khóa.

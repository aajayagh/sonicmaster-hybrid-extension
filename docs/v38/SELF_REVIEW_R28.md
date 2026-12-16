# R28 · Phản biện độc lập về việc chuyển giữa hai mức hiệu chỉnh

**Không đề cử rise28.** [Thiết kế](SELF_REVIEW_R28_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r28/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r28/receipts.json) · [Số gốc](../../artifacts/10_extension/v5/post_c3b/r28/result.json) · [Bảng so sánh](../../artifacts/10_extension/v5/post_c3b/r28/review_tables.md) · [Bỏ từng bản](../../artifacts/10_extension/v5/post_c3b/r28/omissions.csv).

## Có khớp đăng ký không?

Đã kiểm riêng phiên v1 CPU không Internet, đúng hai kho số cùng chủ, không cộng tác viên, ACK và SHA gói. Giao thức đã có ở 4b8a8c9 trước LEASE. Không cấp quyền tạm. Phiên mất 65,044 giây bên trong chương trình, không gồm công tạo đầu ra R16. Đối chiếu từng dòng CSV với bảng gốc và thứ tự nguồn đã ghi ở R25. Đủ 160 dòng, hai chính sách nhân 80 lần bỏ một bản. Lệch tại các mốc PQ và SSIM cũ bằng 0. Đẳng thức tổng của cặp luật bù nhau sai tối đa dưới 1,78 × 10⁻¹⁵ cho ba đại lượng cộng được và dưới 2,43 × 10⁻¹⁷ với tỷ số thuộc tính ở điểm gốc. FAD không có đẳng thức này.

## Lợi ích của quyết định hay của chính các bộ xử lý?

Trong 560 đoạn, rise28 trả trung vị 98 lần và khoảng 462 lần. Có 48 bản dùng cả hai. Trực tiếp so với h100k5 cố định, SSIM tăng 0,000690 [0,000408, 0,001040] đồng thời PQ giảm 0,002710 [0,001197, 0,004638] theo độ lớn. Phép so này không giữ mức vận hành.

| Tập đối chứng của rise28 | Chênh SSIM | Khoảng 95% có giao | Số lượt khớp | Cận có phạt |
|---|---:|---:|---:|---:|
| Chỉ hai đầu gốc R16 | +0,000323 | [−0,000004, 0,000635] | 9.995 | −0,000007 |
| M1 | +0,022346 | [0,013297, 0,084663] | 9.516 | −2 |
| Qua T và X | +0,000261 | [−0,000262, 0,000583] | 10.000 | −0,000262 |
| Đủ 181 gồm luật đảo | +0,000261 | [−0,000267, 0,000583] | 10.000 | −0,000267 |

Cả 80 lần bỏ một bản giữ chênh điểm dương ở phép so chính. Cận đăng ký vẫn âm. Hai đầu mút là h100k5 và time20. Cả hai trượt clip và đều được giữ làm đối chứng. Kiểm độ nhạy thứ cấp theo R27 trên 362 tọa độ cho miền [−0,002471, 0,001898] với khả năng khớp được bảo đảm trong hộp. Không đồng nhất độ rộng với miền R27 hiệu chỉnh trên nhiều bảng.

## Kiểm tra ảnh hưởng của từng bản

Ở điểm đầy đủ, PQ so A0 là −0,037041 [−0,071567, −0,006765]. SSIM tăng 0,202836 [0,189719, 0,215945]. KL × 1000 giảm 0,111120. Chỉ clip trượt điểm. Tỷ số lỗi độ phẳng phổ trên 96 đoạn của 63 bản bằng 0,106087 [−0,034576, 0,122873]. Bỏ nguồn 1458848 thì tỷ số xuống −0,022449, toàn bộ cổng điểm đảo sang đạt và chênh tại cùng PQ bằng 0,000252 ở lần bỏ đó. Bỏ 632410 thì bright lên 0,064372. Giữ cả hai bản. Không diễn giải độ phẳng thành số mẫu sóng bão hòa.

Luật đảo trả trung vị 462 lần, trượt PQ, airy và boom. Có bốn lần bỏ bản làm bright trượt và một lần làm boom đạt. Không lần bỏ nào làm luật đảo đạt đồng thời các cổng điểm. Vai trò chỉ là đối chứng.

## Giới hạn kết luận

Hiệu FAD gộp so với A0 ở mẫu đầy đủ là −0,054782. Phân vị của các hiệu ghép là [−0,075470, −0,053356]. Cách dự phòng dùng tâm jackknife −0,039631 và khoảng [−0,052163, −0,027099]. Không gán khoảng sau cho tâm trước. Không suy ra sở thích nghe.

Kết quả hẹp ở cặp dự báo đã học và tập phát triển đã xem nhiều lần. Đóng phép chọn dấu. Không đổi chiều, không thêm ngưỡng và không dùng một bản riêng để học luật. Giữ ưu tiên xử lý P và R26. R23 chỉ khởi động nếu điều kiện gốc được thỏa.

# R32 · Phản biện sau thử pha chung

**Không đề cử common32.** Khi giữ nguyên biên độ đích, một lượt chỉnh pha giảm sai số chênh pha so với free29. Lợi thế SSIM ở cùng PQ chưa đạt ngưỡng và tỷ số clip vượt trần. Đóng hướng một bước theo đăng ký. Không thay bằng đối chứng hoặc chỉnh số vòng.

[Thiết kế](SELF_REVIEW_R32_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r32/receipts.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r32/result.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r32/review_tables.md)

## Có thể so sánh với kết quả cũ không?

Đã kiểm trên origin phần đăng ký tại 93216ce và hồ sơ của cả R29 và R31. Hai cách dựng tái tạo từng tệp free29, đủ 560/560 mã mỗi cách. Giữ điểm đã có. Cả 202 hệ trước khớp PQ và SSIM với độ lệch cực đại ghi nhận bằng 0. [Thay đổi sau đăng ký](SELF_REVIEW_PRIMARY_REDUCTION.md) chuyển nơi gộp về chủ của các phiên dựng, giữ mã và các số đầu vào. Kết quả của ba phiên riêng tư không mạng khớp biên nhận. Kho mới có chín tệp, chỉ chủ được truy cập. Tổng thời gian trong ba phiên là 21.585,612 giây CPU, dưới 18 giờ cộng dồn. Không có phiên học thêm.

| common32 trừ A0 | Hiệu | Khoảng ghép 95% |
|---|---:|---:|
| PQ | −0,033379 | [−0,067372, −0,003691] |
| SSIM | +0,203154 | [+0,190042, +0,216190] |
| KL × 1.000 | −0,122578 | [−0,159191, −0,082560] |
| FAD gộp | −0,054964 | [−0,075655, −0,053614] |

Gồm đủ 80 bản Val đã dùng, bảy phiên bản mỗi bản. 10.000 lượt lấy mẫu ghép theo bản, seed 42. Ba hàng đầu dùng BCa. Hàng cuối dùng phân vị của hiệu sau khi gộp embedding ở từng lượt. Ước lượng jackknife cho tâm −0,039765 và khoảng t [−0,052008, −0,027522]. Không xem độ lớn của FAD là ổn định. Ngưỡng PQ xét điểm. Cận dưới thấp hơn −0,05. Trong 214 đoạn có vang từ 79 bản, hiệu PQ −0,111016, chỉ mô tả.

## Đối chứng nào có thể làm kết luận thay đổi?

Trực tiếp so với M0, PQ tăng 0,012384 [0,002977, 0,022405] và SSIM tăng 0,012189 [0,011034, 0,013349]. M1 cho cận điều chỉnh +0,013842 với 9.821 lượt ghép được. So với free29, SSIM tăng 0,000315 [0,000280, 0,000353] nhưng PQ giảm 0,001482 [0,001123, 0,002076]. Hai phép so này chưa trả lời câu hỏi đã đăng ký.

So với 204 đối chứng, chênh SSIM tại cùng PQ là −0,000014 [−0,000523, +0,000014]. Đủ 10.000 lượt có hỗ trợ. Cận quyết định −0,000523. Kiểm riêng hai tọa độ từ trọng số 0,0810393 cho median23 và phần còn lại cho free29, sai số dưới 10⁻⁹ khi dùng trọng số gốc. Với 202 hệ trước, điểm và hỗn hợp giống nhau nhưng đầu trên khoảng là +0,000076. Hai hệ cùng vòng có thể thay đổi biên khi lấy mẫu lại dù không tham gia hỗn hợp ở tâm. Khoảng chứa 0 không chứng minh tương đương.

## Kết luận có do một bản duy nhất không?

Trong 15 thuộc tính đủ điều kiện, chỉ clip trượt. Tỷ số trên 96 đoạn của 63 bản là +0,323812 [−0,039357, +0,369435]. Khoảng chứa 0 vẫn phải áp trần 0,05 tại điểm. Trong [80 lần bỏ một bản](../../artifacts/10_extension/v5/post_c3b/r32/omissions.csv), 79 lần có chênh âm. Lần duy nhất dương, chỉ số 10, còn trượt clip. Lần duy nhất qua điểm, chỉ số 26, cho chênh −0,000017. Không lần bỏ riêng nào vừa qua điểm vừa có chênh dương.

[Đối chiếu cờ đổi](../../artifacts/10_extension/v5/post_c3b/r32/guard_changes.json) xác nhận chỉ bỏ 1458848 mới hạ tỷ số xuống −0,025623. Đoạn 1458848_deg7 có sai số độ phẳng 0,00501524 ở đầu vào, 0,00046733 ở A0 và 0,00235618 ở common32. Không thể suy hướng thay đổi từ sai số tuyệt đối. Tỷ số này tách khỏi 956.406 mẫu vượt biên độ trước chặn. Không được bỏ nguồn hoặc dùng mã bản để điều chỉnh.

## Ý nghĩa của chênh pha nhỏ hơn

Chi phí chênh pha so với bản sạch sau xuất giảm 0,0001993 [0,0001707, 0,0002324] so với free29. Không có đoạn trọng số 0. Đạt đúng điều kiện mô tả ở giao thức. Đồng thời sai số độ rộng tăng 0,0000059 [0,0000009, 0,0000112]. Khoảng của chênh sai số ma trận chứa 0. Mức thay đổi rất nhỏ và chưa kiểm nghe. Giữ tích chéo trước tổng hợp không bảo đảm quan hệ kênh sau xuất. Không suy ra chất lượng stereo tổng thể tốt hơn.

Đã đối chiếu 19 phép so ghép, toàn bộ chỉ số bỏ bản và quyết định từ điều kiện gốc. Không chấm lại hoặc đổi đối chứng. R34 đã đăng ký từ trước và vẫn phải gồm cả ba đầu ra R32. Giữ hai tập khóa đóng.

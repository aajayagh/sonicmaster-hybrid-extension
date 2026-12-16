# R23 · Phản biện kết quả bảo toàn hai trung bình công suất

**Không đề cử shape23.** Qua mọi điều kiện điểm, thiếu cận dưới dương của chênh lệch SSIM khi so tại cùng PQ. [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r23/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r23/receipts.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r23/result.json) · [Bảng kiểm](../../artifacts/10_extension/v5/post_c3b/r23/review_tables.md) · [Các khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r23/fad_intervals.csv).

## Có đúng kết quả đã đăng ký không?

Đã kiểm riêng SHA tệp kết quả với đầu ra và biên nhận của phiên gộp, 14 mã phiên thành công phân biệt, 189 hệ, đủ 188 đối chứng. Chỉ xét shape23. Tất cả 560 đoạn của 80 bản Val được giữ lại, bảy phiên bản mỗi bản. Đối chiếu các mốc cũ, 10.000 lượt lấy lại theo nguồn với seed 42, tổng và tỷ số sau từng lần bỏ một nguồn. Không lấy một lần bỏ để sửa điểm chính.

Năm phiên dựng, tám phần FAD và một phiên gộp dùng tổng cộng 31.192,127 giây theo đồng hồ worker. Cộng dự phòng 7.200 giây cho hai phiên hỏng vẫn dưới 40 giờ. Hai lượt hỏng trước chấm của [sum23](SELF_REVIEW_R23_REPAIR.md) và [log23](SELF_REVIEW_R23_LOG.md) có dấu vết riêng. Không cộng các yêu cầu bị từ chối vào số phiên chạy. Bốn quyền tạm đã thu hồi, xác minh 403 riêng và danh sách cộng tác viên cuối trống.

## Có bằng chứng vượt mốc cũ không?

| Hiệu shape23 trừ A0 | Điểm | Khoảng ghép 95% |
|---|---:|---:|
| PQ | −0,031705 | [−0,065859, −0,002041] |
| SSIM | +0,202503 | [+0,189469, +0,215463] |
| KL × 1000 | −0,138754 | [−0,167010, −0,110070] |
| FAD gộp | −0,055141 | [−0,075619, −0,053703] |

Ba khoảng đầu dùng BCa, FAD dùng phân vị của hiệu từng lượt từ embedding gộp. Khoảng t của jackknife 20 nhóm [−0,052549, −0,027887] thuộc về tâm hiệu chỉnh −0,040218. So với M0, hiệu PQ +0,014058 và SSIM +0,011538 đều có khoảng danh nghĩa dương. Khoảng của hiệu FAD so với M0 chứa 0.

Điểm PQ qua ngưỡng −0,05 dù cận dưới nằm dưới ngưỡng. Toàn bộ 15 tỷ số thuộc tính qua cổng, cao nhất là airy +0,032678. clip −0,019968 trên 96 đoạn từ 63 bản. Không suy ra mọi thuộc tính đều được cải thiện ở tổng thể. Nhóm có vang 214 đoạn từ 79 bản có hiệu PQ −0,096008 và SSIM +0,064656. Đây là phân tích phụ.

## Vì sao cận trực tiếp dương và 80 lần bỏ bản đều dương vẫn không đủ?

So với sum23 riêng lẻ, chênh SSIM +0,000122 [0,000012, 0,000237], nhưng PQ cũng thay đổi. Khi so cùng PQ, nghiệm trên toàn mẫu dành xác suất 0,998313 cho sum23 và phần còn lại cho e100k5. Cả hai đầu mút đều qua cổng điểm. Đủ 10.000 lượt có hỗ trợ. Chênh SSIM +0,000136, khoảng [−0,000212, +0,001042]. Cận quyết định âm. Phép so hẹp với M1 có cận +0,016489, không được thay biên đã đăng ký.

Từng lần bỏ một bản đều giữ cổng điểm và chênh dương. Mỗi lần đó chỉ đổi trọng số của một bản về 0 rồi chuẩn hóa phần còn lại. Lấy mẫu lại thay đổi đồng thời trọng số nhiều bản và tối ưu lại hỗn hợp. Dấu của 80 chênh lệch không cung cấp cận tin cậy cho phép so này. Đã xác minh lại điều kiện chọn từ các trường độc lập với danh sách đề cử của worker. Chỉ cận dưới trượt. Không suy ra tương đương.

## Có thể quy lợi ích cho việc giữ cả hai trung bình không?

Cả shape23, sum23 và log23 đều giải được 1.445.360 khung mỗi hệ, không khung nào bị bỏ do vượt biên. Sai số bảo toàn lớn nhất của shape23 trước tổng hợp là 1,641 × 10⁻⁷ khi làm tròn lên. Điều đó không bảo đảm tỷ số clip sau chuẩn hóa và ghi PCM24. Hiệu tương tác SSIM theo đăng ký +0,000166 [−0,000009, +0,000348] cũng chưa tách khỏi 0. Không khẳng định hiệp lực, lợi ích nghe hoặc khả năng khái quát. Không đổi sang sum23, không chỉnh ràng buộc theo Val. Đóng hướng R23. Giữ thứ tự xét tiếp theo như đã khóa và giữ R3 đóng.

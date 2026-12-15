# R22 · Hai sai số trái chiều trên cùng một đoạn

**Có 53 trong 81 đoạn gắn nhãn stereo giảm sai số độ rộng nhưng tăng sai số ma trận khi đổi từ power17 sang e100k5.** Kết quả phụ thuộc cách định nghĩa thay đổi nhỏ. Không khái quát cho mọi clip hoặc mọi cách xử lý. Không chọn hệ.

[Thiết kế trước khi tính bảng đồng thời](SELF_REVIEW_R22_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r22/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r22/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r22/receipt.json) · [Mã tính](../../scripts/v38/r22_worker.py).

## Đối soát riêng

Giao thức ba1a3b6 trước LEASE 05:16:04 và xác nhận gửi 05:16:07 ngày 16/12/2026. Một CPU Kaggle riêng, v1, tắt Internet, không gắn kho và không cấp quyền. Thời gian trong worker 0,378 giây. Kết quả SHA-256 a5aa095cedad42ae9a5cc603b6b97ea8136c7683a4033e10624e9c302ceef898. Đã đối chiếu lại tám bảng, 39 mốc từ R17 với lệch lớn nhất 2,78 × 10⁻¹⁷ và quyết định không đề cử. Điểm R17, 167 đối chứng, A0, M0-PCM24, hiệu FAD và mọi điều kiện giữ nguyên.

| Sai số độ rộng so với power17 | Sai số ma trận giảm | Ngang | Tăng |
|---|---:|---:|---:|
| Giảm | 20 | 0 | 53 |
| Ngang | 0 | 0 | 0 |
| Tăng | 2 | 0 | 6 |

Trong 47 bản thu có nhãn stereo, 35 có ít nhất một đoạn ở ô quan tâm, 25 có tất cả các đoạn mang nhãn ở ô đó. Hai số này khác trung bình tỷ lệ trong từng bản. Kết quả gộp không chỉ do hai nhóm hoàn toàn tách biệt. Hai mươi đoạn cải thiện cả hai sai số cũng cho thấy đây không phải sự đánh đổi bắt buộc.

## Mức độ phụ thuộc cách đếm

| Phạm vi | Số đoạn cùng chiều quan tâm | Tỷ lệ theo đoạn [KTC 95%] | Trung bình theo bản thu [KTC 95%] |
|---|---:|---|---|
| Có nhãn, dấu nghiêm ngặt | 53/81 | 0,6543 [0,5339, 0,7654] | 0,6436 [0,5160, 0,7589] |
| Cả hai thay đổi vượt 0,00001 | 51/81 | 0,6296 [0,5119, 0,7386] | 0,6152 [0,4876, 0,7323] |
| Dùng trường lỗi stereo đã lưu | 53/81 | 0,6543 [0,5339, 0,7654] | 0,6436 [0,5160, 0,7589] |
| Mọi đoạn của cặp này | 198/560 | 0,3536 [0,3018, 0,4054] | 0,3536 [0,3018, 0,4054] |

Với 10.000 lượt ghép theo bản thu, seed 42, hai đầu dưới danh nghĩa ở phép chính cùng vượt một nửa. Khi bỏ từng nguồn, các tỷ lệ lần lượt trong 0,6410–0,6753 và 0,6359–0,6576. Giữ mọi nguồn. Khi bỏ qua những thay đổi nhỏ ở cả hai trục, khoảng đồng trọng số bản thu bao gồm một nửa. Giới hạn này phải đi cùng kết luận. So sánh b100k5 với teacher17 cho 28/81 và e100k5 với b100k5 cho 2/81. Không chuyển sang cách tính hoặc cặp thuận lợi hơn.

## Vấn đề kỹ thuật cần kiểm trước khi đưa khoảng vào bài

Trong 560 đoạn, mỗi bản có đúng bảy đoạn. Theo đại số hai quy tắc trọng số phải bằng nhau trên mọi lần lấy mẫu. Ở cặp phụ b100k5 trừ teacher17, hai cận dưới lại là 0,110714 và 0,108929. [Hàm BCa](../../scripts/v36/summarize_scores.py) so bằng chính xác khi xếp lượt hòa. Chia sớm từng nhóm có thể tạo chênh lệch làm tròn, thay số lượt hòa. Đây là giả thuyết về tính toán. Không dùng khoảng thuận lợi hơn. Giữ cả số gốc, kiểm riêng bằng trọng số nguyên trên Kaggle trước khi kết luận về độ chắc của các cận.

## Phạm vi khoa học

Giả thuyết nảy sinh sau khi đã biết hai trung bình R17. Dù đã khóa câu hỏi trước khi tính đồng thời, không coi đây là kiểm định xác nhận. Đổi nguồn kênh hiệu trước chỉnh phổ còn làm đổi kết quả sau chỉnh. Khoảng cách ma trận chỉ phản ánh thống kê theo dải. Thiếu thứ tự thời gian, cảm nhận nghe và dữ liệu độc lập. [Phản ví dụ](../../learn/v38_28_width_covariance.md) cho thấy hai đại lượng có thể ngược chiều, không xác nhận mức liên quan đến nghe. Bản thảo chưa đạt R6.

## Cập nhật sau khi kiểm thứ hạng

[screen11](SELF_REVIEW_SCREEN11.md) xác nhận chênh lệch ở cặp phụ do xử lý các lượt hòa. Khoảng đồng trọng số bản thu đã quy đồng của b100k5 trừ teacher17 trên toàn bộ Val là [0,110714, 0,171429]. Không thay đổi kết quả trong bảng chính ở độ chính xác hiển thị. Không ghi đè bằng chứng trước.

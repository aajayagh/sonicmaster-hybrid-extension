# R17 · Phản biện độc lập phép ghép kênh

**Không đề cử hệ nào.** Cả hai ứng viên đạt ngưỡng tuyệt đối, song dữ liệu chưa chứng minh được lợi ích SSIM so với các đối chứng ở cùng PQ. Việc ghép kênh cho một kết quả phụ đáng báo cáo về độ rộng stereo.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r17/protocol.json) · [Đánh giá trước phép đo](SELF_REVIEW_R17_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r17/result.json) · [Bảng đối chiếu](../../artifacts/10_extension/v5/post_c3b/r17/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r17/receipts.json).

## Kiểm định quyết định

Lượt phản biện riêng của tác vụ chính. Đối chiếu kết quả với giao thức b5606f9, 14 biên nhận, SHA-256 c7e377a4595fe434490d81954f9144730d03295f35c4cf2fb63195f2de25e1a4 và 554 phép so. Lệch lớn nhất bằng 0 cho các trường điểm và guard lịch sử. Tập phát triển gồm 80 bản thu, 560 đoạn. Giữ mọi nguồn. Kiểm lại các ngưỡng từ số gốc trong [eligibility](../../scripts/v38/eligibility.py) độc lập với kết luận của bộ gộp. Cả hai chỉ vướng cận dưới điều chỉnh. Không có quyền thay đối chứng vào vị trí ứng viên.

| Ứng viên | ΔSSIM tại cùng PQ [KTC 95%] | Cận dưới điều chỉnh | Miền khi bỏ từng nguồn | Tỷ số stereo |
|---|---|---|---|---|
| b100k5 | +0,000124 [−0,002728, +0,000344] | −0,003560 | +0,000054 tới +0,000185 | 0,014600 |
| e100k5 | +0,000231 [−0,002601, +0,000564] | −0,003400 | +0,000154 tới +0,000299 | 0,014605 |

Mỗi ứng viên đạt cả 15 guard đủ mẫu. Không lần bỏ riêng nào làm đảo quyết định tuyệt đối. Khoảng PQ ghép với A0 vẫn kéo xuống dưới −0,05. Cả 10.000 mẫu bootstrap ghép theo bản thu, seed 42, đều có đối chứng trong miền trên tập đủ 167 hệ. Việc bỏ một bản thu không mô phỏng việc đổi đồng thời trọng số của nhiều bản thu hoặc việc ước lượng lại đường biên trong mẫu mới. Dấu dương ở 80 lần bỏ riêng không thắng được bất định này. M1 chỉ có 9.426 và 9.407 lượt có miền giao, đều dưới 9.500. Không dùng độ lợi lớn so với M1 thay kết quả chính.

## Hiện tượng có xác định được nguyên nhân không?

Trên 81 đoạn thuộc 47 nguồn gắn thẻ stereo, ba điều kiện đã đăng ký đều thỏa. Chênh phần năng lượng bị mất ở kênh hiệu so với kênh tổng là +0,554365 [0,460923, 0,634049]. Tỷ số độ rộng thô ở trung bình bốn dự đoán trừ cặp giữ kênh là −0,177909 [−0,215155, −0,142904]. Việc thay riêng đầu vào kênh hiệu ở b100k5 so với g100k5 làm thay đổi sai số độ rộng cuối −0,145716 [−0,177502, −0,115338]. Các dấu giữ nguyên sau từng lần bỏ một bản thu. Phù hợp với triệt tiêu khi lấy trung bình. Khoảng tương tác [−0,000003, +0,000039] còn chứa 0. Không suy ra tầng nào gây hiện tượng, cảm nhận của người nghe hay tính độc lập của hai kênh sau chỉnh phổ.

Phản ví dụ quan trọng nằm ngay trong phép đo đã đăng ký. Khi giữ cố định cách gộp công suất kênh tổng, e100k5 giảm sai số độ rộng so với power17 nhưng **tăng** khoảng cách ma trận phổ +0,031164 [0,018779, 0,047706] trên nhóm stereo. So với teacher17, b100k5 cũng tăng khoảng cách này +0,067721 [0,053639, 0,083810]. Phục hồi một tỷ số RMS chưa chứng minh phục hồi quan hệ giữa hai kênh. Giữ kết quả bất lợi trong bài.

## Vì sao không chọn cách gộp công suất hay teacher17?

Chênh SSIM e100k5 trừ b100k5 là −0,000115 [−0,000247, −0,000077]. Cả điều kiện ưu thế trực tiếp và đề cử đều thiếu. Người phản biện có thể hỏi tại sao hệ rất gần teacher17 lại cần bốn lần suy luận. teacher17 cũng dùng cùng kênh tổng từ bốn dự đoán. Phép so trực tiếp b100k5 với teacher17 cho +0,000046 [−0,000043, +0,000192]. Không có bằng chứng cần thay kênh hiệu của teacher bằng cách này. Cả hai nghiệm so khớp chủ yếu dùng teacher17, ghép thêm g40k5 vốn vi phạm stereo. Đã giữ cả hai mốc theo đúng quy tắc.

Đối chiếu [các khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r17/fad_intervals.csv) trên hiệu ghép từ embedding gộp. Trường ci95 riêng của FAD là jackknife theo nhóm. Báo khoảng phân vị bootstrap ở bảng tổng hợp và giữ cả ba cách trong CSV. Không dùng FAD để đảo kết luận. Chi phí bổ sung là 27.003,5255 giây CPU trong các phiên, không tốn thêm GPU do tái dùng dự đoán của R15. Chưa có bằng chứng về độ trễ triển khai.

## Hệ quả cho bài

Chấp nhận phân tích mô tả trên Val và đóng hai cấu hình ghép đã đăng ký. Không tác động vào đối chứng hoặc ngưỡng. R18 tiếp tục đúng thứ tự với toàn bộ 169 hệ của R17. Chưa có ứng viên để xác nhận. Bản thảo vẫn thiếu bằng chứng tổng quát hóa và phiếu 2027, dự đoán reject nếu dùng kết quả này để tuyên bố một phương pháp mới đã đạt yêu cầu.

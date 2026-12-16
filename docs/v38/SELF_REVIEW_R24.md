# R24 · Phản biện riêng sau khi đo

**Hai sai số đi ngược chiều thường xuyên hơn ở các phiên bản gắn nhãn stereo của cùng bản thu.** Với trọng số bằng nhau cho 47 bản có đối chiếu, tần suất tăng 32,55 điểm phần trăm, khoảng BCa 95% từ 18,25 đến 45,73. Câu hỏi xuất phát từ kết quả trước trên chính tập phát triển. Không thể quy chênh lệch cho tác động nhân quả của riêng thao tác stereo.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r24/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r24/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r24/receipt.json) · [Thiết kế](SELF_REVIEW_R24_DESIGN.md) · [Hàm tính](../../scripts/v38/r24_worker.py) · [Kiểm lại](../../scripts/v38/audit24.py).

## Đúng đại lượng đã đăng ký chưa?

Phép trừ e100k5 trừ power17 giữ cùng cách tạo kênh tổng trước chỉnh phổ. Sự kiện đòi sai số độ rộng gần đích hơn đồng thời sai số ma trận hiệp phương sai xa đích hơn trên cùng một đoạn. Nhãn stereo cho biết phép suy hao được ghi trong metadata. Cả hai nhóm đều là âm thanh hai kênh. Nhóm còn lại vẫn có các suy hao khác.

Hai nhóm chứa 81 và 479 đoạn. Trong 80 bản thu, 47 có cả hai trạng thái, 33 chỉ có phiên bản không gắn nhãn. Không có bản nào mang nhãn ở cả bảy phiên bản. Phép so trong bản dùng 329 đoạn. Phép so gộp giữ đủ 560. Có 398 cặp giữa hai nhóm của cùng bản. Không lấy 398 làm cỡ mẫu độc lập.

| Biên cho mỗi thay đổi | Tần suất có nhãn | Tần suất còn lại | Chênh trong bản [KTC 95%] | Bỏ từng bản | Chênh theo số cặp [KTC 95%] |
|---|---:|---:|---:|---:|---:|
| 0 | 0,6436 | 0,3181 | 0,3255 [0,1825, 0,4573] | 0,3109 tới 0,3471 | 0,3065 [0,1782, 0,4234] |
| 0,00001 | 0,6152 | 0,2702 | 0,3450 [0,2048, 0,4831] | 0,3308 tới 0,3670 | 0,3367 [0,2077, 0,4622] |

Hai cột tần suất là trung bình theo bản có đối chiếu. Phép gộp toàn bộ đoạn có 53/81 và 145/479 sự kiện, chênh 0,3516 [0,2209, 0,4686]. Khi áp dụng biên phụ còn 51/81 và 115/479, chênh 0,3895 [0,2655, 0,5076]. Biên phụ chỉ kiểm độ nhạy số, chưa có căn cứ liên hệ với mức nghe được. Khoảng của tỷ lệ có nhãn theo bản ở biên phụ là [0,4875, 0,7327], vẫn chứa 0,5. Cận dương của **chênh lệch** không đủ để kết luận đa số trong nhóm tại cả hai biên.

## Có thể là lỗi thứ hạng hoặc thay tập mẫu?

Kết quả dùng cùng SHA trọng số toàn bộ 80 bản của [R22](SELF_REVIEW_R22.md), 10.000 lượt ghép với seed 42, giữ bảy phiên bản cùng nhau. Tất cả 80 phép bỏ một bản đều cho chênh trong bản dương. Trong đó 33 lần bỏ bản thiếu trạng thái có nhãn không thay đổi ước lượng chính. Dùng mẫu số nguyên chung rồi mới chia, kiểm từng thứ hạng bằng tích chéo. Có hai lượt hòa ở phép chính và một lượt ở biên phụ. Mức lệch lớn nhất giữa hai cách tính chênh trong bản là 2,22 × 10⁻¹⁶ trên các lượt. Đã kiểm mức biên, dấu và miền ở ca dựng có cả bản chỉ chứa một nhóm.

Đã xác minh phiên v1 riêng tư, không Internet, không gắn kho, không mở quyền. Commit d6ef4b2 lúc 06:39:20 trước LEASE 06:39:44 và xác nhận gửi 06:39:46 ngày 16/12. Một CPU, 0,243 giây trong worker, không gồm khởi động. SHA-256 kết quả `e007e87ebc152bcf5d552ec5c78ca497d2310e7935d49aa91ec98bfc4d1f61ff`. Kiểm riêng thứ tự đăng ký, các SHA R22, số lượt, kích thước miền và cả hai điều kiện diễn giải. Không chạy lại phép đo.

## Giới hạn trước khi viết bài

Độ rộng hoặc hiệp phương sai đều là chỉ số tự động. Ghép theo bản không giữ cố định mọi suy hao, thời điểm, thứ tự hay cường độ tác động. Đã biết các số gộp khi chọn câu hỏi và cặp hệ. Các khoảng chỉ có nghĩa mô tả trên tập phát triển. Không đưa nhãn vào phương pháp, không thay đổi lựa chọn, không đề cử R3. R6 vẫn thiếu kiểm chứng trên bản thu mới.

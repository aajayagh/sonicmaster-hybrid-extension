# R30 · Kiểm lại lợi thế khi mọi ứng viên có cùng tập đối chứng

**Cả hai trường hợp dương ở R27 đều mất lợi thế khi đối chiếu với mọi hệ còn lại.** Vẫn bảo đảm khớp PQ cho cả hai. Kết quả phù hợp với giả thuyết đã đăng ký. R30 dùng lại bảng phát triển, không cấp quyền chọn hay thay đổi kết luận ở các vòng gốc.

[Thiết kế](SELF_REVIEW_R30_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r30/protocol.json) · [Danh sách khóa](../../artifacts/10_extension/v5/post_c3b/r30/bindings.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r30/receipt.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r30/result.json) · [126 dòng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r30/projection.csv).

## Có phải do thay đổi hệ số hiệu chỉnh?

Tách hai thay đổi. Trên cùng 10.000 lượt lấy lại 80 bản thu với seed 42, giữ cả bảy đoạn của từng bản, chương trình tái hiện hệ số 4,157343 của R27 trên 3.694 cặp. Mở rộng lên 8.274 cặp có hướng gồm 16.548 tọa độ PQ và SSIM cho hệ số 4,224399. Cực đại tăng ở 4.224 lượt, 9.501 lượt không vượt ngưỡng mới. Sáu tọa độ dùng sàn sai số chuẩn. Cặp đảo chiều làm lặp trị tuyệt đối, không tạo thêm bản thu.

Giữ hệ số mới cho cả ba hàng đối chứng dưới đây. Khoảng là hình chiếu từ hộp sai khác, không phải khoảng bootstrap của giao thức từng vòng. Điểm là SSIM ứng viên trừ hỗn hợp tốt nhất ở cùng PQ.

| Ứng viên | Đối chứng | Số hệ | Điểm | Cận dưới | Cận trên | Lần bỏ bản còn dương với độ rộng cố định |
|---|---|---:|---:|---:|---:|---:|
| h100k5 | Gốc | 162 | +0,002747 | +0,000041 | +0,029054 | 65/80 |
| h100k5 | Thêm X | 163 | +0,002747 | +0,000041 | +0,029054 | 65/80 |
| h100k5 | Mọi hệ khác | 197 | −0,001233 | −0,004445 | −0,000345 | 0/80 |
| n100k5 | Gốc | 162 | +0,005483 | +0,000798 | +0,013718 | 80/80 |
| n100k5 | Thêm X | 163 | +0,003340 | +0,000798 | +0,006691 | 80/80 |
| n100k5 | Mọi hệ khác | 197 | −0,002426 | −0,006399 | +0,001371 | 0/80 |

Với độ rộng mới, cả hai vẫn có cận dưới dương khi chỉ thêm X. Chỉ khi mở rộng đối chứng thì điểm đổi dấu. Cận trên của h100k5 âm trong hộp này. Khoảng của n100k5 chứa 0. Không có phép so nào ở đây nhận dạng riêng đối chứng nào gây đảo dấu.

## Có đang nhầm cận dưới với khả năng ghép?

Trong 42 trường hợp, lần lượt 17, 21, 30 trường hợp được bảo đảm khớp PQ trên toàn hộp. Cả 42 có nghiệm tại tâm ở từng bảng. Với mọi hệ làm đối chứng, 22 trường hợp có cận trên âm, 12 thiếu bảo đảm nên không có cận trên. Ba điểm dương là g40k5, f100k5 và project29. Chỉ f100k5 được bảo đảm ghép trong ba trường hợp này, cận dưới −0,003969. Không có trường hợp đạt cả hai yêu cầu bảo đảm và cận dương. Cận âm đơn lẻ không chứng minh tương đương hay thua kém.

## Có thể tin dữ liệu và kết luận đến đâu?

Đọc lại độc lập các bảng gốc của 16 vòng theo khóa nguồn hoặc chỉ số tương ứng. Khớp 3.402 giá trị gồm 42 tâm và 80 lần bỏ một bản cho từng ứng viên, sai số trong 10⁻⁹. Đối chiếu đủ các cận và điểm với CSV. Không có điểm bỏ bản bị thiếu. Sai lệch lớn nhất khi kiểm quy hoạch tuyến tính dưới 3,5 × 10⁻¹⁷. Hai trục của 198 hệ có sai lệch điểm ghi nhận bằng 0. Giữ toàn bộ 560 đoạn ở điểm chính.

Một CPU riêng tư v1, không mạng, 34,861 giây trong chương trình. Gói phụ đã khóa trước LEASE. [Đổi nơi chạy](SELF_REVIEW_PRIMARY_REDUCTION.md) giữ nguyên tệp số. Khi đọc mã trước khi xuất bảng, phát hiện điều kiện so toàn bộ biên nhận với kho cũ không còn đúng. [Bộ xuất](../../scripts/v38/report30.py) nay đòi biên nhận của bản sao giống chính xác bản R29 đã khóa, khớp phụ lục và LEASE, đồng thời kiểm SHA bảng kê gốc. [Kiểm thử âm](../../scripts/v38/test_primary_ledger.py) từ chối cả kho cũ có cùng SHA. Không sửa mã đo, thang hiệu chỉnh, dữ liệu hay chạy lại phiên.

Các góc hộp có thể không tương thích do dùng chung tín hiệu. Việc thêm hệ ở vòng sau là kiểm tra hồi cứu có đăng ký, không ước lượng độ phủ sau mọi lựa chọn trên Val. Không coi các lần dịch tâm là hiệu chỉnh lại. Hai ứng viên vẫn trượt ngưỡng tuyệt đối ở [R16](SELF_REVIEW_R16.md). Không mở R3, không đổi thứ tự R31 và R32.

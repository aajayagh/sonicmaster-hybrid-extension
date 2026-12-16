# R31 · Phản biện thiết kế dự đoán mức và sai phân có dấu

**Đủ để thử trên tập phát triển. Chưa có bằng chứng về hiệu quả.** [Giả thuyết](../../learn/v38_42_signed_contrasts.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r31/protocol.json) · [Kiểm hợp đồng](../../scripts/v38/test_r31_contract.py).

## Đây có phải chỉ là làm trơn thêm sau R16?

Khoảng phân vị mức ở từng ô không xác định phân vị của hiệu giữa hai ô. [Mạng](../../scripts/v38/method31.py) dự báo cả mức lẫn hai hiệu có hướng từ cùng đặc trưng của X và teacher. Đề xuất thay đổi đầu ra paired của R13. [Bộ giải](../../scripts/v38/gradient31.py) cân bằng ba yêu cầu bằng bình phương tối thiểu. Trước giới hạn và tổng hợp, nghiệm joint31 bằng tổng hai nghiệm damp31 và edge31. Đây là kiểm đại số, chưa nói gì về chất lượng.

| Phép so | Câu hỏi có thể trả lời |
|---|---|
| joint31 với local31 | Tích hợp thay đổi hành vi ra sao so với chỉ dùng mức từng ô? |
| joint31 với damp31 | Cùng phép làm trơn, thêm hiệu dự báo đóng góp gì? |
| joint31 với edge31 | Thành phần mức còn tác dụng gì khi đã có hiệu? |
| joint31 với 201 đối chứng cùng PQ | Lợi thế còn tồn tại sau khi cho phép các hỗn hợp đối chứng hay không? |

Cả bốn đầu ra dùng chung một mạng. Không tách được tác động của việc huấn luyện nhiều đầu ra hay độ nhạy với khởi tạo. Hệ số một và giới hạn cố định không phải các giá trị tối ưu đã biết. Mức sau chiếu, chặn, làm trơn và xuất PCM24 có thể khác yêu cầu. Không tuyên bố khôi phục pha hoặc ưu thế nghe.

## Có rò rỉ qua đầu vào hay chọn sau khi xem điểm không?

Ý tưởng đã ghi ở 17fe5b1 khi có 40 ứng viên đã xét. Khi soạn giao thức, R23 đã cấp phiên tổng hợp, R29 đã cấp phiên dựng. Chưa thu hoặc xem điểm gộp hai vòng. Chỉ dùng danh sách đã khóa và [sửa tham chiếu X](SELF_REVIEW_R29_REFERENCE.md). Đây vẫn là tìm kiếm trên Val đã dùng nhiều lần. Đăng ký R31 phải có trên origin trước khi cấp quyền. Không suy diễn mốc thiết kế thành bằng chứng xác nhận.

[Huấn luyện](../../scripts/v38/train31.py) chỉ đọc 2.940 đoạn năm giây của 420 bản SonicMaster. Đối chiếu SHA, tách 80 bản Val, bảy phiên bản mỗi nguồn, seed 42 và thứ tự R16. Mô hình 26.457 tham số, 10 epoch, 2.100 bước. Mất mát phân vị, không có PQ hoặc nhãn suy hao. Teacher có prompt. Không gọi toàn chuỗi là không nhãn. Một GPU riêng tư tối đa hai giờ, đóng quyền ngay khi thu và kiểm, kể cả khi lỗi kết thúc.

## Điều gì khiến kết luận không hợp lệ?

- Hai phiên dựng cần tái lập 560 SHA nền mỗi phiên, qua tám kiểm đồng nhất, so nghiệm trực tiếp trên ba lưới nhỏ, kiểm biên tự do và sai số phương trình. Kiểm chu trình quanh từng ô và sai khác giữa hai phiên trước khi diễn giải. Đây là kiểm kỹ thuật. Chưa chạy số học khi viết đánh giá.
- [Phép gộp](../../scripts/v38/summary31.py) phải có liên kết R30 trong Git, đủ 198 hệ lịch sử và ba đối chứng cùng mạng. Kiểm FAD gộp, toàn bộ tỷ số và bỏ lần lượt 80 bản. Giới hạn ba phiên CPU cộng dồn 18 giờ. Không bỏ phiên lỗi để rút ngắn danh sách.
- Chỉ joint31 được xét. Đủ PQ, SSIM, KL, mọi thuộc tính và điểm cùng PQ trên toàn tập, ít nhất 9.500 trong 10.000 lượt hỗ trợ, cận bảo thủ dương. Một đối chứng thắng không mở quyền chọn lại. Không đổi trọng số sau khi xem Val. Ưu tiên xác nhận ứng viên đủ điều kiện đến trước. Phải có phản biện riêng trước mọi kết luận và nguồn mới đủ quyền trước R3.

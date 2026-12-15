# R23 · Có nên ràng buộc cả hai trung bình của công suất?

**Đăng ký dự phòng.** Chỉ chạy nếu các kết quả gộp đã kiểm của T và P đều không có đề cử. Trước khi đóng băng đã biết H và chẩn đoán của C. Chưa có kết quả gộp T hoặc P. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r23/protocol.json) · [Lập luận](../../learn/v38_29_flatness.md) · [Phép kiểm số học](SELF_REVIEW_SCREEN12.md) · [Mã chỉnh hệ số](../../scripts/v38/method23.py).

## Mục tiêu và khác biệt

Ở R16, h100k5 chỉnh mức khi phổ nằm ngoài khoảng dự đoán. Hệ này vượt biên ở cùng PQ nhưng trượt clip. Hiện tượng tập trung mẫu số ở một bản thu đã biết từ R19. Do vậy không lấy một đầu ra tốt trên thuộc tính đó để suy ra khái quát. R18 còn cho thấy rủi ro thay cả dạng sóng khi muốn tăng SSIM. Phương án dự phòng chỉ thay công suất của tín hiệu nền R13 qua hệ số dương chung cho hai kênh.

R21 dùng đích trung vị và giữ tổng theo cả hàng và cột của ma trận công suất. R23 lấy đích khoảng dự đoán, giữ tổng và trung bình log trong từng khung, cho phép thay tổng theo tần số trên toàn bài. Không dùng tham chiếu, PQ, nhãn suy hao, tên nghệ sĩ, quyết định từng bài ở Val hoặc mã nguồn bản thu khi tạo hệ số. Teacher có prompt mô tả suy hao. Hai mô hình đã học giữ nguyên SHA.

## Câu hỏi có thể bác bỏ

| Vai trò | Phép so trực tiếp với shape23 | Giới hạn |
|---|---|---|
| sum23 | Chỉ giữ trung bình cộng | Có thể đổi độ phẳng |
| log23 | Chỉ giữ trung bình log | Có thể đổi năng lượng khung |
| h100k5 | Không ràng buộc thêm | Cùng đích phân vị, đã thấy kết quả trước khi thiết kế |
| median23 | Chuyển sang trung vị | Đồng thời đổi số khung chạm giới hạn |
| plain23 | Dùng trung bình của hai quan sát theo dB | Không có mạng dự đoán mức nhưng vẫn dùng tín hiệu R13 |

Báo hiệu của hai hiệu (shape23 trừ sum23) trừ (log23 trừ h100k5). Tương tác còn bao gồm thay đổi số khung giữ nguyên và sai số tổng hợp. Kiểm riêng chiều trên SSIM, không dùng để xếp hạng. Báo số khung suy biến, giữ nguyên do vượt giới hạn, số khung có nghiệm và sai số trước khi tổng hợp. Một khung có nghiệm vẫn có thể nhận hệ số đơn vị.

## Vì sao không diễn giải đây là sửa trực tiếp lỗi clip?

Bộ chấm dùng trung bình kênh với lũy thừa bốn của biên độ và sàn cố định. Phép chỉnh dùng công suất stereo trên các ô dương với cửa sổ của hệ tổng hợp. Giữa hai phép đo còn có chồng khung, chuẩn hóa, cắt đỉnh và ghi PCM24. Không có bảo đảm thuộc tính. Nếu cải thiện chỉ do một trường hợp, giữ tất cả nguồn và báo độ nhạy. Rà 15 tiêu chí theo đúng miền đủ mẫu.

## Điều kiện ra quyết định

- Chỉ shape23 đủ tư cách xét. Toàn bộ 184 hệ trước và bốn cánh mới lập 188 đối chứng, có A0 và M0-PCM24. Đủ cổng tuyệt đối, có miền quan sát, ít nhất 9.500/10.000 lượt ghép và cận dưới hiệu chỉnh dương. Không dùng kết quả riêng hoặc khoảng thành phần để thay thế. Trượt thì đóng hướng này.
- Bootstrap ghép theo bản thu, seed 42. Hiệu FAD được tính từ hình nhúng gộp. Kiểm từng nguồn bỏ riêng nhưng không thay mẫu đầy đủ. Mọi hệ lịch sử và mọi quyết định nguồn phải khớp. Lượt R6 mới bắt buộc trước khi nêu kết luận. Chỉ một lần xác nhận mới nếu đã đạt.
- Ngân sách tối đa 40 giờ CPU cộng dồn, 0 giờ GPU mới. Năm kết xuất, tám phần FAD, một lượt tổng hợp. Ước lượng ban đầu 8–18 giờ CPU cộng dồn dựa trên thời gian H và chi phí giải lặp chưa đo trên âm nhạc. Kiểm toàn bộ kết quả T, P trước lệnh gửi đầu. Quyền tạm chỉ cho kho embedding sau khi đóng toàn bộ quyền của P. Mỗi cặp thu và kiểm xong phải đóng và thử từ tài khoản nhận.
- Nếu không chạy, vẫn ghi nhận năm phương án đã đăng ký, không cộng vào số đã đo.

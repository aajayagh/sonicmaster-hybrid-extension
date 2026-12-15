# R22 · Hai sai số có thay đổi ngược chiều trên cùng một đoạn?

**Chẩn đoán hậu kiểm trên Val.** Đã biết hai trung bình từ [R17](SELF_REVIEW_R17.md). Chưa tính tần suất đồng thời khi viết [giao thức](../../artifacts/10_extension/v5/post_c3b/r22/protocol.json). Chỉ xem đây là phép giải thích. Không dùng làm phép xác nhận hay sửa quy tắc lựa chọn.

## Câu hỏi phản biện

**Có thể hai trung bình do hai nhóm hoàn toàn khác nhau gây ra không?** Có. Ở cặp e100k5 trừ power17 giữ cùng cách gộp kênh tổng, đếm từng đoạn có đồng thời sai số tuyệt đối tỷ số RMS nhỏ hơn và sai số ma trận hiệp phương sai phổ lớn hơn. Không tính hai tần suất biên rồi nhân. Lập bảng chín ô, giữ cả ô bằng nhau. Phân tích chính gồm 81 đoạn mang nhãn stereo thuộc 47 bản thu. Hiệu được xác định sau toàn bộ các bước sửa. Không quy kết cho một tầng mạng.

**Ảnh hưởng của một bản có nhiều đoạn ra sao?** Lấy mẫu lại nguyên bản thu 10.000 lượt, seed 42. Tính tỷ lệ theo đoạn và trung bình tỷ lệ trong từng bản thu. Giữ cùng trọng số bootstrap giữa các cánh và giữa các đại lượng. Chỉ mô tả đa số có hỗ trợ khi cả hai khoảng BCa 95% không suy biến có cận dưới lớn hơn một nửa. Biên này chỉ diễn giải từ “đa số”. Không thay bất cứ ngưỡng nào của nhóm. Giữ cả kết quả bất định và báo khoảng khi bỏ từng nguồn.

**Một thay đổi rất nhỏ có thể tạo dấu không?** Báo thêm trường hợp cả hai độ lớn phải vượt 0,00001 theo đơn vị gốc. So dấu một lần nữa với trường lỗi stereo của bộ chấm đã lưu. Sai số từng đoạn không thay tỷ số tổng của một guard. Cả hai chỉ mô tả. Hai cặp còn lại và toàn bộ 560 đoạn là các đối chiếu phụ đã được ấn định, không được thay cặp chính.

## Nguồn và giới hạn

- [Đầu vào](../../scripts/v38/r22_inputs.py) xác thực giao thức, kết quả và biên nhận tại 64d6299, mã băm từng tệp lỗi, trường ghép theo đoạn, nguồn và tập con. Không đưa mã định danh, âm thanh, tên, hình nhúng hay trọng số mô hình vào gói tính toán. Mã nhóm theo thứ tự chỉ dùng để lấy mẫu ghép, không phải bảo đảm ẩn danh tuyệt đối.
- [Phiên Kaggle](../../scripts/v38/r22_worker.py) phải khớp 13 hiệu đã báo, mỗi hiệu có ước lượng đầy đủ và hai cực trị khi bỏ nguồn. [Bộ kiểm](../../scripts/v38/audit22.py) kiểm đúng chiều, miền, số đoạn, số bản, số lần lấy mẫu và kết luận. Mọi sai lệch vượt 10⁻¹⁰ ở các mốc đối chiếu làm giữ kết quả kỹ thuật.
- A0, M0-PCM24, hai ứng viên, đủ 167 đối chứng cùng PQ, các guard và FAD từ hình nhúng gộp giữ đúng kết quả R17. Không chạy lại bộ chấm, thêm biến thể, đổi cổng hoặc kiểm trên dữ liệu mới. Ngân sách một phiên CPU riêng tối đa một giờ, không mở quyền đọc. Các khoảng chỉ mô tả dữ liệu phát triển do đã quan sát các trung bình trước khi lập câu hỏi.

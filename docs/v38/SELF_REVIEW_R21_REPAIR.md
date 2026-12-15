# R21 · Kiểm lần khắc phục đầu tiên cho đối chứng mean21

**Chưa có điểm mean21.** [Biên nhận lỗi](../../artifacts/10_extension/v5/post_c3b/r21/failure_mean21.json) và [đăng ký khắc phục](../../artifacts/10_extension/v5/post_c3b/r21/repair_mean21.json) được giữ riêng với [giao thức ban đầu](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json).

## Lỗi ở đâu?

[Trình kết xuất](../../scripts/v38/render21.py) tạo tệp FLAC tạm từ đầu ra paired của R13 và kiểm SHA trước khi gọi phép biến đổi của P. Phiên v1 dừng ở vị trí 0, trước xử lý mean21. Mã băm thực tế bắt đầu bằng 273650ee, mã đã khóa bằng 71f79c63. Dữ liệu lỗi chỉ cho biết khác byte. Chưa phân biệt được ảnh hưởng của máy, phép tính hay bộ mã hóa. Không thể coi đây là sai số nhỏ hơn biên khoa học. API xác nhận ERROR, kernel v1 riêng tư khớp SHA, không có tệp đầu ra, không có đoạn nào được chấm.

Một yêu cầu HTTP 429 trước đó không tạo phiên. Đã đối chiếu cả hai dòng trong [sổ gửi](LEASE.md) với yêu cầu có xác nhận. Không tính yêu cầu bị từ chối là thời gian worker hoặc một phương án. Giữ log trong kho riêng, chỉ đưa mã băm vào Git. Phiên lỗi thiếu đồng hồ của worker. Dự phòng một giờ trong trần 40 giờ CPU, không gán đây là số đo.

## Vì sao được cấp phiên mới?

[R16](SELF_REVIEW_R16.md) từng gặp lỗi tại cùng phép kiểm và có thể tái tạo đủ 560 kết xuất trong tiến trình mới. Điều này chưa giải thích nguyên nhân. Lần khắc phục đầu tiên chỉ thay môi trường cấp phát và [bổ sung chẩn đoán khi lỗi](../../scripts/v38/diagnostic21.py). So byte cả 47 tệp, khóa dựng, toàn bộ nội dung hàm gọi qua cây cú pháp và SHA kernel. Nếu lặp lại cùng lỗi, log riêng có thêm khả năng CPU, số luồng, phiên bản libsndfile và mã băm mảng tại ba bước. Không truyền âm thanh hoặc điểm qua log.

[Điều phối](../../scripts/v38/round21.py) chỉ được gửi sau khi đăng ký đã có trên origin, kiểm lại phiên cũ không có đầu ra, kiểm quota và còn chỗ ngoài phần gộp T. Cấm ghi đè hoặc hạ yêu cầu kiểm. Chỉ balance21 có thể được xét sau khi gộp đủ. mean21 vẫn là đối chứng bắt buộc. Không sử dụng kết quả dở dang để đổi công thức.

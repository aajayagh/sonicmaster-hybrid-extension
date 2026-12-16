# R23 · Khôi phục đối chứng giữ tổng khung

**Chưa có quyết định khoa học.** [Lỗi sum23](../../artifacts/10_extension/v5/post_c3b/r23/failure_sum23.json) · [Hai lần từ chối log23](../../artifacts/10_extension/v5/post_c3b/r23/dispatch_hold.json) · [Phạm vi khắc phục](../../artifacts/10_extension/v5/post_c3b/r23/repair_sum23.json) · [Kiểm điều kiện](../../scripts/v38/recovery23.py).

## Có phải đang thử lại vì kết quả kém?

Đã xác minh phiên sum23 đầu là ERROR v1, CPU riêng tư, đúng gói, không Internet, không tệp đầu ra. Mã băm FLAC nền R13 sai ở chỉ số 0. [Chương trình](../../scripts/v38/render23.py) kiểm ngay sau khi ghi FLAC, trước khi gọi bộ hiệu chỉnh R23, trước mọi phép đo. Không có điểm sum23 để chọn. Chỉ giữ SHA biên bản, tệp ghi chi tiết ở bộ đệm riêng.

Hai mã băm thực nhận và mong đợi khớp đúng cặp của [lần gián đoạn mean21](SELF_REVIEW_R21_REPAIR.md). Khi đó một lượt cấp mới đã tái lập đủ 560 đầu ra nền. Chưa phân biệt khác biệt mã hóa với sai số số học. Chưa đo được độ lớn, không dùng ngoại lệ dung sai dựa trên giá trị SHA.

## Khắc phục nào không đổi phương pháp?

Đúng một gói sum23 r2 ở cùng chủ, điều chỉnh duy nhất bên ngoài lời gọi trong [bộ chẩn đoán lỗi](../../scripts/v38/diagnostic23.py). Kiểm cây cú pháp trước nhánh bắt lỗi và đối chiếu toàn bộ phần đóng gói, mã băm đầu vào, mạng và tệp khóa. Vẫn yêu cầu đúng 560 SHA trước khi chấm. Nếu gặp lại lỗi, ghi thông tin CPU, luồng, phiên bản mã hóa và mã băm mảng trung gian. Không đưa tên bản hoặc âm thanh vào biên nhận công khai. Giữ riêng 3.600 giây dự phòng của phiên lỗi trong giới hạn 40 giờ CPU.

## Phân biệt từ chối cấp phiên

log23 có hai phản hồi HTTP 429, không kèm thời gian thử lại. Cả hai lần chưa có phiên theo danh mục, truy vấn trạng thái và truy vấn metadata. Lần thứ hai diễn ra sau khi xác nhận sum23 đã dừng và có ít hơn một phiên hoạt động. Chỉ dùng lại chính tên và gói gốc khi có thêm bằng chứng mới về khả năng cấp phiên. Đòi hỏi ít CPU đang sử dụng hơn cả hai lần từ chối, hoặc một phiên cùng chủ và cùng tập đầu vào được chấp nhận sau đó cùng một chỗ trống. Nếu vẫn bị từ chối thì giữ biên nhận và không gửi tiếp tự động. Không luân chuyển tài khoản. Không bỏ đối chứng. Không cấp quyền đọc trước khi đủ năm đầu ra.

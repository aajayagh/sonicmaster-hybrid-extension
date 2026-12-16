# R33 · Phản biện một sửa lỗi kiểm PQ

**Có thể chạy đúng một lần sửa trên cùng chủ sau khi đẩy và kiểm đăng ký.** [Sự cố](../../artifacts/10_extension/v5/post_c3b/r33/failure.json) · [Bản gốc](../../artifacts/10_extension/v5/post_c3b/r33/protocol.json) · [Bản sửa](../../artifacts/10_extension/v5/post_c3b/r33/repair.json) · [Mã khôi phục](../../scripts/v38/repair33.py).

## Có số đo bị bỏ hoặc cơ hội chọn lại không?

Phiên đầu có ACK lúc 04:00:01 ngày 17/12 VN. Truy vấn trạng thái bắt đầu lúc 04:01:20 cho ERROR. Khi xác minh API một lần nữa, phiên v1 riêng tư, CPU không mạng, đúng SHA, không có tệp đầu ra. Giữ nguyên gói và log trong thư mục riêng. Không công bố nội dung log. Luồng chạy đã tính các bảng trong bộ nhớ và tới bước kiểm sau ước lượng. Chưa có kết quả ghi ra, chưa tới bước phân nhóm đảo dấu, không có căn cứ công bố tỷ lệ hay cận. Không mô tả sự cố này là xảy ra trước tính toán.

## Vì sao cần sửa đúng một chỉ số?

Tại dòng 181–182, phép lấy giá trị lớn nhất nhận bốn đại lượng vô hướng và một vectơ. Trong bảng hỗn hợp, hàng đầu tiên chứa PQ và SSIM. Cần đối chiếu PQ đích với ô đầu tiên của hàng này. Thay `anchor[0]` ở phép kiểm cuối bằng `anchor[0, 0]`. Hai kiểm SSIM, bốn phương án so sánh, quy tắc phân loại và toàn bộ phép lấy mẫu giữ nguyên. Mã điều phối đối chiếu lại đúng một thay đổi khi nạp mã gốc từ Git, không ghi đè worker.

[Kiểm hồi quy](../../scripts/v38/test_r33_recovery.py) đọc cú pháp hai chỉ số vô hướng, buộc hoàn nguyên từng byte và so hai gói. Chỉ worker, mô tả đăng ký và dấu băm đóng gói thay đổi. Bảng đính kèm, dữ liệu nguồn và các mô đun khác giữ nguyên. Dùng bản ghi giả để kiểm dấu, các nhóm không giao nhau, biên đúng một nửa, ô trống khi mất miền ghép và các tệp xuất. Chưa chứng minh lượt sửa sẽ chạy thành công.

## Thời gian và điều kiện dừng

Không có số giây worker thực của r1. Từ lúc giữ chỗ 03:59:51 đến lần xác minh lỗi 04:02:27 là 156 giây, tính cả thời gian trước ACK. Dành 180 giây cho r1 và giới hạn r2 ở 3.420 giây, tổng tối đa 3.600 giây. Chỉ cấp r2 khi đã kiểm r1 kết thúc, tên mới còn trống, đúng kho, hạn mức, sổ và quyền. Giữ ưu tiên tổng hợp R29. Nếu r2 không qua thì ghi giữ kỹ thuật, không tự động cấp lần thứ ba. Không đổi kết luận R23.

# Phản biện thiết kế kiểm hai đầu ra không phải teacher

**Chỉ kiểm dữ liệu dựng, chưa có kết quả.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen14/protocol.json) · [Mã ghép](../../scripts/v38/switch_panel.py) · [Ca dựng](../../scripts/v38/screen14_worker.py) · [Đối chiếu](../../scripts/v38/screen14_audit.py).

## Vì sao screen13 chưa đủ?

[Mã cũ](../../scripts/v38/panel_join.py) kiểm ứng viên là đầu ra trực tiếp và giữ 139 chính sách nhận A0 ở nhánh còn lại. Đây là điều kiện đúng của các bảng trước. [R28](SELF_REVIEW_R28_DESIGN.md) có ứng viên là một quyết định giữa hai đầu ra khác. Nếu áp dụng cách ghép cũ, bộ kiểm phải từ chối. Không nới các kiểm tra trước. Giữ riêng mã cho hai lựa chọn mới và dùng lại bước kiểm ma trận theo mã đoạn.

## Điều gì sẽ được kiểm?

Một CPU riêng, không kho dữ liệu, không mạng và không GPU. Dựng 12, 40 và 80 nhóm với bảy phiên bản mỗi nhóm. Thứ tự hàng khác nhau giữa các hệ. Giữ đủ các trường hợp tăng, giảm và bằng 0. Kiểm 182 cách lấy hàng từ 41 ma trận, trong đó 141 hệ dùng quyết định. Đối chiếu độc lập từng dòng với quy tắc rẽ nhánh trực tiếp. Kiểm 15 trường lỗi thưa, bao gồm nhóm không có giá trị và biên 9 hoặc 10 đoạn. Tính lại các tỷ số của hai chính sách mới theo tổng từng nguồn. Dùng 10.000 lượt ghép, seed 42, kiểm số lượt không xác định, ước lượng bỏ nguồn và cận nếu có.

Buộc 14 lỗi dựng bị từ chối. Trong đó có trả A0 ở đầu còn lại, đảo tên hai đầu, gắn mặt nạ từ ngoài, dùng dữ liệu của bảng khác, đổi dấu quan sát, thiếu thuộc tính, sửa hàng sau khi băm và mở lại quyền ghi mặt nạ. Bất kỳ lỗi nào lọt đều giữ trạng thái chưa sẵn sàng. Dùng ngưỡng sai lệch 10⁻¹⁰ cho tính nhất quán số học.

## Giới hạn

Phép so hai cách cộng dùng chung hàm tạo trọng số và khoảng. Không đo chất lượng phục hồi, không làm thay đổi đăng ký R28. Việc dùng khung này trong một xác nhận tương lai còn cần kiểm tín hiệu thật, ghim đầu vào, quyền, phân tách, mã trích đặc trưng, thứ tự mẫu và quy tắc xác nhận trước khi sinh bất cứ bản mới nào.

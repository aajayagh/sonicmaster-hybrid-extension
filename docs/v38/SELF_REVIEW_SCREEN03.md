# Phản biện sau phép kiểm chuyển cỡ lô

**Không phát hiện lệch quyết định trong các ca đã đăng ký.** Kết luận chỉ áp dụng cho mã ghép quyết định từ đặc trưng. [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen03/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen03/receipt.json) · [Thiết kế](SELF_REVIEW_SCREEN03_DESIGN.md).

## Có đo lại hoặc đổi tiêu chí không?

Đã kiểm [gói ban đầu](../../artifacts/10_extension/v5/post_c3b/screen03/protocol.json), [lỗi](../../artifacts/10_extension/v5/post_c3b/screen03/failure.json) và [đăng ký sửa](../../artifacts/10_extension/v5/post_c3b/screen03/repair.json). Phiên r1 v1 dừng do tra tên trường sai trước khi đọc vector đặc trưng. API trả 0 tệp đầu ra. Phiên r2 v1 chỉ khác tệp giao thức đóng trong gói và khóa mô tả gói. Đã tách hai gói và so đủ 11 tệp còn lại, bao gồm nguyên mã tính và đầu vào, khớp từng byte. Hai lần gửi có tên khác nhau. Không có lần đo thành công nào bị chạy lại. Không có ước lượng chất lượng mới.

## Kết quả nào độc lập với triển khai?

- Với 560 đoạn phát triển, không lệch ở 133 luật xử lý từng đoạn trên các đặc trưng đã lưu. Có 20 mặt nạ Q để so với quyết định thực đã lưu. Các luật còn lại dùng công thức đã khóa, trong đó có hàm dùng chung với mã cũ. Phép thử này kiểm ánh xạ, ghép và kích thước, không đủ để phát hiện một lỗi công thức chung.
- Với ma trận kích hoạt kiểm thử, toàn bộ 139 luật khớp. Ở chín cỡ lô 1, 7, 21, 77, 133, 231, 413, 559 và 560, 137 luật cục bộ giữ nguyên khi hoán vị và chọn tập con. Hai luật theo lô khớp cách xếp hạng đối chiếu bằng danh sách sắp theo rủi ro và khóa chuẩn. Không dùng tiêu chí bất biến theo tập con cho hai luật này.
- Ca phá hòa khi mọi điểm bằng nhau và bảy loại dữ liệu không hợp lệ đều cho hành vi mong đợi. Mỗi cỡ chỉ có một hoán vị theo seed 42. Không coi các ca này là mẫu thống kê độc lập, không báo KTC hoặc tỷ lệ lỗi ngoài mẫu.

## Rủi ro còn lại

Không có ma trận kích hoạt thô của M3 trên Val trong biên nhận ban đầu. Không xác nhận được toàn tuyến từ tín hiệu thật bằng bước này. Còn phải kiểm mô hình, căn chỉnh, trích đặc trưng, khóa thứ tự độc lập với nhãn và ghép đúng từng đầu ra khi có ứng viên hợp lệ. Không sử dụng các đặc trưng hoặc mặt nạ lịch sử làm quyết định cho R3. Giữ R2, R3, kiểm số liệu và điều kiện nộp riêng. Không thêm lượt sửa.

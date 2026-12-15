# Kiểm kỹ thuật ghép quyết định trước khi đổi số đoạn

**Không có phép so chất lượng trong bước này.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen03/protocol.json) · [Kiểm các đầu ra cần thiết](R3_CONTROL_DEPENDENCIES.md) · [Mã quyết định](../../scripts/v38/frozen_routes.py) · [Bài kiểm](../../scripts/v38/screen03_worker.py).

## Lỗi cần phòng

Mã cũ của M3 tạo dãy 560 chỉ số rồi chọn nhóm có thứ hạng đầu. Hai luật R1_matched cần số chỗ bằng số lần utility dưới 0,5 trong đúng lô. Một khâu có thể ghép nhầm mặt nạ Val vào nguồn mới, hoặc dùng thứ tự nạp làm khóa phá hòa. Mã điều biến R08 cũng khóa chiều dài tại 560. Đổi kích thước lô có thể làm sai quy tắc dùng cả lô nếu chỉ tính một lần ở đầu rồi cắt. Mặt nạ còn phải trỏ đúng dạng sóng giữ lại.

## Phép kiểm có phân định được không?

- Dùng lại đặc trưng sẵn có của 560 đoạn phát triển. Không đọc bản nhạc, tham chiếu sạch, PQ, embedding hoặc nhãn. Đối chiếu 133 luật cục bộ trước khi mở mặt nạ đối chiếu. Trong đó 20 luật Q có câu trả lời lưu từ lần đo trước. Các luật khác so với công thức đã khóa. Nhánh D dùng lại phép biến đổi gốc nên đây chỉ là kiểm ghép nối và định tuyến. Không coi là kiểm độc lập tính đúng của chỉ số Mel.
- Hồ sơ M3 trước chỉ giữ xác suất và quyết định. Không có toàn bộ ma trận kích hoạt 560 × 30 để kiểm theo tín hiệu thật. Đưa ma trận kiểm thử xác định vào cả hàm cũ và mới. Không gán cho nó chất lượng âm thanh. Chỉ ra chênh lệch nếu có trong 139 luật và ở từng cỡ lô. Sắp lại theo khóa chuẩn ngay cả khi vị trí trước sắp khác nhau. Tách hai luật xếp hạng dùng số chỗ thực tế trong từng lô khỏi 137 luật cục bộ.
- Kiểm riêng hòa tuyệt đối, giá trị đúng biên 0,5, mã lặp, dữ liệu thiếu, không hữu hạn hoặc ngoài miền. Không áp dụng dung sai trên quyết định Boolean. Nếu thất bại, giữ biên nhận và sửa theo quy trình kỹ thuật. Không thay luật sau khi quan sát kết quả.
- Kể cả đạt toàn bộ cũng chỉ chứng minh tương thích ở đầu vào đã mô tả. Trước khi triển khai thực tế, còn phải kiểm khâu trích tín hiệu, thứ tự nguồn, các SHA, mô hình, phép đo và cổng thống kê. Không suy ra đã có ứng viên, khái quát hóa hay đủ giấy phép.

## Tách phạm vi

Dùng đúng một CPU riêng của tài khoản thuộc pool đã duyệt, không quyền dữ liệu bổ sung, không gắn dataset hoặc kernel, không mạng. Bộ đóng gói kiểm hàm từ V37, tham số tuyến tính và mô hình Q đã có. Chỉ xuất số trường hợp lệch, thông tin môi trường và mã băm. Không công khai ma trận, trọng số hoặc khóa. Không chọn hệ mới, không tính một vòng R2, không thay đổi giao thức R15 hoặc R16. Chưa có kết quả ở thời điểm rà soát.

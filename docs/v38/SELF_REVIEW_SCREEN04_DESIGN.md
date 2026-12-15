# Kiểm trích xuất M3 trên tín hiệu đã dùng

**Mục tiêu là kiểm đường xử lý cho dữ liệu khác cỡ.** [screen03](SELF_REVIEW_SCREEN03.md) kiểm các quyết định bằng đặc trưng có sẵn và ma trận kiểm thử. [screen04](../../artifacts/10_extension/v5/post_c3b/screen04/protocol.json) đi từ cặp âm thanh thật trên Val đến các đặc trưng M3. Không có thí nghiệm chất lượng mới hoặc quyết định chọn hệ.

## Đối chiếu độc lập

- [Mã V37](../../scripts/v37/m3route.py) lấy trung bình hai đầu ra utility và 28 kích hoạt chuẩn hóa. [Cách trích mới](../../scripts/v38/activations04.py) chỉ chạy phần trích đặc trưng và mạng utility đóng băng. Giữ đúng chuẩn hóa cả đoạn, phần đệm phản chiếu, cửa sổ cuối, nội suy theo dải và trung bình mỗi cửa sổ. Dùng lô chín cửa sổ thay cho chín lần gọi. Kiểm thêm lần lượt từng cửa sổ trên tám mẫu đã khóa.
- [Bộ kiểm](../../scripts/v38/screen04_worker.py) tạo 139 quyết định trước khi so với các giá trị và mặt nạ cũ. Cần đủ 560 đoạn, cả hai rủi ro và utility trong sai số tuyệt đối cho phép, tám ca so theo cửa sổ đạt và không lệch bất kỳ quyết định nào. Bất đồng gần biên sẽ được báo ngay cả khi giá trị số chỉ thay đổi nhỏ.
- Biên nhận ban đầu không lưu ma trận 30 chiều đầy đủ. Hai phép chiếu tuyến tính, quyết định xếp hạng và các mặt nạ không xác định duy nhất toàn bộ ma trận đó. So song song với tuần tự có thể cùng mắc một lỗi chung. Độ tương đồng đầu vào và chỉ báo điều biến vẫn dùng số cũ. Kiểm này không xác nhận trích xuất lại hai đặc trưng đó trên nhạc mới.
- [Danh mục tệp](../../scripts/v38/screen04_inputs.py) chỉ chuyển đường dẫn đầu vào suy hao và A0 cùng mã băm, bỏ thông tin nhãn và tên bản sạch. Tín hiệu chỉ được đọc trong phiên riêng trên tài khoản gốc. Không xuất tín hiệu, trọng số, quyết định từng đoạn hay bảng đặc trưng. Một SHA cho toàn ma trận phục vụ kiểm toán.

## Chi phí và giới hạn

Một phiên GPU với mức tối thiểu còn 0,34 giờ qua API, không dùng nếu chủ đang có phiên GPU khác. Sau 900 giây không lấy thêm đoạn, ngân sách worker 1.080 giây. Nếu chạm giới hạn sớm thì chỉ lưu số lượng đã xử lý, không ra kết luận trên phần thiếu. Không thay bằng chia nhóm thuận tiện, không dùng dữ liệu R3.

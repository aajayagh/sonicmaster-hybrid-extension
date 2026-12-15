# Kiểm thiết kế screen06 trước khi chạy

**Chỉ kiểm khôi phục quyết định.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen06/protocol.json) · [đầu vào](../../scripts/v38/screen06_inputs.py) · [phép trích](../../scripts/v38/observed06.py) · [worker](../../scripts/v38/screen06_worker.py) · [kiểm kết quả](../../scripts/v38/screen06_audit.py).

[screen04](SELF_REVIEW_SCREEN04.md) khôi phục utility và đặc trưng M3 từ tín hiệu, giữ cố định hai đầu vào về tương đồng và điều biến. Lần này giữ nguyên utility và hai đầu vào rủi ro, tái tạo phần còn lại. Động cơ là loại phụ thuộc vào bảng riêng 560 đoạn trong bước xử lý về sau. Không học hay bổ sung điểm chất lượng.

## Các cách sai khó thấy

1. **Nhầm mốc thời gian.** Nhánh utility căn teacher với X. Ở đây phải dùng S gốc để khớp phép tính của [R07](../../scripts/v38/capture07.py) và [R08](../../scripts/v38/capture08.py). Cùng một bài phải đi qua đúng nhánh. Không sử dụng bản sạch.
2. **Nhầm M0.** Lấy M0 float đúng SHA của từng đoạn, thực hiện chuyển sang FLAC PCM24 và đọc lại như R07. Không dùng trường tên tương tự từ c3b. Tệp thực thi riêng chỉ đọc thành viên ứng với M0 trong kho.
3. **Điểm cục bộ gần ngưỡng.** So cả sáu giá trị trước khi kết luận, đối chiếu từng mặt nạ và hệ được chọn. Nếu thay đổi bất kỳ quyết định nào thì giữ kỹ thuật. Không điều chỉnh ngưỡng. Đóng băng trước danh sách 133 luật cục bộ, tách sáu luật M3 không phụ thuộc các đặc trưng này.
4. **Nguy cơ đọc nhầm nhãn.** Các đường dẫn chỉ dùng kiểm định danh, đọc và đối chiếu tệp. Mô đun quan sát chỉ nhận ba ma trận âm thanh. Kho có thể chứa dữ liệu khác. Chỉ cho phép đọc đầu vào suy hao, S, M0 và các siêu dữ liệu đã ghim. Không đọc điểm cũ trong khi sinh đặc trưng. Chỉ đối chiếu bảng đặc trưng cũ sau khi có quyết định đầy đủ.
5. **Giới hạn.** Kể cả đạt, hai lần kiểm riêng không chứng minh toàn tuyến khi mọi đầu vào thay đổi cùng lúc. Chưa kiểm dữ liệu ngoài miền, thời lượng mới hoặc một biến thể mới. Cần đánh giá toàn tuyến trước xác nhận thật. Đây là kiểm công cụ, không có ứng viên.

Chi phí một phiên CPU riêng tư trên chủ gốc, tối đa một giờ, không mở thêm quyền. Gửi đúng một lần sau khi xác minh Git và sức chứa. Ưu tiên thời gian cho gộp R17, R18.

# R31 · Ghép đúng khóa chưa bảo đảm ghép đúng dữ liệu

**Cho phép kiểm kỹ thuật trên bảng dựng sau khi đẩy đăng ký.** [Thiết kế](../../artifacts/10_extension/v5/post_c3b/screen19/protocol.json) · [Mã đối chiếu](../../scripts/v38/sealed_outputs.py) · [Bộ kiểm trên Kaggle](../../scripts/v38/screen19_worker.py) · [Kiểm biên nhận](../../scripts/v38/screen19_audit.py).

## Khoảng trống nào còn sau screen17?

[Kiểm trước](SELF_REVIEW_SCREEN17.md) thử hai danh sách R23 và R29 với mã đoạn. [Danh sách cho R31](R3_CONTROL_DEPENDENCIES.md) có thêm chín cột trực tiếp so với R29. Kiểm đúng tập tên và mã đoạn chưa phát hiện được khi hai ma trận cùng cỡ bị gán sai hệ. Phần mới ràng buộc chính sách, thứ tự trường, độ chính xác số, danh sách khóa, thứ tự hàng, tên hệ và nội dung bằng SHA-256. Xác minh **mọi** đầu ra trực tiếp trước khi cho phép truy vấn. Cột thiếu vẫn phải bị phát hiện dù chưa được chọn trong câu lệnh truy vấn đầu.

Mã băm kỳ vọng phải đến từ biên nhận đã lưu riêng khi xuất. Đổi dữ liệu rồi băm lại tại nơi nhận sẽ không phát hiện lỗi nếu thay luôn biên nhận tin cậy. Trong kiểm dựng, sửa cả cột lẫn mã của cột nhưng giữ mã danh mục ban đầu phải bị từ chối. Đây là kiểm sai sót khi vận chuyển, chưa bảo đảm đúng nội dung khi nguồn xuất cũng gán nhầm.

## Các trường hợp có thể phân biệt

Ba cỡ 11, 81 và 19 nguồn, bảy mã mỗi nguồn, số trường lần lượt 2, 18 và 512. Giá trị là mã nguyên riêng theo hệ, hàng chuẩn và trường. Mọi mã dưới giới hạn biểu diễn số nguyên chính xác của float32. Hoán vị danh sách đầu vào và từng ma trận riêng. So với thứ tự chuẩn ở cả 202 hệ. Khi có điểm xếp hạng dựng bằng nhau, số ô có utility thấp bằng tổng trừ phần nguyên một phần ba tổng. Thử cả hai hướng chuyển giữa hai đầu ra và giá trị bằng không có dấu.

Kiểm mười lăm trường hợp sai tại mỗi cỡ, trong đó có hai ma trận khác hệ nhưng cùng mã hàng theo cùng thứ tự, thiếu cột, đổi kiểu số, đảo trường và dùng mã R29. Thay mảng đầu vào sau khi đọc không được làm thay đổi bản đã xác minh. Tất cả trường phải khớp đúng. Không lấy kết quả kiểm các luật cũ làm bằng chứng về độ chính xác dự đoán.

## Giới hạn

Một CPU riêng tối đa một giờ trên chủ khác screen18, không Internet hoặc kho dữ liệu. Không có tên thật, đặc trưng, trọng số, nhạc, điểm hoặc mặt nạ từ Val. Cả hai phép kiểm không mở tập xác nhận và không làm tăng số ứng viên. Vẫn phải ghim hợp đồng xuất ở cả hai đầu nếu có R3. Không lấy cỡ dựng làm cỡ mẫu nghiên cứu.

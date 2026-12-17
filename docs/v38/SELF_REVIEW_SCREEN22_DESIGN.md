# Kiểm thiết kế screen22 · Ghép theo bản thu trước khi tính guard

**Chỉ thử bằng mã số nguyên dựng.** Chưa dùng hoặc chọn nguồn xác nhận. [Phép ghép](../../scripts/v38/fresh_attributes.py) · [Chương trình thử](../../scripts/v38/screen22_worker.py) · [Hai danh sách](R3_CONTROL_DEPENDENCIES.md).

## Một sai sót nào có thể sống sót sau những kiểm tra trước?

[Screen13](SELF_REVIEW_SCREEN13.md) dùng một cột X cho cả mẫu số và đối chứng. [Screen19](SELF_REVIEW_SCREEN19.md) ghép cột dày ở 202 hệ. Khi khôi phục mặt nạ theo thứ tự từ điển ở danh sách mới, chỉ sắp lại mã đoạn mà bỏ nguyên dãy mã bản thu sẽ không đổi tỷ số điểm trên toàn tập. Điều đó có thể đổi nhóm lấy mẫu, khoảng tin cậy và tên bản bị bỏ. Đếm số hàng, kiểm mỗi bản có bảy đoạn và kiểm điểm chính đều có thể bỏ lọt lỗi. Tên đoạn không cho phép suy ra bản thu.

Kiểm riêng hai kế hoạch với 211 và 213 hệ. Cho mỗi kế hoạch dùng hai cỡ 11 và 40 nguồn dựng. Gán theo vòng để các đoạn cùng nguồn nằm xen kẽ, sau đó tráo thứ tự danh mục. Xác minh thứ tự gốc và ánh xạ mã đoạn sang mã bản thu. Gắn chữ ký thứ hai với thứ tự chuẩn. Chỉ sau khi khóa đầu ra của 141 luật mới tạo nhãn và mã lỗi. Hai cột số nguyên cho biết hệ và đoạn được nhận. Dùng hoán vị riêng cho mỗi cột và mỗi bảng lỗi. Từng cột có biên nhận độc lập với bộ dữ liệu truyền đi.

## Phép đối chiếu nào đủ mạnh?

- Đối chiếu từng giá trị dày, từng tra cứu thưa và đích của từng đoạn. Tự tính hai luật xếp hạng toàn tập trong trường hợp hòa và hai phép đổi đích theo dấu, kể cả hai cách biểu diễn số không. Các luật cục bộ còn lại dùng lại mã R29 nhưng trên thứ tự chuẩn. Kiểm này không loại trừ lỗi chung của chính hàm ra quyết định.
- Kiểm 15 thuộc tính cho X, A0, M0, hai luật xếp hạng, hai phép đổi đích và hệ cuối của mỗi kế hoạch. Một thuộc tính vắng, một có chín đoạn, một có mười đoạn và tỷ số đúng ngưỡng 0,05 ở hệ cuối. Một thuộc tính có hai nguồn nhưng chỉ một nguồn đóng góp mẫu số. Giữ trường hợp mẫu số bằng không khi bỏ nguồn đó, đếm riêng lượt lấy mẫu không xác định. Cũng kiểm một thuộc tính có duy nhất một nguồn.
- Cách thứ hai cộng ba cột số nguyên theo bản gốc rồi lấy trực tiếp 10.000 mẫu có hoàn lại của các tổng với seed 42. Tính lại mọi tỷ số, từng lần bỏ bản và BCa 95% từ hạng giữa và nội suy thống kê thứ tự. Đối chiếu quyết định đúng từng trường hợp, sai số tuyệt đối tối đa 10⁻¹⁰ cho đại lượng hữu hạn. Bộ sinh số ngẫu nhiên và thư viện phân phối chuẩn là phụ thuộc chung. Không kiểm FAD ở đây.
- Cả 11 phép phá phải bị từ chối trong từng ca, gồm tráo nguồn nhưng giữ bảy đoạn, tính lại mã riêng cho nguồn hay cột, bỏ X, đổi nhãn phòng không có lỗi, đổi thứ tự trường, tráo hệ, bỏ một lỗi đang hoạt động và sửa cột sau khi giao. Nếu người tạo dữ liệu ban đầu gán sai đồng thời cả nguồn và biên nhận, cần kiểm chéo dữ liệu gốc. Cơ chế băm không tự phát hiện điều này.

Chỉ một CPU riêng tư tối đa một giờ trên chủ chính, sau đăng ký trên origin và khi có chỗ ngoài ưu tiên gộp R35 và R36, không mạng, không gắn kho hoặc kernel. Không cấp quyền. Mọi trường hợp thiếu hoặc sai đều ngăn công nhận kỹ thuật cho phép ghép. Không cập nhật số biến thể, không dùng để chọn phương pháp. Chưa có phép kiểm nội dung âm thanh, tính độc lập, quyền hoặc chất lượng trên nhạc.

# X vừa là đầu vào suy hao vừa là một đối chứng

**Mục tiêu là kiểm mã cho xác nhận sau này.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen13/protocol.json) · [Lớp mở rộng](../../scripts/v38/input_attribute_panel.py) · [Phép kiểm trên Kaggle](../../scripts/v38/screen13_worker.py).

## Vì sao phải kiểm?

[screen09](SELF_REVIEW_SCREEN09.md) giả định X chỉ dùng để xác định mẫu số cho mỗi thuộc tính. Mã cũ chủ động bác danh sách có X trong các hệ được so sánh. [R26](SELF_REVIEW_R26_DESIGN.md) cho phép đối chứng trả lại chính X nên cần xử lý trường hợp khác. Phép chấm Val của R26 gọi trực tiếp hàm tỷ số với X và không phụ thuộc lớp cũ. Không sửa bộ chấm hay phép đo Val đang chạy.

## Những lỗi nào có thể đổi kết luận?

Nếu nhân bản X trước khi ghép, hai cột có thể theo hai thứ tự hoặc chứa số khác nhau. Nếu cho X làm đích của luật cũ thì tập đối chứng âm thầm thay đổi. Nếu không tách hàng thiếu thuộc tính khỏi sai số bằng 0 thì điều kiện mười đoạn có thể áp dụng sai. [Danh sách](../../scripts/v38/screen13_inputs.py) yêu cầu một X trong 44 đầu ra trực tiếp kể cả đầu vào. X không thể là ứng viên, đầu ra định tuyến hay đích của một luật chuyển mạch. Giữ 139 luật. Bản chụp lỗi không được thay đổi sau khi sửa dữ liệu nguồn.

## Trước phép kiểm

Chỉ dùng số nguyên và quyết định Boolean dựng trên 12, 40 và 80 nguồn nhân bảy phiên bản. Mỗi cỡ kiểm 183 hệ nhân 15 thuộc tính. Đối chiếu sâu 105 tỷ số của X, A0, M0, direct26, linear26, blend26 và một luật định tuyến. Giữ 15 trường hợp phá hỏng hợp đồng, bao gồm thứ tự và vai trò X. Tỷ số chính, mức hợp lệ, bỏ từng nguồn và cận được so theo hai cách gộp trên cùng hàm thống kê đã khóa. Chưa có số kiểm ở thời điểm đăng ký. Một CPU, không gắn dữ liệu hay cấp quyền. Đạt vẫn chưa chứng minh giá trị trên nhạc hoặc độ tin cậy ngoài miền.

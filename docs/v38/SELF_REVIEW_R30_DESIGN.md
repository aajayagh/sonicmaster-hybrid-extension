# R30 · Phản biện thiết kế phép so trên cùng một danh sách

**Có thể khóa thiết kế. Chưa cho chạy.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r30/protocol.json) · [Kiểm tra đăng ký](../../scripts/v38/r30_lock.py) · [Chương trình đo](../../scripts/v38/r30_worker.py) · [Đối chiếu hợp đồng](../../scripts/v38/test_r30_contract.py).

## Phép so cũ còn bỏ sót điều gì?

[Phản biện bản thảo](SELF_REVIEW_FORTY_DRAFT.md) chỉ ra vấn đề tìm kiếm qua nhiều vòng. [R27](SELF_REVIEW_R27.md) đã xác định hai trường hợp còn cận dương trên 37 ứng viên. Cả hai trượt điều kiện tuyệt đối ở [R16](SELF_REVIEW_R16.md). Chưa biết cận chiếu còn dương hay còn khớp được PQ với danh sách đầy đủ. Thêm đối chứng có thể làm mất lợi thế nhưng cũng có thể tạo ra một phép khớp trước đó không tồn tại. Không suy luận chiều thay đổi chỉ từ số hệ.

## Điều gì đã được chọn sau khi nhìn kết quả?

Đã biết dấu của R27 và 40 quyết định phát triển. Câu hỏi về h100k5 và n100k5 được đặt sau khi thấy hai kết quả đó. Đã có đăng ký R23 và R29. Chưa có kết quả gộp của hai vòng lúc lập thiết kế, không dùng điểm từng phiên. Kiểm độ nhạy trên cùng Val, không có xác nhận hay tuyên bố về độ phủ thực sau tìm kiếm. Không đưa các nhánh dừng kỹ thuật của R12 vào tập đã đo. Phải mô tả cả việc loại do kỹ thuật và các lựa chọn trước V38.

## Chống chọn lại phép so

Chốt 16 danh sách gốc và 42 ứng viên. Mỗi ứng viên được so với toàn bộ 197 hệ khác. Số cặp có hướng là 8.274, trên hai trục thành 16.548 tọa độ. Đảo dấu cặp lặp không đổi cực đại trị tuyệt đối. Đơn vị ghép vẫn là bản thu, giữ nguyên bảy phiên bản đi cùng. Không sửa mức PQ, cổng tuyệt đối, tỷ số lỗi, KL, FAD hoặc số lần được đề cử.

1. Lặp lại cực đại trên 3.694 cặp của R27 trong chính 10.000 lượt rút theo nguồn. Kiểm ngưỡng R27 trong sai số 10⁻⁹ và cực đại mở rộng không nhỏ hơn ở từng lượt.
2. So với R27 trên cùng tập có X để lượng hóa riêng phần thay đổi do hiệu chỉnh. Dùng độ rộng mới cố định cho ba tập gồm danh sách gốc, danh sách kèm X và toàn bộ hệ còn lại. Kiểm 4.622 cặp ở bước giữa. Ba vòng R26, R28 và R29 đã có X, không lặp cột.
3. Phân biệt mất bảo đảm có hỗn hợp cùng PQ với trường hợp còn bảo đảm khớp nhưng cận dưới không dương. Ghi cả 42 dòng kể cả các ứng viên trượt ngưỡng. Đối chiếu 80 lần bỏ từng nguồn với kết quả cũ ở nơi có thể. Giữ 80 nguồn ở điểm chính. Khi bỏ một bản chỉ dịch tâm với độ rộng cố định.
4. Không diễn giải hộp tọa độ như tập các tín hiệu có thể sinh đồng thời. Các góc có thể không tương thích vì nhiều hệ dùng chung đầu ra. Cận âm không chứng minh tương đương. Nếu cả hai trường hợp vẫn còn dương, bác giả thuyết của R30.

## Điều kiện thực hiện và nguy cơ sai ghép

Giai đoạn đầu chỉ khóa giao thức và mã đo. Sau khi năm vòng R21, R23, R26, R28, R29 có kết quả, biên nhận và phản biện trong Git, kiểm từng mã băm, thứ tự 560 hàng, dạng khóa bỏ nguồn và ma trận rút. Khóa riêng bindings.json gồm các mã băm và đẩy lên trước khi đo. Không rút gọn khi thiếu một vòng. Chỉ số hóa 16 cột trực tiếp mới, dựng lại hai luật R28 từ đặc trưng cũ. Kiểm cả 198 điểm trên hai trục. Không đưa danh tính, nhạc, nhãn mới hay mô hình vào gói bổ sung.

Một CPU riêng tư tối đa một giờ, không Internet và không cấp quyền. Không trì hoãn R3 cho phép chẩn đoán này. Nếu đủ điều kiện đề cử trước đó thì R3 có ưu tiên. Giữ nguyên thứ tự xét R23 và R29 theo giao thức của từng vòng. Chưa kiểm thực thi số học R30 trên Kaggle.

# Kế hoạch V38

Đích là một bài báo có thể bảo vệ trước phản biện của một venue đạt yêu cầu. Kết quả bất lợi và các phân tích bất định đi cùng kết quả chính.

- R0 kiểm worktree, đầu nhánh, quota và lịch. Lập sổ nguồn dữ liệu đã chạm, tách kết quả lịch sử khỏi số đo mới. Ghi thiếu CI và nguồn chưa kiểm.
- R1 kiểm tài liệu tới thời điểm khả dụng, đối chiếu mã và protocol, ưu tiên kết quả đối chứng bất lợi. Kiểm hạng chính thức, hạn, mẫu, ẩn danh, quy định artifact và form review trước khi chọn venue.
- R2 đăng ký từng vòng trước phép đo, khóa tập phát triển, đối chứng A0, M0 và baseline ở cùng PQ, danh sách mọi biến thể, thống kê, giá thành và luật dừng từng hướng. Mọi phép đo lên Kaggle. Mỗi thất bại có lý do và quyết định tiếp.
- R3 giữ riêng danh sách nguồn chưa dùng trước mọi lần chạy xác nhận. Kiểm giấy phép, SHA và trùng nguồn. Khóa một ứng viên, một lượt. Không dùng lại tập đã xem. OOD và bài dài chỉ mô tả.
- R4 chỉ chuẩn bị khi R2 và R3 cùng đạt. Không chấm Official Test. Chưa có duyệt riêng sau 15/12 cho gói V38. Tuyệt đối không mở Locked Confirm.
- R5 viết bài và phụ lục theo mẫu chính thức, sinh số từ Git, xác minh trích dẫn, kiểm PDF và hướng dẫn tái lập. Bản tóm tắt và bàn giao tiếng Việt.
- R6 đánh giá riêng trước kết luận, ứng viên và phiên bản giấy. Đối chiếu tối thiểu năm bài gần đây cùng venue, dùng form thật, ghi điểm yếu và xử lý. Chỉ kết luận đủ sức khi dự đoán từ weak accept, đủ sản phẩm và không còn lỗi nghiêm trọng. Không cam kết được nhận.
- R7 theo dõi ba bản nhạc còn thiếu và gói nghe nội bộ. Không tạo phản hồi giả, không phát gói. Không có Antigravity theo chỉ đạo mới.
- Cứ hai giờ so lại bằng chứng mới, thời gian còn lại và câu hỏi paper. Mỗi giờ tối đa ba commit. Mỗi thay đổi có ý nghĩa cần được đẩy trong 60 phút.

## Sau R07

Đổi giả thuyết sang dấu hiệu điều biến, không quét thêm D. Giữ các đối chứng utility dày nhất. Nếu không có lợi thế theo giao thức, dừng họ quyết định một chiều này. Khi đó ưu tiên kiểm tra giới hạn của lựa chọn theo clip trước khi đầu tư thêm GPU. Tách kết quả phát triển khỏi việc xác nhận tính tổng quát của phép so. Việc hoàn tất bản dựng không thay điều kiện dừng R6.

## Sau R09

Chỉ thử thêm một lần bộ chọn học trên dữ liệu ngoài fold với mục tiêu rủi ro đuôi cao. So với 73 hệ đã có và các kiểm soát riêng. Nếu không đạt, chuyển loại can thiệp, không thử các phân vị khác trên cùng đặc trưng. Nếu đạt, tách hoàn toàn khâu chuẩn bị xác nhận mới. Nghiên cứu tiền lệ về điểm gãy và độ bao phủ đồng thời để nâng chất lượng kiểm định trước bản giấy mới.

## Sau R10

Đo R11 trực tiếp trên 560 đoạn với dạng sóng mới. So với điều chỉnh mức chung mọi dải, điều chỉnh đối xứng, mốc tĩnh và mọi luật cũ. Giữ bộ chấm đã xác minh. Đóng hướng nếu không thắng như giao thức. Không huấn luyện trên dữ liệu ngoài. Chuẩn bị phép kiểm trùng bản ghi ngay cả khi có dịch cửa sổ. Nâng bản giấy để phản ánh đúng thứ tự thử và các kết quả âm khi từng vòng đã lưu trong Git.

## Phương án dự phòng nếu R11 không đạt

Trước khi đo phải phân tích cả điểm và độ nhạy R11, làm phản biện riêng. [Giả thuyết dự phòng](../../learn/v38_14_harmonic.md) tách ảnh hưởng của vị trí với độ lớn can thiệp bằng phép so ghép theo chuẩn. [Mã thử](../../scripts/v38/structure_transfer.py) chỉ được kiểm cú pháp. Chưa đăng ký, chưa chạy trên tín hiệu, chưa đủ điều kiện phát phiên. Nếu qua cửa R2, ưu tiên chuẩn bị R3 và bỏ qua hướng dự phòng. [Đối chiếu hệ số cố định](FIXED_SLOPE_CHECK.md) chỉ là đề xuất kiểm bổ sung ở cohort mới.

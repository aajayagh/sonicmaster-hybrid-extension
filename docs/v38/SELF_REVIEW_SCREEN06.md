# Kiểm quyết định dựa trên hai đặc trưng âm thanh

**Dựng lại được sáu cột cho toàn bộ 560 đoạn.** [Đăng ký b8f942a](../../artifacts/10_extension/v5/post_c3b/screen06/protocol.json) · [Thiết kế](SELF_REVIEW_SCREEN06_DESIGN.md) · [Đầu ra](../../artifacts/10_extension/v5/post_c3b/screen06/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen06/receipt.json).

## Có tái tạo thật hay chép bảng cũ?

Đã đọc lại [mã trích và thứ tự đối chiếu](../../scripts/v38/screen06_worker.py). Với từng cặp X và S đã khóa, mã kiểm đầu ra float M0 theo SHA, ghi sang FLAC PCM24 trong bộ nhớ rồi giải mã. Việc ước lượng độ tương đồng với X và mức thay đổi điều biến không dùng tham chiếu sạch. Hàm tính xong mặt nạ trên các giá trị mới trước khi mở bảng lịch sử để so.

Sai lệch tuyệt đối cực đại bằng 0 ở cả sáu cột. Ngưỡng đăng ký là 10⁻⁶ mỗi cột. Giữ nguyên utility và hai đầu vào rủi ro. Không có quyết định khác trong 133 quy tắc cục bộ trên 80 bản với 560 đoạn. Phiên CPU riêng tư v1 mất 570,399 giây trong worker. SHA-256 kết quả là `aadf7133b93cfadaeed88c1aa9cabe318f6da6627cfa1d2510e0aebe68649e01`.

## Hai phép kiểm có khớp nhau?

Sau khi biết kết quả, [kiểm tra liên kết](../../scripts/v38/screen06_bindings.py) đối chiếu các gói đã chạy. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen06/bindings.json) xác nhận cùng thứ tự và SHA của X, S cho cả 560 đoạn, cùng mã ra quyết định, cây và cấu hình. Hai cột số 3 và 6 của bảng sáu cột khớp từng byte với hai đầu vào cố định trong [screen04](SELF_REVIEW_SCREEN04.md) sau cùng một phép tuần tự hóa. Ba đầu vào cố định ở chiều ngược lại khớp giá trị tham chiếu của screen04. Đây là kiểm bằng chứng có sẵn, không có lần chấm hay lấy mẫu mới.

## Giới hạn

screen04 và screen06 dùng chung nhiều đoạn mã. Sai sót trong công thức chung có thể không bị lộ. Hai kiểm tra tách rời chưa xác nhận toàn bộ chuỗi từ sinh teacher, sinh M0 tới kết xuất trên bản thu mới. Sáu luật M3 còn lại thuộc screen04. Không đổi 133 luật thành 133 phép thử độc lập. Không có đánh giá nghe, kết luận chất lượng hoặc đề cử. R21 vẫn cần hai đối chứng còn thiếu.

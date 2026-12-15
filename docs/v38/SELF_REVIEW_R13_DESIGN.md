# R13 · Phản biện trước thí nghiệm

**Chỉ xét thăm dò trên Val.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r13/protocol.json) · [Nguồn phương pháp](../../learn/v38_16_crossfit_filter.md) · [Kiểm nguồn ngoài fold](../../scripts/v38/fold_inventory.py).

## Tách tập và mục tiêu

Từng bản trong 420 bản train được dự đoán bởi một mô hình không dùng bản đó để học hoặc chọn epoch. Kiểm lại cả SHA của từng biên nhận tải từ máy chủ với Git và khớp chủ thực thi trong LEASE V37. Hai phân hoạch không giao mã bản thu. Không bảo đảm tách nghệ sĩ. Mô hình được đánh giá trên Val vẫn có lịch sử phát triển và chọn epoch của chính nó. Không suy diễn đây là xác nhận độc lập.

Gói trích xuất chỉ mang danh sách train và Val, mã mô hình đã khóa, hai mô đun xử lý và giao thức. Bảng thống kê phân tầng không vào gói. Bộ nạp chỉ đọc đoạn thuộc tập ngoài fold trong train. Chỉ đọc bản sạch để tạo đích sau khi đã tạo đặc trưng. Định danh chỉ dùng để kiểm tệp, bảo đảm phân hoạch và thứ tự. Không đưa PQ hoặc nhãn suy hao vào bộ học. Teacher ban đầu vẫn phụ thuộc prompt. Không gọi toàn bộ đường xử lý là không cần nhãn.

## Phép so nào trả lời giả thuyết?

- So y với c để kiểm tác dụng so với hiệu chỉnh trung bình theo dải. So với e để tách giá trị của thông tin chênh lệch giữa các đầu vào. E đã phụ thuộc cả X và S. So với i để tách định vị theo thời gian.
- Cùng quyết định giữ clip cho cả ba đối chứng. Cùng mức trần không bảo đảm cùng năng lượng thay đổi. So cùng PQ theo giao thức và so trực tiếp cùng ngưỡng trả lời hai câu hỏi khác nhau. Không dùng các điểm R12 chưa xác minh.
- Hồi quy tuyến tính có thể học một thay đổi mức trung bình hoặc bám quá mức vào teacher. Đích là chênh lệch log công suất cục bộ. Nó không bảo đảm tăng SSIM, chất lượng nghe hay PQ. Giữ tất cả 114 hệ đã xác minh và 16 đối chứng mới. Rủi ro chọn nhiều lần trên Val vẫn tồn tại.
- Đặc trưng dùng cùng cửa sổ cố định ở train và Val. Điểm không khớp còn lại là hiệu chỉnh phổ tĩnh trên đoạn 5 giây so với gần 30 giây, kích thước tập học của các mô hình con và khoảng thời gian dùng cho phương án i. Không suy rộng lên toàn bài.

## Kiểm kỹ thuật phải có sau đăng ký

Chưa có kết quả R13. Đã kiểm tĩnh quy mô gói, năm SHA mã, biên nhận và tệp kèm từng fold. Chỉ phát hành quyền READER tạm của bộ crop cho đúng hai tài khoản phụ đã chạy các fold đó. Đóng từng quyền sau khi thu, bắt buộc kiểm từ chối trước khi gộp. Kiểm đủ các nguồn, Gram, hai cách giải hồi quy, dấu vân tay của cùng mô hình cho bốn đầu ra và phép đồng nhất trước khi gộp điểm. Không sửa hệ số hoặc chọn lại phương án theo Val trong cùng vòng.

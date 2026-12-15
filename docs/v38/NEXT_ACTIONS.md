# Tiếp tục trong phiên V38

1. Đã kiểm R0 và danh mục dữ liệu đã chạm. Ảnh API lưu ở .git/v38 bên clone gốc. Không gửi công việc đến tài khoản có trạng thái chưa xác minh.
2. Đã có EVIDENCE_MAP và hai chỉ mục Git. R1 đã đối chiếu ICORE và ICME. R06 có protocol. Kiểm git show và ls-remote trước khi chạy.
3. Không đọc kết quả mới trước khi giao thức của vòng có trên origin. Mỗi lần gửi dùng một bộ điều phối, kiểm quota và LEASE. Không dùng thước đo làm nhãn huấn luyện trái quy định.
4. Xem PLAN_V38 để theo dõi R2–R7. Không ghi đã hoàn tất khi thiếu xác nhận hoặc phản biện.

5. Đọc r06/protocol.json. Lấy đúng score-only của r05 (export0/2/3, M1, input, A0, utility của parity0). Không mở số xác nhận cũ để điều chỉnh. Chuẩn bị worker cột FAD cùng bảng 10.000 draw theo nguồn và reducer trên Kaggle. Kiểm SHA rồi ghi LEASE trước gửi. Sổ quyền và gói cục bộ V38 nằm tại .git/v38 ở clone chính. Không chạy lại việc đã có receipt. Đọc chỉ đạo trong OWNERSHIP.

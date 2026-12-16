# Phản biện thay đổi nơi tổng hợp R29, R30, R31 và R32

**Chỉ chấp nhận đổi nơi chạy những phiên CPU chưa từng được cấp.** Ngày 17/12/2026, giao diện công khai của [Kaggle](https://www.kaggle.com/terms) hiển thị bản hiệu lực 22/06/2025. Mục “What are the basics of using Kaggle?” giới hạn mỗi người ở một tài khoản hoạt động và không cho chia sẻ tài khoản. Mục 9 phân biệt nội dung chỉ chủ xem, nhóm giới hạn và công khai. Trang HTML ban đầu chỉ là khung ứng dụng. Không lấy mã băm của khung làm bằng chứng cho nội dung. Không xác nhận quyền đối với bản nhạc mới từ chế độ riêng tư.

## Dữ liệu đã biết khi quyết định

R29, R31 và R32 đã bắt đầu dựng trên cùng tài khoản. R31 đã có kết quả kỹ thuật huấn luyện. Không có LEASE, gói, kết quả hoặc thư mục thu cho ba lần tổng hợp. Chưa có bindings hoặc phiên R30. Nhật ký tiến độ không được dùng để chọn nhánh. Thay đổi sau khi bắt đầu dựng là sai khác với kế hoạch vận hành ban đầu, phải công bố cùng biên nhận. Không nhận là đã đăng ký một chủ từ đầu. Không thay các lần cấp cũ. Không dùng điều khoản hiện tại để kết luận tình trạng người vận hành trong quá khứ.

## Có cách nào đổi kết quả qua việc đổi chủ không?

- Bản sao R25 lấy từ đúng thư mục cục bộ đã tạo trước đây. Đối chiếu 29 tệp số và một bảng kê, khớp biên nhận R25. Cấm thêm hoặc thay tệp, thay danh sách đối chứng, mở quyền đọc hoặc đăng nhập tài khoản thứ hai. Chủ hiện tại cũng là chủ của năm phiên dựng. Mỗi kho phải riêng tư, không cộng tác viên. Chỉ mã định danh kho và mã định danh phiên trên Kaggle thay đổi. Tệp khai báo cục bộ gốc chỉ để đối chiếu.
- [Mã chuyển gói](../../scripts/v38/primary_store.py) kiểm nội dung cục bộ, Git, trạng thái, số lượng, kích thước, chủ và ACL. Kiểm kích thước từ API chưa chứng minh nội dung. Chương trình tổng hợp phải tự kiểm các SHA sau khi gắn kho. Không đổi chương trình đo hay bất kỳ tệp đăng ký nào. Không chuyển âm thanh hoặc trọng số trong gói số.
- [Điều phối tổng hợp](../../scripts/v38/primary_summary.py) tái dựng gói, so trọn mã, kiểm SHA từ xa, phiên bản, nguồn, khóa đăng ký, LEASE, quota, ngân sách và trình tự. Phải tính cả phiên ngoài dự án khi kiểm chỗ trống. Chưa cấp nếu đã có ý định gửi, phiên, LEASE, kết quả hoặc biên nhận. Không tự thử lại.
- [R30](../../scripts/v38/primary_diagnostic.py) giữ nguyên chương trình và bindings trước khi cấp. [R32](../../scripts/v38/primary_phase.py) đọc biên nhận mới thay cho đường dẫn dành cho chủ cũ. [Kiểm thử](../../scripts/v38/test_primary_reduction.py) đối chiếu trực tiếp mã đóng gói và ghép dữ liệu với bản đã khóa. Không dùng R30 để chọn lại. Chỉ tổng hợp R31 sau khi xác minh bindings R30 trên origin. R32 đòi đủ cả hai phản biện R29 và R31.
- Mọi so sánh, trọng số lấy mẫu lại, tập bản ghi, X, ngân sách và thứ tự đề cử giữ nguyên. Sai số giữa môi trường vẫn phải nằm trong biên đã khóa. Cần kiểm riêng đầu ra thật và đối chiếu sổ trước khi dùng vào bài. Chưa xác minh được thời gian chạy hay kết quả. Không có quyết định khoa học từ thay đổi này.

[Đăng ký vận hành](../../artifacts/10_extension/v5/post_c3b/primary_reduction/transport.json) phải có trên origin trước khi tạo kho hoặc cấp phiên. Không đổi quy tắc R3, R4 hoặc mở hai tập khóa.

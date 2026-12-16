# Giới hạn còn lại

- Official Test chỉ được chấm khi có gói R4 hợp lệ và tin nhắn duyệt mới cho đúng gói. Chưa đạt bước này. Không có yêu cầu duyệt hiện tại.
- MedleyDB còn thiếu ba bản phối toàn bài và mốc nguồn hợp lệ. [Đối chiếu V37](../v37/BLOCKED_FOR_BAO.md). Không suy rộng mẫu hai bài.
- [Gói nghe](../v37/LISTENING_PACK.md) nội bộ chưa phát và chưa có phiếu thật. Không mời người, không mô phỏng, không nộp bài hoặc phát hành. Vẫn nghiên cứu và viết trên các nguồn được phép.

- 07:12 ngày 16/12 VN · Tạm chặn việc khởi chạy inverse21 r1 và mean21 r2 theo §11. Mỗi tên đã nhận ba HTTP 429 không có Retry-After. Sau khi số CPU hoạt động của chủ giảm từ bốn xuống hai, yêu cầu vẫn bị từ chối. Kiểm danh mục 269 phiên và tra trực tiếp cả hai tên lúc 07:12, chưa có phiên hoặc ACK. Không gán nguyên nhân cho quota GPU. Không cần Bảo thao tác. Giữ mọi điều kiện. Tiếp tục thu hai kết xuất P đang chạy, kiểm bản T, giải quyết điều kiện R3 và chuẩn bị các phép thử độc lập. Khi có bằng chứng mới về khả năng cấp phiên, đánh giá lại với chủ đã đăng ký. Không bỏ đối chứng hoặc tự lặp ý định cũ.

- 07:31 VN ngày 16/12 · [Kiểm lại P](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json). Cùng chủ được cấp screen06 sau khi không còn phiên nào hoạt động. Sau đó yêu cầu mean21 r2 với một CPU hoạt động vẫn bị từ chối, HTTP 429 lần thứ tư. inverse21 giữ ba lần, không gửi tiếp. Hai phiên chưa tồn tại sau đối chiếu. Không suy ra hạn mức hay thời điểm khôi phục. Khóa đợt này, không lặp cùng căn cứ, không đổi chủ. Chưa cần Bảo thao tác. Giữ R23 theo điều kiện cũ. Làm R25 độc lập và tiếp tục nghiên cứu đối chứng, dữ liệu xác nhận.

- 07:45 ngày 16/12 VN · Hai lần đọc API goal xác nhận BLOCKED, trước đó ACTIVE lúc 07:36. Không có nguyên nhân trong phản hồi. Công cụ goal chỉ cho người dùng hoặc hệ thống khôi phục ACTIVE. Lịch 15 phút vẫn đúng chat và nội dung, đã kích hoạt 07:44:46. Tiếp tục việc theo lịch. Không tạo mới hoặc đóng mục tiêu. Chỉ Bảo cần dùng Resume nếu muốn khôi phục cơ chế goal độc lập.

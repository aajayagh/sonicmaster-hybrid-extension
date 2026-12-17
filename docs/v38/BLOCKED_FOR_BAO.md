# Giới hạn còn lại

- Official Test chỉ được chấm khi có gói R4 hợp lệ và tin nhắn duyệt mới cho đúng gói. Chưa đạt bước này. Không có yêu cầu duyệt hiện tại.
- MedleyDB còn thiếu ba bản phối toàn bài và mốc nguồn hợp lệ. [Đối chiếu V37](../v37/BLOCKED_FOR_BAO.md). Không suy rộng mẫu hai bài.
- [Gói nghe](../v37/LISTENING_PACK.md) nội bộ chưa phát và chưa có phiếu thật. Không mời người, không mô phỏng, không nộp bài hoặc phát hành. Vẫn nghiên cứu và viết trên các nguồn được phép.

- 07:12 ngày 16/12 VN · Tạm chặn việc khởi chạy inverse21 r1 và mean21 r2 theo §11. Mỗi tên đã nhận ba HTTP 429 không có Retry-After. Sau khi số CPU hoạt động của chủ giảm từ bốn xuống hai, yêu cầu vẫn bị từ chối. Kiểm danh mục 269 phiên và tra trực tiếp cả hai tên lúc 07:12, chưa có phiên hoặc ACK. Không gán nguyên nhân cho quota GPU. Không cần Bảo thao tác. Giữ mọi điều kiện. Tiếp tục thu hai kết xuất P đang chạy, kiểm bản T, giải quyết điều kiện R3 và chuẩn bị các phép thử độc lập. Khi có bằng chứng mới về khả năng cấp phiên, đánh giá lại với chủ đã đăng ký. Không bỏ đối chứng hoặc tự lặp ý định cũ.

- 07:31 VN ngày 16/12 · [Kiểm lại P](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json). Cùng chủ được cấp screen06 sau khi không còn phiên nào hoạt động. Sau đó yêu cầu mean21 r2 với một CPU hoạt động vẫn bị từ chối, HTTP 429 lần thứ tư. inverse21 giữ ba lần, không gửi tiếp. Hai phiên chưa tồn tại sau đối chiếu. Không suy ra hạn mức hay thời điểm khôi phục. Khóa đợt này, không lặp cùng căn cứ, không đổi chủ. Chưa cần Bảo thao tác. Giữ R23 theo điều kiện cũ. Làm R25 độc lập và tiếp tục nghiên cứu đối chứng, dữ liệu xác nhận.

- ĐÃ GIẢI QUYẾT lúc 08:53:36 VN ngày 16/12. Goal trên Codex chuyển từ BLOCKED về ACTIVE trên đúng chat sau khi Bảo khôi phục. Một lịch 15 phút ACTIVE, khớp §12. Hai lần kiểm lúc 07:45 đã ghi nhận trạng thái BLOCKED. Không cần Bảo thao tác thêm với goal hoặc lịch.

- 09:11 VN ngày 16/12 · [Chứng cứ mới](SELF_REVIEW_R21_INPUTS.md) xác nhận cùng chủ đã nhận phiên R26 với toàn bộ tập nguồn trùng hai đối chứng còn thiếu của P. Đối chiếu lại trên đúng chủ sau khi biên nhận có trên origin. Hai tên vẫn phải được xác minh chưa có phiên trước bất kỳ ý định mới nào. Không cần Bảo xử lý.

- ĐÃ GỠ VƯỚNG CẤP PHIÊN P lúc 09:19 VN ngày 16/12. Cùng chủ đã nhận cả hai tên gốc sau [kiểm nguồn](SELF_REVIEW_R21_INPUTS.md). API xác minh hai phiên v1 riêng tư, cùng SHA, đang chạy. Chỉ kết luận về việc cấp phiên. Không sửa lịch sử bảy yêu cầu bị từ chối, không gửi trùng. Chưa có quyết định khoa học, không cần Bảo thao tác.

- Ngày 16/12 lúc 11:07 VN, hai lần đọc goal cho thấy BLOCKED sau lần ACTIVE 11:04. Công cụ quản lý goal không thể khôi phục, chỉ người dùng hoặc hệ thống thay đổi trạng thái đó. Đã thông báo cho Bảo. Lịch 15 phút vẫn ACTIVE ở đúng chat và vừa chạy. Không có lệnh dừng công việc. Vẫn tiếp tục P và R26 theo lịch hiện có, không tạo thêm lịch hoặc goal.

- ĐÃ KHÔI PHỤC ngày 16/12. Sau khi Bảo bật lại, API xác nhận goal ACTIVE lúc 11:16:53 và 11:19:48. Đúng một lịch 15 phút khớp nội dung và chat. Không cần Bảo làm gì thêm.

- ĐÃ KHÔI PHỤC ngày 16/12. Goal mang trạng thái BLOCKED lúc kiểm 12:08. Bảo đã bật lại và API trả ACTIVE lúc 12:13 và 12:15. Giữ đúng một lịch 15 phút. Không cần thêm thao tác.
- R23 có hai yêu cầu log23 và một yêu cầu median23 bị từ chối HTTP 429. Không có phiên cho ba yêu cầu này. Đây là vấn đề cấp tài nguyên do tác vụ chính xử lý. Hai phiên khác của R23 đang chạy. Không cần duyệt, không đổi chủ, không cấp quyền tạm ở bước này.

- 16/12 lúc 12:50:56 VN, goal chuyển từ ACTIVE về BLOCKED. Đã xác minh hai lần lúc 12:52, còn BLOCKED lúc 13:07. Công cụ chỉ cho người dùng hoặc hệ thống khôi phục. Đã báo Bảo. Đúng một lịch 15 phút còn ACTIVE, đã nhận lượt 12:51 và 13:06. Không tạo bản sao hoặc tự đổi trạng thái. Vẫn tiếp tục Kaggle và nghiên cứu.

- ĐÃ KHÔI PHỤC ngày 16/12. API goal ACTIVE khi đối soát 23:45. Phát hiện lịch cũ PAUSED và bật lại đúng lịch đó lúc 23:46 theo §8, xác minh ACTIVE, một lịch, đúng chat và §12. Không cần Bảo thao tác. Các từ chối 429 của R23 đã có phiên tiếp theo. Lỗi mới ở log23 xảy ra trước khi chấm, đang xử lý riêng.

- 17/12 lúc 00:10:48 VN, API goal chuyển về BLOCKED. Kiểm lại lúc 00:16 và 00:19 vẫn cùng trạng thái. Chưa có thông tin về nguyên nhân. Chỉ Bảo hoặc hệ thống có thể khôi phục goal hiện có. Đã báo Bảo. Lịch 15 phút vẫn ACTIVE ở đúng chat và đã có lượt 00:12. Giữ lịch này và làm tiếp R23, R29, kiểm đối chứng và yêu cầu trình bày.

- 2026-12-17T00:58:49+07:00 · ĐÃ KHÔI PHỤC. Bảo bật lại goal, API xác nhận ACTIVE lúc 00:57 VN ngày 17/12. Một lịch 15 phút trên đúng chat, khớp §12. Không cần thêm thao tác.

- 2026-12-17T01:28:03+07:00 · Goal trở về BLOCKED, mốc cập nhật 01:15:06 VN, API kiểm lại nhiều lần tới 01:27. Chưa xác định nguyên nhân. Chỉ Bảo hoặc hệ thống khôi phục được goal. Đã báo Bảo. Lịch 15 phút vẫn ACTIVE, khớp §12 và chat. Đang tiếp tục R23, R29, R30 và nghiên cứu phương án mới.

- 2026-12-17T08:06:44+07:00 · ĐÃ KHÔI PHỤC. Bảo đã bật lại goal. Kiểm qua API 08:06 VN ngày 17/12, trạng thái ACTIVE, đúng một lịch 15 phút trên cùng chat theo §12. Không cần thao tác thêm.

- 2026-12-17T15:38:53+07:00 · API goal vẫn báo BLOCKED lúc kiểm lại sau yêu cầu tiếp tục. Chỉ người dùng hoặc hệ thống khôi phục được trạng thái đó. Đã báo Bảo. Tác vụ vẫn tiếp tục theo chỉ đạo mới. Đã xác minh một lịch 15 phút ACTIVE khớp chat và §12 sau khi lịch cũ bị xóa.

- 2026-12-17T15:53:11+07:00 · ĐÃ KHÔI PHỤC sau yêu cầu tiếp tục tại chat mới. Chat trước báo lỗi hệ thống và lịch ở trạng thái PAUSED. Đã chuyển đúng lịch đó sang chat mới, kiểm một lịch 15 phút ACTIVE có nội dung §12, kiểm goal ACTIVE đúng mục tiêu. Không cần Bảo thao tác.

# Kiểm lại đường biên qua bản C từ bảng ẩn danh

**Khớp kết quả tại điểm quan sát của cả chín vòng có ứng viên.** [Thiết kế](SELF_REVIEW_SCREEN10_DESIGN.md) đăng ký tại 8d68a75. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen10/receipt.json) ghim [kết quả](../../artifacts/10_extension/v5/post_c3b/screen10/result.json) SHA-256 8a37bac349ff4585ca5a1b30809aab33ca405a72f237a3aa4452d50eee3653e5. Một phiên Kaggle CPU, 0,532 giây trong worker, tắt Internet, không gắn kho và không mở quyền đọc.

## Phép kiểm khác bộ gộp ở đâu?

[Chương trình độc lập](../../scripts/v38/replay_points.py) đọc bảng ẩn danh khóa tại 3d841ad. So với cách duyệt mọi cặp bằng số dấu phẩy động, phép kiểm dựng bao lõm bằng phân số, đối chiếu đường thẳng đỡ ở mọi điểm đối chứng và thay ngược trọng số hỗn hợp. Kiểm cả cỡ nhóm, sai số tổng hợp của 15 thuộc tính, ngưỡng PQ, SSIM, KL. Có thể kiểm lại quyết định từ số lượt có miền và cận đã lưu. Không thể tái tạo các cận ấy từ bảng tổng.

| Nghiên cứu | Hàng | Ứng viên | Qua điểm | Qua cận với đủ miền | Đồng thời |
|---|---:|---:|---:|---:|---:|
| U | 17 | 6 | 6 | 0 | 0 |
| D | 53 | 4 | 4 | 0 | 0 |
| M | 73 | 4 | 4 | 0 | 0 |
| Q | 99 | 4 | 4 | 0 | 0 |
| W | 114 | 4 | 4 | 0 | 0 |
| Y | 134 | 4 | 4 | 0 | 0 |
| V | 159 | 5 | 0 | 1 | 0 |
| L | 164 | 2 | 0 | 2 | 0 |
| C | 169 | 2 | 2 | 0 | 0 |
| Tổng | 982 | 35 | 28 | 3 | 0 |

982 hàng bao gồm các đối chứng được dùng lại qua nhiều vòng. Không có 982 phép thử độc lập. Cả 35 vị trí PQ quan sát đều nằm trong miền. Lệch tối đa của các phép thế và đối chiếu dưới 6,93 × 10⁻¹⁶ so với dung sai 10⁻¹⁰. Cả bảy tình huống sai có chủ đích đều được phát hiện sau khi thay mã kiểm CSV, kể cả cánh bị đổi vai trò và nội dung bị thiếu.

## Gói và giới hạn

[Đóng gói riêng](../../scripts/v38/replay_bundle.py) tạo hai ZIP trùng byte gồm chín CSV, một bảng JSON, một chương trình chuẩn Python và hướng dẫn. SHA-256 f3b999c4b47d024682e012a803ac48e5f285b7f1f52c4171b637aeba0f62fa93, kích thước 159.247 byte. Không thay ZIP bổ sung của bản thảo. Không phát hành.

Sau khi đã lưu biên nhận, dòng in thống kê chung dùng tên trường cases cho báo cáo có trường panels. Lúc đóng gói, lần đầu đọc mã giao thức ở cấp ngoài thay vì trường proof của biên nhận. Đã sửa hai chỗ, thêm kiểm thử và dùng lại đúng tệp gốc. SHA-256 trước và sau kiểm lại giống nhau, không chạy lại phép đo. Kiểm tra tính nhất quán của bảng không thay thế bằng chứng trên nguồn mới, không tạo cổng mới và không thay đổi kết luận R17 hay R6.

# Phản biện kiểm miền thuộc tính trên dữ liệu dựng

**Đạt cả sáu trường hợp.** [Thiết kế](SELF_REVIEW_SCREEN09_DESIGN.md) đăng ký tại 71f080f, [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen09/receipt.json), [kết quả](../../artifacts/10_extension/v5/post_c3b/screen09/result.json) SHA-256 296374897ef8fae847a35e9137dd7c33602a08225a1468b5ce5d09a34b172219. Phiên CPU riêng 11,148 giây, tắt Internet, không gắn nguồn và không cấp quyền đọc.

| Lược đồ | Nguồn mỗi lần | Hệ | Cặp hệ và thuộc tính đối chiếu mỗi lần | Tỷ số kiểm sâu mỗi lần |
|---|---|---:|---:|---:|
| R18 | 12 rồi 40 | 174 | 2.610 | 30 |
| R20 | 12 rồi 40 | 179 | 2.685 | 30 |
| R21 | 12 rồi 40 | 184 | 2.760 | 30 |

Đối chiếu giá trị từng đoạn trên mọi hệ sau khi trộn thứ tự các bảng riêng. Mỗi lần chỉ kiểm sâu một đầu ra trực tiếp và một luật dùng A0, 15 thuộc tính mỗi hệ. Các nhóm đặc biệt có 0, 9, 10, 14 và 7 đoạn. Nhóm 10 đoạn có tỷ số đúng 0,05 vẫn đạt. Nhóm hai nguồn mất mẫu số khi bỏ một nguồn, được giữ là không xác định. Có 10.000 lượt bootstrap theo nguồn, seed 42. Lệch tối đa giữa hai cách gộp bằng 0 trên các đại lượng ước lượng được, nhỏ hơn ngưỡng 10⁻¹⁰. Cả chín lỗi cố ý đều bị từ chối trong mỗi lần thử.

Giá trị dựng là số nguyên nhỏ. Hai phép tính còn dùng chung cách lấy mẫu và dựng khoảng. Kết quả không bảo đảm không gặp lỗi làm tròn, nhầm nhãn thực, sai sót từ bộ chấm hay thủ tục dừng ngoài dự kiến trên dữ liệu mới. Quan trọng nhất, không được xóa một hàng thiếu sai số để cứu bước chấm. Kiểm kỹ thuật không mở tập xác nhận và không thêm ứng viên.

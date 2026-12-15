# Phản biện riêng trước kiểm kỹ thuật screen02

**Chấp nhận kiểm kỹ thuật, không coi đây là xác nhận ngoài mẫu.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen02/protocol.json), [kết quả dẫn đến thay đổi](SELF_REVIEW_SCREEN01.md), [tài liệu](../../learn/v38_13_overlap.md).

- Điểm yếu của screen01 không nằm ở trùng nguyên tệp. Khi đặt tốc độ giữa các nút chỉ còn 3/80 ca trúng. Cửa sổ ngắn khôi phục khớp giữa nhưng có thể bỏ sót phần đầu hay cuối và có thể làm tăng số khớp khác ID.
- Dùng 120 nguồn khác trong 420 nguồn huấn luyện nội bộ, lấy thứ tự băm đã khóa. Không trùng 80 mã truy vấn trước, vẫn thuộc ngân hàng 500 mã đã dùng. Không lấy mẫu từ test, không tải tài liệu ngoài để tạo truy vấn và không loại trừ theo điểm.
- Giữ nguyên mốc và ngưỡng trước. Mã dùng chung hàm đặc trưng, trích cửa sổ, tỷ lệ và bootstrap từ screen01. Tách lợi ích của lưới tốc độ dày với thêm vị trí mẫu ngắn. Duyệt cùng một lưới cho mọi truy vấn. Hai hệ số tốc độ nghịch đảo 407/400 và 389/400 nằm đúng giữa hai nút tìm kiếm liên tiếp. Ca kết hợp có đổi tốc độ, ba giây trùng, thay kênh, mức và Vorbis.
- Giữ cả phép kiểm chéo mã trên từng nguồn. So sánh lồng nhau không cho phép số trúng giảm. Không diễn giải hợp nhiều phép tìm là thuật toán độc lập. Mọi phép kiểm bắt buộc phải qua cận nhị thức một phía như giao thức. Ca trượt đóng hướng tăng mật độ lưới. Không kết luận hai bản thu độc lập chỉ từ một kết quả âm.
- Chỉ thêm một phiên CPU trên tài khoản chủ, kiểm dung lượng và quota trước gửi. Không tạo quyền mới. Nếu hệ tốt hơn ở crop, vẫn cần xác minh bằng chứng trên cửa sổ đủ dài, nghệ sĩ, file gốc và giấy phép trước một lượt R3 có giao thức riêng. Không đưa kết quả kỹ thuật vào số biến thể phục hồi.

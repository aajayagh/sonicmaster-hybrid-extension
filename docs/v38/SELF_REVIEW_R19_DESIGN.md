# Phản biện thiết kế R19 trước khi chạy

**Đây là chẩn đoán hậu kiểm, không phải xác nhận.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r19/protocol.json) dựa trên [lần đảo ở R16](SELF_REVIEW_R16.md) và [chứng minh](../../learn/v38_23_denominator.md). Đã biết nguồn nào đảo kết luận của h100k5. Chưa chạy phép tính nồng độ mẫu số. Câu hỏi là có một bản đóng góp quá nửa mẫu số hay không và liệu bản đó cũng là bản làm đổi kết luận. Mốc một nửa chỉ diễn giải nghĩa đa số.

## Bằng chứng độc lập đến mức nào?

- Mỗi hệ trong số chín hệ có đủ sai số gốc đều được kiểm bằng tổng trực tiếp và công thức suy từ bỏ từng nguồn. Với các hệ khác, kiểm công thức chỉ cho thấy tính tự nhất quán của tệp đã ghi. Nếu chính bộ chấm gốc sai, đồng nhất thức đại số không phát hiện được mọi lỗi.
- Trên clip, báo cả 164 hệ gồm ứng viên và đối chứng R16. Các hệ phụ thuộc nhau, không xem mỗi lần đảo như một sự kiện độc lập. Trên 14 thuộc tính còn lại, dùng cùng chín hệ định trước. So sánh A0, M0, FAD và đường biên được giữ nguyên từ R16. Không tái tạo hay xếp hạng thêm phương pháp.
- Mỗi nguồn được lấy nguyên cụm. Trong một thuộc tính, mẫu số có thể nhỏ. Giao thức không bỏ lượt thiếu miền hay loại ngoại lai. Không hợp lệ về mặt kỹ thuật thì chưa kết luận. Khoảng ghép theo nguồn chỉ áp dụng cho tỷ số hoặc hiệu tỷ số. Số nguồn đồng trọng số tương đương là đặc điểm của mẫu hiện tại.
- Phân tầng theo sự xuất hiện của bản có tỷ trọng lớn nhất chỉ để mô tả. Các nhóm không phải mẫu xác nhận. Chọn lại trọng số, bỏ nguồn hoặc quyết định nghe hay hơn từ đây đều vượt phạm vi.

[Đầu vào](../../scripts/v38/influence19_inputs.py) chỉ gồm mã nguồn, số thứ tự nội bộ của nhóm, sai số và số đã đăng ký. Không có tín hiệu, đặc trưng mạng, mã định danh nguồn hay nhãn để học. [Bộ tính](../../scripts/v38/worker19.py) chỉ chạy trên CPU Kaggle, [bộ kiểm](../../scripts/v38/audit19.py) đối chiếu kết quả với bản ghi đã khóa. Chưa có tập xác nhận mới, không truy cập hai tập khóa.

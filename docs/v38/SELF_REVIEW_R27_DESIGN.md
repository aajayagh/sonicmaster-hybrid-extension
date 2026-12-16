# R27 · Phản biện trước phép chiếu miền bất định

**Không có phương án phục hồi mới.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r27/protocol.json) · [Cơ sở](../../learn/v38_38_projection.md) · [Hình học](../../scripts/v38/projection27.py) · [Chương trình](../../scripts/v38/r27_worker.py) · [Đối chiếu](../../scripts/v38/audit27.py).

## Câu hỏi nào vẫn chưa có lời giải?

[Phản biện bản có X](SELF_REVIEW_X_DRAFT.md) lưu ý điểm gãy khi đổi đối chứng. [R25](SELF_REVIEW_R25.md) giữ bốn dấu dương sau khi bổ sung X. Thêm đối chứng chỉ kiểm một khía cạnh. Sự tồn tại của một hỗn hợp cùng PQ cũng phụ thuộc các trung bình đo trên 80 bản. Kiểm xem bao nhiêu trong bốn cận đó thiếu bảo đảm khớp PQ hoặc mất dấu dương khi cùng làm nhiễu tất cả tọa độ trong một miền ước lượng.

Giữ toàn bộ 37 ứng viên của 11 nghiên cứu đã phân tích trong R25. Không xem điểm P hay R26 và không đưa hai vòng này vào phạm vi phép chiếu. Không đổi lịch đề cử. Chỉ đọc số đã có ở kho R25 cùng chủ, xác minh lại kho riêng và danh sách quyền trống. Không phát sinh FAD, tín hiệu, huấn luyện hay biến thể mới.

## Biên tính thế nào?

Với mỗi cặp, x bằng PQ đối chứng trừ PQ ứng viên, y tương tự cho SSIM. Tìm tung độ cao nhất của bao lồi tại x bằng 0 rồi đổi dấu. Giữ mọi điểm kể cả A0 và M0-PCM24. Tính độ lệch chuẩn của hiệu theo bản chia căn 80, chặn dưới bằng 10⁻⁹ và báo số trường hợp chạm sàn. Trong mỗi mẫu ghép lấy cực đại trị tuyệt đối của sai lệch trung bình đã chuẩn hóa trên 7.388 tọa độ. Dùng phân vị 95% theo quy tắc higher trên 10.000 lượt, seed 42. Dùng cùng độ rộng cho tập đối chứng gốc và tập có X.

Gọi [l,h] và [b,t] là hai khoảng của một đối chứng. Nếu min h ≤ 0 ≤ max l thì mọi cấu hình trong hộp đều cho phép khớp. Nếu chỉ min l ≤ 0 ≤ max h thì có thể có hỗn hợp nhưng chưa chắc tồn tại. Trường hợp sau chỉ báo cận dưới khi có thể khớp, không coi là dấu dương vững.

1. Tung độ lớn nhất có thể đạt được nằm trên bao lồi các đoạn từ (l,t) đến (h,t). Có thể gộp trọng số hai đầu một đoạn thành một điểm trong hộp của cùng đối chứng. Đổi dấu cho cận dưới.
2. Khi bảo đảm khớp, với một cấu hình cố định, tung độ bằng inf theo độ dốc m của max trên các đối chứng của y − m x. Cần giá trị nhỏ nhất trên mọi cấu hình. Hai phép lấy inf đổi thứ tự được. Với độ dốc không âm, chọn mọi góc (h,b). Với độ dốc không dương, chọn (l,b). Lấy giá trị nhỏ hơn rồi đổi dấu cho cận trên. Nếu độ dốc 0 đã tối ưu trên nửa trục, phải giữ nghiệm ấy.
3. Kiểm độc lập hai đầu bằng quy hoạch tuyến tính với dung sai 10⁻⁷. Tự kiểm 18 ca trước xử lý. Đối chiếu điểm và mọi lần bỏ một bản với R25 trên cả hai tập, kể cả khi không có đối chứng cùng PQ. Độ lệch tối đa cho phép là 10⁻⁹. Dời tâm và giữ độ rộng khi lần lượt bỏ một bản chỉ mô tả độ nhạy.

## Hạn chế

Hộp cho phép các tổ hợp không thể xảy ra khi nhiều phương án dùng chung tín hiệu. Mất bảo đảm có thể chỉ cho thấy miền quá rộng. Phân vị chung bao gồm toàn bộ bảng đã khóa ở R25, chưa bao trùm các đề xuất có thể nảy sinh từ một lịch sử phát triển khác. Phương sai nhỏ, số bản ít và phụ thuộc chưa rõ theo nghệ sĩ khiến độ phủ thật chưa biết. Không gọi đây là kiểm định xác nhận, không hạ cổng và không suy tương đương từ việc khoảng chứa 0.

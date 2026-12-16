# R28 · Điều biến có giúp chọn giữa hai mức hiệu chỉnh không?

**Chỉ rise28 được xét.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r28/protocol.json) · [Tiền lệ](../../learn/v38_40_modulation_switch.md) · [Quy tắc](../../scripts/v38/method28.py) · [Ghép số](../../scripts/v38/r28_worker.py) · [Đối chiếu](../../scripts/v38/audit28.py).

## Lý do và câu hỏi có thể bác bỏ

R16 học các mức sạch theo phân vị. Hai đầu ra n100k5 và h100k5 dùng cùng bộ dự báo và cùng tín hiệu gốc. Đưa về trung vị có thể sửa thêm nhiều ô khi nhịp điều biến đã thay đổi. Đưa về khoảng chỉ tác động ngoài khoảng dự báo. Không có lý thuyết đảm bảo thay đổi nhịp liên quan tới hệ nào tốt hơn. Vì vậy đo cả quy tắc đảo dấu và giữ nguyên hai bộ xử lý làm đối chứng.

R08 đã thử dùng thay đổi điều biến để chọn khi nào trả A0. Lần này không trả A0 ở cả hai nhánh. Chỉ dùng dấu của trung vị chênh dB giữa A0 và X theo các dải, với A0 gốc chưa căn thời gian. Khi dương, rise28 trả n100k5. Khi bằng hoặc dưới 0, trả h100k5. reverse28 luôn trả đầu còn lại. Chỉ số này đã có trong [kiểm sáu cột](SELF_REVIEW_SCREEN06.md). Không dùng điểm PQ, nhãn suy hao, bản sạch, tên hoặc mã nguồn bản ghi làm đầu vào. Teacher vẫn có prompt mô tả suy hao. Không gọi toàn chuỗi là không nhãn.

## Phép kiểm nào có thể chống lại cách giải thích thuận lợi?

1. R27 được biết khi thiết kế. Đã biết trường hợp ảnh hưởng mạnh ở R16. Không chọn lại một bản, tìm chiều hoặc quét ngưỡng sau khi chấm. Chỉ dùng mức 0 đã đăng ký. Luật ngược chiều là đối chứng ngay cả khi tốt hơn.
2. Đủ 181 đối chứng gồm 179 hệ qua T, X và reverse28. So riêng với hai đầu ra cố định cùng mạng, với nhóm M1, và với 180 hệ trước khi thêm luật đảo. Không hưởng lại kết luận dương của từng đầu ra khi nó chưa phải đối chứng của chính mình. Giữ mọi đối chứng trượt điểm. Kiểm lại cận dưới, hỗ trợ và toàn bộ cổng. Không thay thứ tự ưu tiên P, R23 có điều kiện và R26.
3. Hai quy tắc bù nhau. Tổng PQ, SSIM và KL của cặp phải bằng tổng trên hai đầu gốc trong từng lượt. Tỷ số sai số thuộc tính cũng có đẳng thức tương ứng ở điểm chính vì mẫu số giống nhau. Điều này không đúng tổng quát với FAD. Phải lấy đúng hàng embedding của mỗi đoạn rồi tính FAD gộp trong từng lượt trước khi lấy hiệu.
4. Quy tắc có thể chỉ sắp xếp lại rủi ro. Đếm số đoạn về từng đầu và số bản dùng cả hai trong bảy phiên bản. Không xem phân nhóm này như bằng chứng nhân quả. Giữ cả 80 bản, bỏ từng bản chỉ để kiểm độ nhạy. Phép chiếu theo R27 hiệu chỉnh riêng cho 362 tọa độ trên bảng ứng viên duy nhất, không làm tiêu chí đề cử.
5. Kiểm riêng trường hợp bằng 0, gần 0, đầu vào không hợp lệ, hoán vị, thay cỡ lô và tính bù. Đối chiếu 179 mốc lịch sử với R25, cả SHA embedding, thứ tự đoạn, tám phần FAD và cùng ma trận mẫu ghép. Tách thất bại kỹ thuật khỏi không đạt khoa học.

## Quyền và ngân sách

Dùng [số đã lưu của R16](../../artifacts/10_extension/v5/post_c3b/r16/receipts.json) và [kho R25](../../artifacts/10_extension/v5/post_c3b/r25/receipt.json). [Bộ đóng gói](../../scripts/v38/stage28.py) chỉ sao chép các hàng số và dữ liệu mảng được phép. Không đưa tên bản, mã đoạn, âm thanh hoặc trọng số lên kho mới. [Điều phối](../../scripts/v38/round28.py) chỉ một CPU riêng tư, không Internet, tối đa một giờ. Xác minh hai kho cùng chủ và không cộng tác viên. Không mở quyền tạm. Không dùng dữ liệu gốc test. Khi không đạt, đóng phép chọn dấu, không đảo hướng. Nếu đạt, kiểm độc lập trước khi có thể xét R3 mới theo thứ tự đã khóa.

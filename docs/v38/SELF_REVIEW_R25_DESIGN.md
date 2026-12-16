# R25 · Phản biện trước phép so với tín hiệu suy hao

**Chỉ kiểm độ nhạy trên Val đã xem.** [Lập luận](../../learn/v38_33_input_control.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r25/protocol.json) · [Đầu vào](../../scripts/v38/r25_inputs.py) · [Tính trên Kaggle](../../scripts/v38/r25_worker.py) · [Kiểm kết quả](../../scripts/v38/audit25.py).

## Vì sao phải so với đầu vào?

Một hệ đủ thực dụng có thể không sửa bản phối ở một số lần gọi. Nếu bỏ khả năng đó khỏi tập đối chứng, ưu thế ở cùng mức PQ có thể bị phóng đại. Kiểm tra một khả năng đơn giản là thêm X vào tập chọn ngẫu nhiên với trọng số không phụ thuộc đoạn. Từng tập đối chứng cũ và từng ứng viên giữ nguyên theo thời điểm đăng ký. Không cho một ứng viên cũ cạnh tranh với chính nó hoặc nhìn thấy các hệ của vòng sau.

## Những kiểm tra có thể bác bỏ phân tích

1. Phải khôi phục 179 điểm vận hành cũ, đúng 37 ứng viên trong 11 nghiên cứu có phép so, số lượt có hỗ trợ, cận dưới và 80 lần bỏ nguồn. Cả 28 cờ qua điểm, 4 cờ qua cận và 0 lần đồng thời là mốc cũ. Biên mới được kiểm thêm bằng cách dựng đường bao trên ở mức điểm. Giữ trường hợp trùng PQ, khác SSIM, hòa điểm, thiếu hỗ trợ và có thêm hỗ trợ trong bộ thử dựng.
2. Khóa theo thứ tự ID Val từ [C3b](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json), thay bằng thứ tự 0 đến 79 trong kho riêng. Kiểm từng bộ bảy phiên bản, đối chiếu SHA của ma trận trọng số, tập thuộc tính và số bản của từng thuộc tính. A0 và đầu vào lấy từ C3b. M0 lấy từ panel0 PCM24. Đối chiếu X với tổng hợp C3b và A0, M0 với R20. Kiểm lại FAD trên embedding gộp trước khi lấy hiệu theo lượt.
3. Có thể mất một kết quả dương hoặc có thêm hỗ trợ. Báo cả hai chiều và tách trường hợp PQ đích nằm ngoài khoảng cũ. Phân vị trên giao không đại diện cho các lượt trước đây không xác định. Chỉ kiểm giả thuyết mất ít nhất một trong bốn cận dương. Không dùng một cận mới để đề cử.
4. X là mốc đã chạm. Không tăng số biến thể, không thay thế đối chứng học khác họ, R21, R3 hoặc phản biện thật. Dù kết quả thuận lợi, phép so ngẫu nhiên ở mức kỳ vọng không cấp cho hệ triển khai khả năng quan sát PQ tham chiếu. Không diễn giải thành kết quả nghe.

## Phạm vi thực hiện

Một CPU riêng tối đa một giờ. [Điều phối](../../scripts/v38/round25.py) phải đối chiếu nhánh từ xa, kho riêng cùng chủ, không cộng tác viên và đúng danh mục 29 tệp số cộng bản kê. Giá trị băm bản kê gắn với mã đã đăng ký. Mỗi tệp phải khớp trên worker trước khi phân tích. Không có âm thanh, checkpoint, tên bản hoặc thông tin xác thực trong gói. Không cấp READER. Chỉ lưu trong Git số liệu tổng hợp, định danh chính sách, chỉ số thứ tự bản thu và biên nhận cần thiết.

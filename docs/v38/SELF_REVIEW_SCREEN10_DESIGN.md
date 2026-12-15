# Kiểm trước khi tái lập phép so từ bảng ẩn danh

**Đây là kiểm toán số đã ghi, không chạy thêm mô hình.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen10/protocol.json) · [đầu vào](../../scripts/v38/screen10_inputs.py) · [hàm dành cho người kiểm tra](../../scripts/v38/replay_points.py) · [trường hợp sai](../../scripts/v38/screen10_worker.py).

## Ai có thể kiểm được điều gì?

Bản thảo ở 3d841ad có chín vòng hoàn tất có ứng viên, từ U đến C. Người đọc có thể đối chiếu lại cổng điểm của từng hệ nếu có cả tỷ số theo thuộc tính. Do đó bổ sung vào gói kiểm riêng các tỷ số tổng hợp, cỡ nhóm, vai trò mỗi cánh và ngưỡng từ từng giao thức. Không đưa mã tài khoản, bản thu, tệp âm thanh, trường nhãn theo đoạn, đường dẫn riêng hoặc trọng số vào gói. Không sửa bản thảo hoặc gói ZIP trước đó.

Bộ gộp gốc duyệt mọi cặp. Mã kiểm dùng các phân số từ chuỗi số thập phân trong bảng. Trước hết chọn giá trị SSIM cao nhất tại từng PQ, sau đó dựng đường bao lõm trên bằng cách loại bỏ điểm làm độ dốc tăng hoặc không đổi. Tại PQ của ứng viên, đường thẳng đi qua đoạn biên phải nằm trên mọi điểm đối chứng. Bất cứ hỗn hợp nào tại PQ này cũng không vượt được đường đó. Thay tỷ trọng trong bảng vào cặp đã báo phải thu được PQ mục tiêu và chạm biên trong sai số 10⁻¹⁰. Cách chứng minh này còn áp dụng khi nhiều cặp hòa nhau. Điểm ngoài miền không có kết quả nội suy.

## Những lỗi cần phát hiện

- Dịch vai trò, ghi đè tên cánh, thay một đầu mút bằng ứng viên, đặt tỷ trọng ngoài miền, sai chênh SSIM, đảo kết luận cổng điểm hoặc thiếu một tỷ số. Mỗi trường hợp sửa CSV có mã băm mới để kiểm tra lỗi nội dung độc lập với kiểm chữ ký.
- Phải bảo toàn 35 ứng viên đã phân tích, 28 qua điểm, ba qua cận điều chỉnh và không có ứng viên đồng thời qua cả hai. Không thay biên khi có cánh sai một thuộc tính. Kiểm riêng trường hợp không có đối chứng, PQ trùng, một vị trí PQ duy nhất và điểm bị trội.
- Kết quả chỉ chứng thực tính tự nhất quán của các bảng. Mã dùng lại số lượt có miền và cận dưới đã ghi. Không xác nhận riêng phép lấy mẫu, CLAP, dữ liệu gốc hay sự hữu ích với người nghe. Không gọi đây là xác nhận độc lập R3.

Chỉ tạo [gói kiểm](../../scripts/v38/replay_bundle.py) sau khi kết quả Kaggle đạt và đã kiểm đầy đủ biên nhận. Một phiên CPU riêng tư, không nguồn gắn thêm hoặc quyền tạm, không sửa ngưỡng. Không phát hành.

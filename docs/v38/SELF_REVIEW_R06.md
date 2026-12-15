# R06 · Phản biện tách biệt trước kết luận

**Không chấp nhận tuyên bố phương pháp tốt hơn tại cùng PQ.** Rà soát riêng của tác vụ chính theo [các trục ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/), không phải phản biện bên ngoài hay điểm của bản thảo cuối.

1. **Tính mới.** Chọn một trong các bản ghi đã có không làm xuất hiện decoder mới. Tín hiệu quan trọng là hai câu hỏi về ngưỡng và đối chứng cho kết quả khác nhau. Một nghiên cứu chỉ ghép hai luật cũ chưa đủ mới.
2. **Đối chứng phản bác.** t35k0, chỉ đổi ngưỡng, đã qua gate. Bright của nó đổi kết luận sau 8 phép bỏ nguồn. Cả sáu luật ghép giữ được gate khi bỏ từng nguồn, nhưng điều này chưa được đăng ký làm tiêu chí thay thế.
3. **Độ chặt của so khớp.** Biên gồm cả đối chứng có thể trượt guard. t65k5 được so với hỗn hợp k05 và t65k0, cả hai đầu mút đều vi phạm ít nhất một guard. Đây là chuẩn khó về SSIM và PQ, không chứng minh hỗn hợp ngẫu nhiên đó triển khai được. Không loại hai đầu mút khỏi r06 sau khi xem số.
4. **Bất định.** Tất cả cận dưới hiệu chỉnh so biên đầy đủ đều âm. t35k5 có 9.859 lượt có giao. Thay các lượt ngoài miền bằng −2 theo giao thức làm cận dưới của nó bằng −2. Đó là quy ước bảo thủ, không phải mức giảm SSIM quan sát. KTC có điều kiện không thay thế cận quyết định. Không gọi kết quả âm là bằng chứng tương đương.
5. **Tái lập.** Thứ tự nguồn và tám mã trọng số khớp nhau. Đã kiểm 17 hệ, 15 thuộc tính mỗi hệ, số lần lấy mẫu, dấu các hiệu, kiểm soát kết quả không thể nội suy và không cho phép thay cờ chọn. Tám ca metadata sai bị từ chối khi thay thử trên bản sao trong bộ nhớ. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r06/receipts.json). Chưa chạy lại độc lập từ máy khác.
6. **Giới hạn.** Điểm hệ mới là phép ghép chính xác trên đầu ra có sẵn, không phải lần đo lại audio. Đánh giá của người nghe chưa biết. Chỉ một seed đã khóa. Không có xác nhận mới, không dùng lại MAESTRO. Không có lý do mở R3 cho r06.

**Hướng sửa.** Muốn có đóng góp thuật toán, cần tín hiệu chọn đoạn độc lập với điểm đầu ra, kiểm thêm cổng một biến mạnh hơn và so với toàn bộ đồ thị r06. Muốn có đóng góp đo lường, phải tái lập hiện tượng đổi kết luận trên bộ chưa xem với câu hỏi khóa trước.

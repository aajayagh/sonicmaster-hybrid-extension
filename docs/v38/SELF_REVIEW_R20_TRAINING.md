# Kiểm phần học R20

**Đủ ba bộ tham số để kết xuất.** Chưa đánh giá chất lượng. [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r20/protocol.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/r20/training.json) · [kiểm độc lập với phần chấm](../../scripts/v38/training20.py).

Mã trên origin trước khi học là db98b4ba354bab2a52057561e144779a031404b3. Đã đối chiếu file đầu vào của từng gói với phiên bản Git, job và tệp trả về. Mỗi bộ có 26.257 tham số. Mỗi lần học đọc 2.940 đoạn từ 420 bản thu, kiểm tách khỏi 80 bản thu đánh giá theo ID và dùng 2.100 bước với seed 42. Dãy hoán vị huấn luyện khớp. Cả ba bộ trọng số cuối có SHA khác nhau. Không đổi tham số hoặc chọn theo đường học.

| Đầu vào của bộ dự báo | Vai trò | Giây GPU | Lệch cực đại của tổng xác suất lúc khởi tạo | SHA-256 |
|---|---|---:|---:|---|
| X và S | fitpair | 427,347632 | 1,192093 × 10⁻⁷ | 3a3d865dc3538d3e6e30cc1ef1123fc9a7e7b9223da1cbe13a82dc610526361c |
| X hai lần | fitinput | 435,568284 | 2,384186 × 10⁻⁷ | 11ab53801c99dcda4f8aa094272e15e6a4c3d854ee3a749eba7eb3b39cea58d4 |
| S hai lần | fitteacher | 487,807638 | 2,384186 × 10⁻⁷ | 648bbb6c99963a0df9b78f501ef491b817b599e9363ce58df59e42a2814abd2d |

**Chất lượng kiểm chứng đến đâu?** Điều kiện khởi tạo và nạp lại chính xác chỉ kiểm được mạng và tuần tự hóa. Mục tiêu trên train giảm ở cả ba vai trò. Chưa đo tính bảo toàn trên đầu ra mới, các điều kiện tuyệt đối và phép so ở cùng PQ. Đánh giá mức đóng góp của phép chiếu cần đối chiếu cùng mạng với free20. Đánh giá vai trò học cần mean20. Không dùng loss để xếp hạng.

**Xử lý quyền.** Tổng thời gian worker là 1.350,723553 giây GPU. [Kiểm quyền](ACCESS.jsonl) ghi nhận hai lượt đọc bị từ chối 403 sau thu hồi. Đã kiểm số cộng tác viên còn lại bằng 0. Các gói kết xuất CPU nằm trong kho riêng, chưa gắn quyền đọc embedding. Không tạo thêm quyền đọc dữ liệu học.

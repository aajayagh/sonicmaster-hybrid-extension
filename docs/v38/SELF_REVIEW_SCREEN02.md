# Rà soát độc lập công cụ sàng lọc screen02

**Phép kiểm kỹ thuật đạt trong phạm vi đã đăng ký. Chưa chứng minh độc lập của một cohort bên ngoài.**

Đọc lại mã gói và JSON sau khi thu. Soát riêng từng hàng bảng, quyết định, SHA gói, biên nhận và các tập mã truy vấn, không đọc tín hiệu hoặc tải dữ liệu mới. Có 120 ID từ phần dùng để huấn luyện trong 420 nguồn phát triển. Không trùng 80 ID truy vấn của screen01, nhưng cả 120 đều từng nằm trong ngân hàng tham chiếu 500 ID. Không coi đây là xác nhận ngoài mẫu của V5.

[Đăng ký](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen02/protocol.json) · [Kết quả](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen02/result.json) · [Toàn bộ so sánh](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen02/summary.csv) · [Biên nhận](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen02/receipt.json)

| Phép thử | Grid78 | Hợp 40 | Lưới dày ở giữa | Lưới dày nhiều vị trí | Chênh tỷ lệ với Grid78 [KTC 95%] |
|---|---:|---:|---:|---:|---:|
| Sao nguyên | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Chỉ dời thời gian | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Nhanh hơn giữa hai nút | 12 | 93 | 120 | 120 | 0,9000 [0,8417 … 0,9500] |
| Chậm hơn giữa hai nút | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Ba giây đầu | 0 | 2 | 2 | 120 | 1,0000 [1,0000 … 1,0000] |
| Ba giây giữa | 0 | 120 | 120 | 120 | 1,0000 [1,0000 … 1,0000] |
| Ba giây cuối | 0 | 2 | 2 | 120 | 1,0000 [1,0000 … 1,0000] |
| Tổ hợp biến đổi | 0 | 71 | 120 | 120 | 1,0000 [1,0000 … 1,0000] |
| Im lặng | 0 | 0 | 0 | 0 | 0,0000 [0,0000 … 0,0000] |

1. Cả tám ca đã đăng ký đều trúng đúng 120/120. Mọi mẫu bỏ từng nguồn giữ tỷ lệ 1. Dữ liệu im lặng không có cờ. Mỗi truy vấn so thêm 499 mã khác, không có cờ khác ID. Đơn vị quan sát là nguồn truy vấn. Không nhân số nguồn với số ca hoặc số mã đem đối chiếu.
2. Kết quả ở cột giữa cho thấy hai cơ chế khác nhau. Khi tăng tốc độ giữa hai nút, 12/120 tăng lên 93/120 rồi 120/120 khi tìm dày ở cửa sổ giữa. Với ba giây đầu hoặc cuối, tìm dày tại giữa vẫn chỉ đạt 2/120. Thêm vị trí đầu và cuối đưa số trúng lên 120/120. Đây là phép hợp các lượt tra cứu có thể làm tăng số cờ và chi phí với kho lớn hơn. Không kết luận việc làm dày luôn cần thiết. Ngay ở phép giảm tốc độ, mốc cũ cũng trúng đủ 120.
3. Từng ca có cận Clopper–Pearson một phía 0,9753 ở tỷ lệ trúng và 0,0247 ở tỷ lệ có cờ khác mã, giả sử các nguồn độc lập. Không diễn giải như khoảng đồng thời hay suy rộng cho mọi nghệ sĩ. KTC bootstrap có thể suy biến. Cả tám phép lặp trên cùng nguồn, có chung bộ đối chiếu.
4. Điểm nhỏ nhất ở ca kết hợp là 0,8075 với ngưỡng 0,8. Suy hao mạnh hơn, đoạn trùng ở vị trí khác, đổi riêng cao độ, remix hoặc nguồn ngoài cửa sổ gốc có thể bị bỏ sót. Không đổi ngưỡng. Không dùng kết quả âm tính để bỏ qua kiểm metadata, quyền hoặc phạm vi thu âm.
5. Đóng việc dò mật độ lưới trên tập phát triển. Chỉ xem xét bộ lọc này như một phần của phương án sàng lọc đã khóa trong giao thức R3 tương lai. Không thay quyết định chọn cấu hình hay bổ sung điểm phục hồi.

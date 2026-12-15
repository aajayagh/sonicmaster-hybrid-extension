# Phiên Kaggle V38

Đọc metadata để đối soát không mở dữ liệu. Tại R0 chưa gửi phiên V38. Mỗi lượt gửi phải ghi tài khoản, tên phiên, quota API, số phiên GPU và CPU kể cả hàng đợi, SHA-256, thời gian và chi phí sau hoàn thành.

## R0 · 2026-12-15T10:32:44+07:00 đến 2026-12-15T10:37:44+07:00

[Chụp metadata của 17 tài khoản](pool_r0.csv). Đọc danh sách đang sở hữu qua API, truy vấn trạng thái và quota. Với bản kết thúc đã lưu trước 14/12, chỉ dùng lại trạng thái khi định danh, phiên bản và mốc chạy vẫn giống danh sách mới. Không phát sinh tính toán nghiên cứu hoặc cấp quyền. Không thấy phiên hoạt động trong phần đọc được. Bốn tài khoản đối soát đủ gồm maitvng, hoangan269, doanemily và nthkhanh. Phần còn lại có yêu cầu trả 404 hoặc 429, cột unknown giữ nguyên, không tính là đang trống. Các bản ghi không rõ đều trả trường phiên bản 0. Không suy diễn phiên đã hoàn tất từ trường này. Tài khoản aajayagh chỉ được đọc.

- 2026-12-15T11:08:25+07:00 hoangan269/sc203-v38-r06-part1-r1 · CPU · 0 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 bd33402c65d772afc4492f176ecfe709053b4cf01d87f82e0efa5fe1a551f1f7.

- 2026-12-15T11:08:48+07:00 doanemily/sc203-v38-r06-part2-r1 · CPU · 0 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 a91fcad7ac65711f1b30c94e8e49fa4f81c4eba773bcf0800316ced7d9aeab51.

- 2026-12-15T11:08:54+07:00 nthkhanh/sc203-v38-r06-part3-r1 · CPU · 0 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 e03d0e1a74f8a16e3aabe69a05b675b8f27d5585c0c4d32cda3234177524e2b8.

- 2026-12-15T11:09:04+07:00 maitvng/sc203-v38-r06-part0-r1 · CPU · 0 CPU và 2 GPU hoạt động, gồm hàng đợi. Quota API còn -5.57714 giờ GPU. SHA-256 ea15102b125a0fe2d2b6cffc60450d3b22c7045adeb7168c0b5420b6be6e8c32.

- 2026-12-15T11:09:27+07:00 hoangan269/sc203-v38-r06-part5-r1 · CPU · 1 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 75c088de3bf482938c1d964351e84a6deb99a42ccb6834c584e4f4d73fbea48b.

- 2026-12-15T11:09:34+07:00 doanemily/sc203-v38-r06-part6-r1 · CPU · 1 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 a25940e15f242b0a6841dea9bbf59edf658c1817636fb179689a8d560f24f4cc.

- 2026-12-15T11:09:41+07:00 nthkhanh/sc203-v38-r06-part7-r1 · CPU · 1 CPU và 0 GPU hoạt động, gồm hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 a0c4a4299cb9cf62f7984cfcbdd42c9e663cf9c536ff64c50abd7c360e47785c.

- 2026-12-15T11:10:15+07:00 maitvng/sc203-v38-r06-part4-r1 · CPU · 1 CPU và 1 GPU hoạt động, gồm hàng đợi. Quota API còn 5.91935 giờ GPU. SHA-256 850de2a266bb51ed9ade934ef2b7c568852b3caf0afb7fe3bbbded53ff5456f0.

- 2026-12-15T11:15:19+07:00 maitvng/sc203-v38-r06-summary-r1 · CPU · 0 CPU và 2 GPU hoạt động, gồm hàng đợi. Quota API còn -6.17328 giờ GPU. SHA-256 27f41674c58f283470656d1156388192cfa39a05bf3a7ebfa08f4e3f09add44e.

## Đã khép R06

[Chín biên nhận](../../artifacts/10_extension/v5/post_c3b/r06/receipts.json) ghi thời gian từng phiên CPU, tệp nguồn và SHA kernel. Tổng đồng hồ bên trong worker 337,17 giây, không GPU. [Sổ quyền](ACCESS.jsonl) đủ ba kiểm tra sau thu hồi. Các phiên SC203 khác không tính vào chi phí V38.

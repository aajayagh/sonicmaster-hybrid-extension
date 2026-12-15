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

- 2026-12-15T11:45:19+07:00 maitvng/sc203-v38-r07-capture0-r1 · CPU · 1 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.06913 giờ GPU. SHA-256 fd6c3eb04dce6196d2fc082bdb2696f552f77a2c513356c828e0c89f6394bd65.

- 2026-12-15T11:45:40+07:00 maitvng/sc203-v38-r07-capture1-r1 · CPU · 2 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.07476 giờ GPU. SHA-256 c7b09034608d8e90c2f8d232b09c9c9291930d710cb79051d7d973133579b600.

- 2026-12-15T11:46:06+07:00 maitvng/sc203-v38-r07-capture2-r1 · CPU · 3 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.08191 giờ GPU. SHA-256 96a90b032770f6a3d8b91f1c16b3975fcb573f924e1b795df05ff861c7a6fe4c.

- 2026-12-15T11:46:28+07:00 maitvng/sc203-v38-r07-capture3-r1 · CPU · 4 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.08812 giờ GPU. SHA-256 ec7d507a5ada0b01e1ddb8ba9705a4c349c7c4ad9d6b22eaafe053468ad80e73.

- 2026-12-15T11:51:33+07:00 hoangan269/sc203-v38-r07-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 602ce2c864211065972bfadc89fa77ba321c9dcbb52f6ae8758dcbfcb240faf3.

- 2026-12-15T11:51:42+07:00 doanemily/sc203-v38-r07-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 90ee7d999ad684d2b3bba0bfc3eddc62392d43d430f7cd4484a9f609d7e7857e.

- 2026-12-15T11:51:48+07:00 nthkhanh/sc203-v38-r07-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 39b5581eaeed53be7627b8421138f58aa1e7eafeab444fe0b1ede5b1d06cd9ca.

- 2026-12-15T11:51:56+07:00 hoangan269/sc203-v38-r07-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 10c78b51b0b6ce1d68e3c6c92ff92e2663c2f05e62f6638c1a32efe772947582.

- 2026-12-15T11:52:05+07:00 doanemily/sc203-v38-r07-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 f64776b808bb65b7ccaa0afed58e00c2ee73c64fd2bf82ecaf4ef304d0bdf831.

- 2026-12-15T11:52:15+07:00 nthkhanh/sc203-v38-r07-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 2180d88ea93a3f349fa4778b311a76855c7d319c9fd359d869274680e0d3ae06.

- 2026-12-15T11:52:34+07:00 maitvng/sc203-v38-r07-part0-r1 · CPU · 1 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.18970 giờ GPU. SHA-256 230c5c9899667b5a459b1604a247ea2b88f3cac22654c4cba8ce09b2df6befef.

- 2026-12-15T11:53:03+07:00 maitvng/sc203-v38-r07-part4-r1 · CPU · 2 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.19776 giờ GPU. SHA-256 025c94137cd2c99370112ab08dc8f54f076a5db7219bd2564e918d14eb1be949.

- 2026-12-15T11:57:31+07:00 maitvng/sc203-v38-r07-summary-r1 · CPU · 1 CPU và 2 GPU kể cả hàng đợi. Quota API còn -7.27208 giờ GPU. SHA-256 57253cc08c14fa8abf2f0fc74d52f2d1209efe0ee54e33906ec25451214b62db.

## Đã khép R07

[13 biên nhận](../../artifacts/10_extension/v5/post_c3b/r07/receipts.json) có 4 lượt cấu trúc trên chủ gốc, 8 phần FAD chia đều 4 tài khoản, 1 lượt gộp. Tổng đồng hồ trong worker 1.516,56 giây, 0 GPU. Không tính hàng đợi, khởi tạo và tải. [Sổ quyền](ACCESS.jsonl) ghi 3 lượt READER tạm đã thu hồi với 403. Đã kiểm lại SHA của 13 bản kernel v1 riêng tư, không có phiên cần gửi lại.

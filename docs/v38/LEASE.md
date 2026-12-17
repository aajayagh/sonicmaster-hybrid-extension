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

- 2026-12-15T12:10:03+07:00 maitvng/sc203-v38-r08-capture0-r1 · CPU · 2 CPU và 1 GPU kể cả hàng đợi. Quota API còn 4.13373 giờ GPU. SHA-256 850f547bb32ae5866e12f75a92db8d1da79af03b4397f702656e31024b03ca88.

- 2026-12-15T12:10:33+07:00 maitvng/sc203-v38-r08-capture1-r1 · CPU · 3 CPU và 1 GPU kể cả hàng đợi. Quota API còn 4.12544 giờ GPU. SHA-256 50e12b5e080409c663868a2f49b91099abb4a0355d2114cebfdedccd39664bd0.

- 2026-12-15T12:11:02+07:00 maitvng/sc203-v38-r08-capture2-r1 · CPU · 4 CPU và 1 GPU kể cả hàng đợi. Quota API còn 4.11747 giờ GPU. SHA-256 df27923e482e1ac5775ed19fe37335ca1f8d45ce067b7edad17f1062566b74cd.

- 2026-12-15T12:12:58+07:00 maitvng/sc203-v38-r08-capture3-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 7a3486f2a120a56fcf5bf0372486b7f5e67bb5be7ae6d7b4e1b4283acfdb3703.

- 2026-12-15T12:14:54+07:00 · Ghi nhận lần gửi capture3 lúc 12:12:58 trả HTTP 429, không có xác nhận. Hai danh sách của chủ gốc không có slug này, kiểm trạng thái và metadata riêng đều trả 403. Job mới trên tài khoản là của V51. Giữ nguyên intent đầu. Chỉ thử lại đúng gói và SHA sau khi kiểm API lại, ghi riêng một biên nhận.

- 2026-12-15T12:15:16+07:00 maitvng/sc203-v38-r08-capture3-r1 · đối soát sau HTTP 429 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 7a3486f2a120a56fcf5bf0372486b7f5e67bb5be7ae6d7b4e1b4283acfdb3703.

- 2026-12-15T12:19:50+07:00 hoangan269/sc203-v38-r08-capture3-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 7a3486f2a120a56fcf5bf0372486b7f5e67bb5be7ae6d7b4e1b4283acfdb3703.

- 2026-12-15T12:23:22+07:00 hoangan269/sc203-v38-r08-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 6c059d40ed9070bd68aad0895b4b82ce457d3e416cfc08208399f746663c16e2.

- 2026-12-15T12:23:33+07:00 doanemily/sc203-v38-r08-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 e0a201b873079e3161cc146540d8b9cf514346a3cd21eb58be71b17701d7201e.

- 2026-12-15T12:23:41+07:00 nthkhanh/sc203-v38-r08-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 2c4ee1b001c5e2e93851ff696d69417b8000595dfb08b34d810a57b13dfca4d5.

- 2026-12-15T12:23:54+07:00 hoangan269/sc203-v38-r08-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 8497636dd103e20759095d7713e0578d2ff08d15f13bdce296442b0c1557145e.

- 2026-12-15T12:24:05+07:00 doanemily/sc203-v38-r08-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 79c465cbf71dad0717bad54a85f338b775557f336c784334053c23a67ded3c58.

- 2026-12-15T12:24:14+07:00 nthkhanh/sc203-v38-r08-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 d8d5f75252f0a737a022c5237671992e0badaa37537b864058aca45b060feb30.

- 2026-12-15T12:24:24+07:00 doanemily/sc203-v38-r08-part0-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 a32a8f89b3b7bf15cbb0413015985577a76787ac954a9802a5d07304c30f346e.

- 2026-12-15T12:24:34+07:00 nthkhanh/sc203-v38-r08-part4-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 6987ff26d80b620ba41e3af84870ac54be746773e908e660848ef905d27be105.

- 2026-12-15T12:34:37+07:00 maitvng/sc203-v38-r08-summary-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 66743734d2a478332703029e1ffd1a01853c8856006fcac13457c5895c2c6724.

## Đã khép R08

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r08/receipts.json) có 13 phiên CPU chạy thực sự, 760,81 giây đồng hồ trong worker, 0 GPU. Hai ý định capture3-r1 được API từ chối với HTTP 429, không có phiên từ xa hay kết quả. Capture3-r2 giữ nguyên SHA. Phân bổ ba phần chưa khởi chạy theo mục infra. Bốn phần đầu vào và tám phần FAD không trùng. Một reducer trên chủ gốc. [Quyền tạm](ACCESS.jsonl) gồm 1 quyền Val và 3 quyền embedding, đã thu toàn bộ và kiểm 403. Không đếm queue, setup, tải, phiên V51 hoặc mục bị từ chối vào thời gian worker.

- 2026-12-15T12:47:37+07:00 maitvng/sc203-v38-r09-bounds-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 4772c857c08b85f6b998c0faa38073c951ffd35486c2f952dd485099e7d12681.

## Đã khép R09

[Một biên nhận CPU](../../artifacts/10_extension/v5/post_c3b/r09/receipts.json). Đã kiểm SHA trên API của bản riêng tư v1 và mã chạy tại 06f797b. Chi phí 53,21 giây đồng hồ trong worker, không có quyền đọc mới. Không gửi lại.

- 2026-12-15T13:10:26+07:00 maitvng/sc203-v38-r10-fit-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 00f97e21af5ecbb8acfeedc45f1db02f63651a23d6ccf676e0229222ead276b6.

- 2026-12-15T13:12:26+07:00 hoangan269/sc203-v38-r10-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 ac262265208e876db6d2e0f3e14a2316b05438fd7d4bae801affb347950eab61.

- 2026-12-15T13:12:37+07:00 doanemily/sc203-v38-r10-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 002007e7f279d0747d13a8beb05882e41cba5438debf610141968f7ee6c8f7ba.

- 2026-12-15T13:12:48+07:00 nthkhanh/sc203-v38-r10-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 93acf5841a109546baf35d759d3acc31dc9bd6cccc0c96ea8737161755d44535.

- 2026-12-15T13:13:04+07:00 hoangan269/sc203-v38-r10-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 8cf725ea89390220826e73d69b9a6a1466c9b6ae0df37e06048d42e65e5256e4.

- 2026-12-15T13:13:14+07:00 doanemily/sc203-v38-r10-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 01684a65dd5c977e56594483c44f2315c2cad13337b2c56904c1174465358788.

- 2026-12-15T13:13:26+07:00 nthkhanh/sc203-v38-r10-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 99675825198dbedc1545aa8769156057b5ba646481943dc546cfca1d7c896d38.

- 2026-12-15T13:13:37+07:00 doanemily/sc203-v38-r10-part0-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 58208e8276800ced2685cc7ee712632d26e741eb22b0514a83b69ae8df5ebf2b.

- 2026-12-15T13:13:47+07:00 nthkhanh/sc203-v38-r10-part4-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 1c54abec7fe95bcff44eb88888141094a961ab11507d28f8f15f23af7836416e.

- 2026-12-15T13:17:20+07:00 maitvng/sc203-v38-r10-summary-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 fe2c615bb550745686a54ed2e5ded763d5dfca6f5bb199d81dbb8e4019bcca38.

## Đã khép R10

[Mười biên nhận](../../artifacts/10_extension/v5/post_c3b/r10/receipts.json) gồm fit và tổng hợp trên maitvng cùng tám phần FAD trên ba tài khoản còn lại. Tổng thời gian trong worker 522,55 giây CPU, không GPU. Ba quyền đọc embedding đã đóng và có 403. Không có yêu cầu gửi lại hoặc quyền cần thu. Mọi tệp mô hình và mặt nạ lưu riêng.

- 2026-12-15T13:39:41+07:00 maitvng/sc203-v38-r11-down-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 17212c773c953d2950481430bac4516816013c172a5a76ee27c284cc11f4e748.

- 2026-12-15T13:40:08+07:00 maitvng/sc203-v38-r11-broad-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 e1c6285a54f8e60e5fa06122a663bdda84048b798d32b9053d3c5707e0bb0bc9.

- 2026-12-15T13:40:36+07:00 maitvng/sc203-v38-r11-symmetric-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 4.17304 giờ GPU. SHA-256 1990a366db2a09a5079936518f07312214c35ce560a175b66cc73ad3b284bd75.

## Đối soát bốn hồ sơ dự phòng

[Biên nhận rút gọn](pool_recheck.csv). Danh sách và quota từ API ngày 15/12 trong khoảng 14:53–14:54 VN. Kiểm lại mọi phiên chưa rõ và mọi dòng thay đổi. Chỉ dùng lại kết quả đã kết thúc của các phiên cũ khi định danh, phiên bản và mốc cuối vẫn khớp. Các hồ sơ gianghuongtruong, hngnguynqucc, vyonle không có phiên hoạt động tại lúc kiểm, mỗi hồ sơ báo 30 giờ GPU khả dụng. Riêng khanhvyk còn hai 404. Chưa gửi phiên hoặc cấp quyền qua bốn hồ sơ này. Không sửa phân công R11. Kiểm mới lại trạng thái và quota trước khi phân công bất kỳ công việc mới nào.

- 2026-12-15T14:59:25+07:00 hoangan269/sc203-v38-r11-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 1aebf3ee2876da93045ec5171ca1193decbf1a070271e965035ecb7319821d11.

- 2026-12-15T14:59:39+07:00 doanemily/sc203-v38-r11-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 d0576b287cb1dda1444b0228aaff29a6d2da078fb4964e26b144ce8d6bfaf997.

- 2026-12-15T14:59:50+07:00 nthkhanh/sc203-v38-r11-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 f927c1ae4990c2ad38cefe71c54967e656272eb3c365b0ea0eb1a6343af5d808.

- 2026-12-15T15:00:05+07:00 hoangan269/sc203-v38-r11-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 e239e81afb35304a254486486d9f5bc958b901944b9350e1943a90371dcca6dc.

- 2026-12-15T15:00:19+07:00 doanemily/sc203-v38-r11-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 995bfb566e86ec851ef924b992e42690faceeb589c432d319bb3250fa2c4519d.

- 2026-12-15T15:00:34+07:00 nthkhanh/sc203-v38-r11-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 68f6955b5dff655759afb4c9ca19af26c6b05336cbdf82633531f9249265fa2d.

- 2026-12-15T15:00:50+07:00 doanemily/sc203-v38-r11-part0-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 d8d8bced7604d66ad5b8eccdf67983c3be0167ae0c40915f7a1aba92f5fdcc68.

- 2026-12-15T15:01:04+07:00 nthkhanh/sc203-v38-r11-part4-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 fc1f7f17b1d35087e81876bcb321ff16682b5d8f466ef4a3d57f2dde644f2d08.

- 2026-12-15T15:04:34+07:00 maitvng/sc203-v38-r11-summary-r1 · CPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 4.01280 giờ GPU. SHA-256 da629c3b3e6c9493a64716adaa786a4e79bacd76de26c89b1a75f4a5233e3830.

## Đã khép R11

[12 biên nhận](../../artifacts/10_extension/v5/post_c3b/r11/receipts.json) · Ba phiên tạo sóng và một bộ gộp trên chủ gốc. Tám phần FAD trên ba hồ sơ đúng đăng ký. Tổng 13978,826740 giây đồng hồ trong worker, không GPU. Không tính xếp hàng, khởi động máy hay tải gói. [Bằng chứng cấp và đóng quyền](ACCESS.jsonl) có đủ ba lần xác nhận 403. Không còn quyền cần thu ở R11.

- 2026-12-15T15:26:07+07:00 maitvng/sc203-v38-r12-joint-r1 · CPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.65355 giờ GPU. SHA-256 2215443fa95dc13ad56924d631da3c928cf24c1a710a6079291e884a6d455e3b.

- 2026-12-15T15:26:37+07:00 maitvng/sc203-v38-r12-uncertain-r1 · CPU · 1 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.64524 giờ GPU. SHA-256 7d7cebdfae538d75ef8c4d49bd335c53c5335e9efffe346582a55cb3bf896bc5.

- 2026-12-15T15:27:06+07:00 maitvng/sc203-v38-r12-oriented-r1 · CPU · 2 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.63696 giờ GPU. SHA-256 f1485038dd8ad6e58a6e416aa2f40423e19c5e9f3c71ae4b54d279399ba62ac2.

- 2026-12-15T15:29:16+07:00 maitvng/sc203-v38-r12-uniform-r1 · CPU · 3 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.60105 giờ GPU. SHA-256 3d61cc42526a0281fd1f02038d768ec8a0a3f018f6b776c0529b561c62ea92a0.

- 2026-12-15T15:40:11+07:00 maitvng/sc203-v38-screen01-r1 · CPU · 4 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.41886 giờ GPU. SHA-256 1b99b781727bc8107f5573624120ff2a45c22b7a303701a36f3eaae22aeafa06.

## Đã thu screen01

Một phiên trên chủ gốc, 108.90 giây CPU trong worker, không GPU, không quyền mới. Đã kiểm bản riêng v1, SHA và biên nhận [screen01](../../artifacts/10_extension/v5/post_c3b/screen01/receipt.json). Giữ cả hai phép thử ngoài điều kiện chính có tỷ lệ trúng thấp.

- 2026-12-15T16:13:59+07:00 maitvng/sc203-v38-screen02-r1 · CPU · 4 CPU và 1 GPU kể cả hàng đợi. Quota API còn 3.07049 giờ GPU. SHA-256 e5d17c00af9dc0847b642cae104748b25d15947a4194518fc7b40e07a5f3bcac.

## Đã thu screen02

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen02/receipt.json) · 1 phiên CPU riêng tư tại chủ gốc, 482,4213 giây trong worker. 0 GPU, không cấp quyền hoặc đưa dữ liệu ra ngoài. Đã kiểm đủ 36 hàng trong bảng. Không gửi lại.

- 2026-12-15T17:26:22+07:00 maitvng/sc203-v38-r12-parity-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 2.86983 giờ GPU. SHA-256 dc2b2f2aeff39f3cf81f0017b15e54216d4d0e9d02998c47830bd09850af181a.

- 2026-12-15T17:32:48+07:00 maitvng/sc203-v38-r12-parity-r2 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 2.86983 giờ GPU. SHA-256 dc2b2f2aeff39f3cf81f0017b15e54216d4d0e9d02998c47830bd09850af181a.

- 2026-12-15T17:37:10+07:00 maitvng/sc203-v38-r12-parity-r3 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 2.86983 giờ GPU. SHA-256 dc2b2f2aeff39f3cf81f0017b15e54216d4d0e9d02998c47830bd09850af181a.

## Đã kết thúc phần kỹ thuật R12

[Bốn phiên gốc và ba lần sửa](../../artifacts/10_extension/v5/post_c3b/r12/parity.json) dùng tổng cộng 21.495,3174 giây tính theo đồng hồ worker CPU, không tính khởi động hoặc xếp hàng. Ba lượt sửa lần lượt 141,7225, 155,2025 và 176,6235 giây. Cả ba scored=0. Không dùng GPU. Không cấp quyền, chưa đưa embedding lên, không có phiên FAD hay gộp kết quả. Không gửi lại.

- 2026-12-15T17:56:34+07:00 maitvng/sc203-v38-r13-fold0-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 2.86983 giờ GPU. SHA-256 305ad347dfc63b2cfac99ef02e4672b4ff8f4d4bf05c8e51589e718b7712d3fc.

- 2026-12-15T17:57:01+07:00 doanemily/sc203-v38-r13-fold2-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 055fdc4fc0dee37c3dd27950aa250d40d959135f53c26e6abaf70929ce2a22c7.

- 2026-12-15T17:57:17+07:00 doanemily/sc203-v38-r13-fold3-r1 · GPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 25.81645 giờ GPU. SHA-256 fdd7b8e9501f04b55649bf4d7181fc725a465cd30b3e1968d0cc5eb61fc9decf.

- 2026-12-15T17:57:42+07:00 hoangan269/sc203-v38-r13-fold4-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 23.05807 giờ GPU. SHA-256 a6bf766fb72d60ba2dc2da13b332132c4ac1ed09254428a20afe439c688429a7.

- 2026-12-15T17:58:16+07:00 maitvng/sc203-v38-r13-fold1-r1 · GPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.86983 giờ GPU. SHA-256 59f32656fc9eeb946f116a387b036f0a26c05a185f21f087e26e8a3249b8ea89.

- 2026-12-15T18:07:50+07:00 maitvng/sc203-v38-r13-fit-r1 · CPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.68017 giờ GPU. SHA-256 4b2f55ae667b7a1338c3a1edf51f223a31da7811d3521dff31c7729c7f635bb8.

- 2026-12-15T18:15:49+07:00 maitvng/sc203-v38-r13-paired-r1 · CPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.54719 giờ GPU. SHA-256 5dc41ae79da4584bd23d2313b5b79bb4bfd140a0b28ca1abe6a6ebf0e69e9f59.

- 2026-12-15T18:16:31+07:00 maitvng/sc203-v38-r13-intercept-r1 · CPU · 1 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.53557 giờ GPU. SHA-256 7076d225d8be9b25782c444c3e38727ecd51e020611f37ac8dc2d71ba4a43933.

- 2026-12-15T18:21:25+07:00 maitvng/sc203-v38-r13-single-r1 · CPU · 2 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.45389 giờ GPU. SHA-256 0d5afc9160c51d796488a7e82a2c023a2f8aca465f77e7be75ac771de604d927.

- 2026-12-15T18:22:09+07:00 maitvng/sc203-v38-r13-stationary-r1 · CPU · 3 CPU và 1 GPU kể cả hàng đợi. Quota API còn 2.44163 giờ GPU. SHA-256 b34dfc4705912a2c8a41e84056979e41abac848b62f653d458931bcc30726f93.

## R13 · Đã thu dữ liệu ngoài fold và nghiệm hồi quy

[Khớp nguồn và gói](../../artifacts/10_extension/v5/post_c3b/r13/training.json) của 5 phiên GPU, tổng 1.159,0962 giây trong worker. Một phiên CPU giải hệ mất 0,0134 giây trong worker. Các con số không gồm xếp hàng hoặc khởi động. Đã đóng quyền crop và xác nhận HTTP 403 từ cả hai tài khoản. Không có checkpoint mới của lõi M0. Đã có biên nhận gửi đủ bốn phiên CPU trên Val. Lỗi 429 khi đọc trạng thái xảy ra trước intent của single. Không gửi trùng.

- 2026-12-15T19:30:28+07:00 maitvng/sc203-v38-r14-feasible-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 2.05072 giờ GPU. SHA-256 50cba1d102a0bafbac7e15e31b7c224267d38c74ed109f19e4e5b5621f6ec20b.

## R14 · Đã thu

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r14/receipts.json) · một phiên CPU riêng tư, 241.1564 giây trong worker, 0 GPU. Không huấn luyện, không mở quyền hoặc tạo bộ dữ liệu mới. Không gửi lại.

- 2026-12-15T20:16:50+07:00 hoangan269/sc203-v38-r13-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 f3106cfd8a453a9a8c26914c5b5d6c7e96d883d707b6a16f054ba83f30646041.

- 2026-12-15T20:17:19+07:00 hoangan269/sc203-v38-r13-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 7d8d98e6d56ef3b45fa0ca9c4aa079f9035e588f36a562ca609693cff7f2626e.

- 2026-12-15T20:18:13+07:00 doanemily/sc203-v38-r13-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 979c65cd92ed1a930c0b3ab760d0ef2895b20ede315a3bdbab683de854e3145d.

- 2026-12-15T20:18:51+07:00 doanemily/sc203-v38-r13-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 83910f2baefd996e89c8c25dd158f3eede00bd55edeacea515a15da2806919c6.

- 2026-12-15T20:20:49+07:00 nthkhanh/sc203-v38-r13-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 c26da6501ab49453fb96bb6486def4c6e129baf78fdd43c711e14c5f5648c5af.

- 2026-12-15T20:21:05+07:00 nthkhanh/sc203-v38-r13-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 182731a22119e19e7ce4e1f0c9d8b6a9c4e70d8ff960ea3061d40e249560956b.

- 2026-12-15T20:21:21+07:00 hngnguynqucc/sc203-v38-r13-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 4945ca6ff6078fd01c8a03d0048e898303f82070dde47d1d15a416552bb61a6f.

- 2026-12-15T20:21:29+07:00 hngnguynqucc/sc203-v38-r13-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 75fcb6c10cd2425a36e803dc9144beebedf4cfc95bc4da0144ffc5be5f8f48ae.

- 2026-12-15T20:39:34+07:00 maitvng/sc203-v38-r13-summary-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 1.55872 giờ GPU. SHA-256 1560397ea4c892832cb3bdc9c398240431dd8e5a160a4e3c20fd11bbe77e1523.

## R13 · Khép đủ 19 phiên

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r13/receipts.json) gồm 5 phiên GPU dùng 1159.0962 giây và 14 phiên CPU dùng 20666.5313 giây trong worker. Bao gồm năm fold và fit trong biên nhận huấn luyện đã báo, không cộng hai lần. Tám phần FAD trên bốn tài khoản, gói riêng 14415871 và 14417074. Hai quyền crop và bốn quyền embedding được thu hồi, cả sáu lần đọc sau đó đều trả 403. Phiên gộp riêng v1 đã thu và kiểm. Không gửi lại.

- 2026-12-15T20:55:49+07:00 maitvng/sc203-v38-r15-views-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 1.55872 giờ GPU. SHA-256 2669bd2e3d0400588bd30a6b023e99f7f8a0fa28c970572732149783d83feca4.

- 2026-12-15T21:48:12+07:00 vyonle/sc203-v38-r16-fitboth-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 7c10c72623807e5017a85e94d6060169740bc99dfb1aae84c68e4b5656d4081d.

- 2026-12-15T21:49:10+07:00 gianghuongtruong/sc203-v38-r16-fits-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 c74bdb65d867e2abc8b4445c7836936cd691f03354d838037cc2249f60e17dd9.

- 2026-12-15T21:49:31+07:00 vyonle/sc203-v38-r16-fitx-r1 · GPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 25fd774e5e98016e28c180153dd8324634ad978f14f2decdc3d7760d943aa378.

- 2026-12-15T22:04:33+07:00 maitvng/sc203-v38-r15-neg-r1 · CPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.55710 giờ GPU. SHA-256 80bd55c6ebb07a96226f1c5724ce6a8a4e31418c00eb07f4d0df3720929143b9.

- 2026-12-15T22:05:28+07:00 maitvng/sc203-v38-r15-lr-r1 · CPU · 1 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.55710 giờ GPU. SHA-256 b117b21124ebde238e07f2e16688fdfe30507f417bf8e4a05037f593ded5ae10.

- 2026-12-15T22:07:27+07:00 maitvng/sc203-v38-r15-neglr-r1 · CPU · 2 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.55710 giờ GPU. SHA-256 c151dfdbf201bf238fca8de956ae39db6763db2ce5d6fb18b8fd51efca2c06b6.

- 2026-12-15T22:10:22+07:00 maitvng/sc203-v38-r15-anchor-r1 · CPU · 3 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.55710 giờ GPU. SHA-256 7c585bb1a95852d8eb9fd7695d026073d02db72f96b04613d5ff85056ef42ac8.

- 2026-12-15T22:11:56+07:00 maitvng/sc203-v38-r15-g100k5-r1 · CPU · 4 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.55710 giờ GPU. SHA-256 a14d021e55b76b56c68fcf03f8ab8baec6a81c1a934368ebb517089e66447d30.

## R15 và R16 · Các bước GPU đã đóng

[Trích xuất R15](../../artifacts/10_extension/v5/post_c3b/r15/extraction.json) v1 đúng SHA, 3568.36773898 giây trong worker. Không có chia sẻ tín hiệu. Năm phiên CPU đã có xác nhận riêng. Hai lần 429 xảy ra ở bước đọc trạng thái trước khi ghi vé của neglr và anchor. Không có phiên trùng.

[Huấn luyện R16](../../artifacts/10_extension/v5/post_c3b/r16/training.json) gồm ba worker v1, tổng 1586.68695166 giây bên trong worker. Thời gian cộng qua các worker có chạy song song, không tính hàng đợi hoặc khởi tạo nền tảng. Quyền tạm trên bộ crop 14232926 đã thu hồi sau khi thu đủ phần từng người. gianghuongtruong bị từ chối 403 lúc 22:08:59 VN, vyonle bị từ chối 403 lúc 22:10:28 VN. API chủ gốc xác nhận còn riêng tư và 0 cộng tác viên lúc 22:10:52 VN. Đối chiếu [biên nhận quyền](ACCESS.jsonl). Không cộng chi phí lần nữa khi gộp kết quả.

- 2026-12-15T22:48:01+07:00 gianghuongtruong/sc203-v38-screen03-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.86607 giờ GPU. SHA-256 c86067ff58f6d9980d03ff7269ed29aa05b4e1a0cea32857fbfd79b3cc2e39b4.

[screen03-r1](../../artifacts/10_extension/v5/post_c3b/screen03/failure.json) xác nhận ERROR trước khi mở đặc trưng. Không có phép đo hoặc tệp do worker trả về. Không có thời gian bên trong worker. Không gắn thêm dataset hoặc quyền. Lưu mã ban đầu riêng với lần sửa.

- 2026-12-15T23:01:40+07:00 gianghuongtruong/sc203-v38-screen03-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.86607 giờ GPU. SHA-256 6ea34b221566b4b854729cee751c0964ac80395912528281177219e40c7fdfeb.

[screen03-r2](../../artifacts/10_extension/v5/post_c3b/screen03/receipt.json) đã kiểm v1 riêng tư, không kết nối mạng và không gắn dữ liệu ngoài. Thời gian trong worker 0.7217383700000255 giây CPU. Không mở quyền tạm. Cả r1 và r2 đã kết thúc. Chỉ r2 có tệp kết quả. Không chạy lại.

- 2026-12-15T23:30:41+07:00 maitvng/sc203-v38-r16-n100k5-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 7f40cbfbe809163c7d57a3d7d3faa093ee08f8032e5ba8c3f6a30a0e3cc8f6c0.

- 2026-12-15T23:41:01+07:00 maitvng/sc203-v38-r16-h100k5-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 089847b59dd3b03b9d5c9649fd360d1d2bee99f853b058ece6d3f2806364e2be.

- 2026-12-15T23:42:18+07:00 maitvng/sc203-v38-r16-onlyx16-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 3cebf4ff619d8b8f46644efa74ebfc07f962b97a80afec6436d7e4601205e3f6.

- 2026-12-15T23:44:13+07:00 maitvng/sc203-v38-r16-onlys16-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 7133d4b033b8af12730d5ae39276545b5f422db957e4a4ce99aa9b8ffe28c5c6.

- 2026-12-15T23:48:19+07:00 maitvng/sc203-v38-r16-fixed16-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 0aa3f84fe1c181894b9c2feef165ef26174f3e1e698f6f56d6006182fc717016.

[R16 onlyx16-r1](../../artifacts/10_extension/v5/post_c3b/r16/failure_onlyx16.json) có xác nhận gửi v1, API trả ERROR ở phép đối chiếu mã băm tệp nền, 0 đầu ra và chưa chấm. Không có bộ đếm của worker. Giữ riêng phiên lỗi, dự phòng 1 giờ trong ngân sách ban đầu. Không tính thời gian dự phòng là chi phí thực.

- 2026-12-15T23:54:22+07:00 hoangan269/sc203-v38-r15-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 86521e2c71b7098dde2879c0e36149b1302f15e1a3307eeca0df7d00bfe8c29a.

- 2026-12-15T23:54:42+07:00 hoangan269/sc203-v38-r15-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 a1eb36b13bf360783834950150dd07f8ed5216a674bac3c94c55e3574a871476.

- 2026-12-15T23:55:14+07:00 doanemily/sc203-v38-r15-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 ee9d83d643452c7480e2e816b2db4bafb46a980d64879469daa18c5c23e28032.

- 2026-12-15T23:55:35+07:00 doanemily/sc203-v38-r15-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 041a2c9a5c2e2af79773d71f95d320dd38242d36b03afdebcd220c5443fd251a.

- 2026-12-15T23:56:03+07:00 nthkhanh/sc203-v38-r15-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 4d9acdc9ea697cc715baa070b1fff312a8284acb5fde3578b2ce129897b5e81d.

- 2026-12-15T23:56:21+07:00 nthkhanh/sc203-v38-r15-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 2d4403d202133c56f79de51de8292e776cccbfc234e41759bdc353609f65e2e6.

- 2026-12-15T23:57:16+07:00 hngnguynqucc/sc203-v38-r15-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 64da5d684eb4760862e313b6237a78ee64afc1394da6a3477ecd281ca40949c2.

- 2026-12-15T23:57:27+07:00 hngnguynqucc/sc203-v38-r15-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 90a49b3c3e1488f023aa476c2adc2ebe4989d0578b6fde67623b29a666d7c6dc.

- 2026-12-16T00:01:29+07:00 maitvng/sc203-v38-r15-summary-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 80f8c9ad8edbc39116985281d2c5b5cd5904a717f822fdd5d7186c2734f0e2ba.

R15 đã đóng bốn quyền đọc embedding tạm. Lần đọc sau thu hồi đều trả 403. Một lần hỏi trạng thái part4 bị 403 trong lúc chuyển hồ sơ, đã xác minh thành công đúng phiên và SHA khi dùng lại đúng chủ, không gửi lại. Chủ gốc xác nhận riêng tư, 0 cộng tác viên. [Nhật ký cấp và thu hồi](ACCESS.jsonl).

- 2026-12-16T00:05:37+07:00 maitvng/sc203-v38-r16-onlyx16-r2 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 171c6e4df0c1d9d6e6af87cb9036e35507249c5d06393a5dbe589aaab9ac21c9.

[Đã kiểm đủ 15 phiên R15](../../artifacts/10_extension/v5/post_c3b/r15/receipts.json), 3568.3677 giây GPU và 26986.4180 giây CPU tính bên trong worker. Không cộng thêm phiên views đã báo. Tất cả quyền tạm cấp cho R15 đã đóng. Không chạy lại.

- 2026-12-16T01:03:39+07:00 maitvng/sc203-v38-r17-b100k5-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 498cb76abb5c9c6389dca7605c93dadc76bf85739158e8d46b3b3dd0e36491bd.

- 2026-12-16T01:04:41+07:00 gianghuongtruong/sc203-v38-screen05-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.86607 giờ GPU. SHA-256 3d742aade6673eaa12e0087ea73d4063a8b639936fd13cde8116e19a6fce356f.

- 2026-12-16T01:05:43+07:00 maitvng/sc203-v38-screen04-r1 · GPU · 5 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.35270 giờ GPU. SHA-256 b5525ad6dd0c418176465ac3ddd4e998209c86ce27cc607ad391ecda2a8075e8.

- 2026-12-16T01:08:41+07:00 maitvng/sc203-v38-r17-e100k5-r1 · CPU · 4 CPU và 1 GPU kể cả hàng đợi. Quota API còn 0.30685 giờ GPU. SHA-256 f9fa4d7fbb4e827ac9a0aab767930acf176e89dd8b22b6132496e1312642dd6f.

- [screen05](../../artifacts/10_extension/v5/post_c3b/screen05/receipt.json) đã đối chiếu biên nhận CPU, 4.575485 giây trong worker. Không gắn tập dữ liệu hoặc cấp quyền.
- [screen04](../../artifacts/10_extension/v5/post_c3b/screen04/receipt.json) đã đối chiếu biên nhận GPU, 334.640394 giây trong worker. Trước gửi API trả 0.352701 giờ GPU khả dụng. Chỉ dùng nguồn của chủ gốc. Không có cấp quyền tạm.

- 2026-12-16T01:19:38+07:00 maitvng/sc203-v38-r17-reverse17-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 502bef059beff413137d0a7bf74cebe68efd17cd2c10c563d94c180245ef26e5.

- 2026-12-16T01:23:14+07:00 maitvng/sc203-v38-r17-power17-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 e32fc91fdc4afc963ae2eb3b82fbd321702dfd3c541f226b61bb99001ee01fec.

- 2026-12-16T01:27:12+07:00 vyonle/sc203-v38-r18-fitphase-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.67969 giờ GPU. SHA-256 ed0329cf73b61d8b61ddaf8e53f38b4dc8ec382493ffc311ffa55d876ee92b7d.

- 2026-12-16T01:27:29+07:00 vyonle/sc203-v38-r18-fitreal-r1 · GPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 29.67595 giờ GPU. SHA-256 cbfbbdf8e76dd02928bddbc21328c433500a884b6c3f5ea3e2d0b70a752097de.

- 2026-12-16T01:28:43+07:00 gianghuongtruong/sc203-v38-r18-fitpower-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.86607 giờ GPU. SHA-256 b0186e42ccd3d37ba22bd2b54121dc1f7aa27815002f22f0675b61a975707471.

- 2026-12-16T01:34:56+07:00 hoangan269/sc203-v38-r16-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 a108353ad1772130a8f293186308b0c6b6e3f98914784621cc33e4bd0646930c.

- 2026-12-16T01:35:18+07:00 hoangan269/sc203-v38-r16-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 3109d834e8ec3f727f186ca7719c829bbf6a69edec6a9c3022e45876a5de200a.

- 2026-12-16T01:36:00+07:00 doanemily/sc203-v38-r16-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 c02fbdafc5c87159889824a8815dff59cf3a6192d9be1b8487cc1315dac60b65.

- 2026-12-16T01:36:20+07:00 doanemily/sc203-v38-r16-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 9adabecbef6cb5687baeb0dbfb33eb671773ec882c95aca8b74ed3cede174902.

- 2026-12-16T01:37:22+07:00 nthkhanh/sc203-v38-r16-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 ef34fa73d968d61edc88ffb01d44529da5126ab6a3221730f3858552e9e32367.

- 2026-12-16T01:37:45+07:00 nthkhanh/sc203-v38-r16-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 812be2d74a8075bd8e5a126c5e5d59d0e7bf54a9412fd463194e3072dc159ccd.

- 2026-12-16T01:39:21+07:00 hngnguynqucc/sc203-v38-r16-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 42860a348c2882bde75a9ffece4f9f2d165f29f78f2b28cf1143ffb54b0c213d.

- 2026-12-16T01:39:35+07:00 hngnguynqucc/sc203-v38-r16-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 6bbce1a883f78729546033d59419b837d30933ce31709192e1c9841f847c11b2.

- 2026-12-16T01:42:45+07:00 maitvng/sc203-v38-r16-summary-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 d5667e09d761bc7bf79ea2c91614100e37fc3581b178269b04af9892cf0a25b5.

[Biên nhận học R18](../../artifacts/10_extension/v5/post_c3b/r18/training.json) ghi 1724.272750 giây GPU cho cả ba worker. Đã đóng quyền crop của cả hai tài khoản, xác minh 403 ở từng tài khoản. R16 có đủ tám phần FAD và đã đóng bốn quyền embedding với 403. Chủ gốc kiểm lại các kho 14232926, 14425462 và 14425632 đều riêng tư, không có cộng tác viên. [Biên nhận truy cập](ACCESS.jsonl). Phiên summary R16 đã xác nhận gửi 2026-12-16T01:42:56+07:00.

- 2026-12-16T01:47:05+07:00 maitvng/sc203-v38-r17-teacher17-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 6ce01bd20fef850c2634f35d0d726d62ddd09823eb41c1453bc2f403f736168c.

R16 đã [kiểm đủ 17 phiên](../../artifacts/10_extension/v5/post_c3b/r16/receipts.json), 27038.019513 giây CPU, 1586.686952 giây GPU. Ghi một lần cho ba mạng, không cộng thêm bản ghi huấn luyện. Giữ riêng r1 lỗi trước chấm và một giờ dự phòng, không coi là CPU đã đo. R17 đã gửi đủ năm phiên kết xuất, không gửi lại. R18 đã đóng gói năm phiên CPU nhưng chưa gửi.

- 2026-12-16T02:03:51+07:00 gianghuongtruong/sc203-v38-r19-denominator-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.73028 giờ GPU. SHA-256 f22e4de37b12609a47f057d8e54b4bb6f16e531bc6649b18dfcd5204848bae24.

[Phiên R19 r1](../../artifacts/10_extension/v5/post_c3b/r19/failure.json) đã được Kaggle xác nhận cấp lúc 02:03:54 VN, kết thúc ERROR tại phép kiểm sai lệch. Kiểm riêng tư, không mạng, CPU, phiên bản 1, mã nguồn khớp, không có tệp đầu ra. Chưa biết thời gian worker. Dự phòng toàn bộ một giờ cho phiên này. Không có quyền tạm. Không gửi lại r1. Chỉ cho phép một lần r2 theo [bản sửa](../../artifacts/10_extension/v5/post_c3b/r19/repair.json) đã kiểm trên origin.

- 2026-12-16T02:15:11+07:00 gianghuongtruong/sc203-v38-r19-denominator-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.73028 giờ GPU. SHA-256 b73eeb9e619558d73fcbc976f95c669efd405dabd88eaa3c0bd35669452fe871.

[R19 r2](../../artifacts/10_extension/v5/post_c3b/r19/receipts.json) xác nhận gửi 02:15:16 ngày 16/12 VN. Đã thu và kiểm mã nguồn, đầu vào, khóa giao thức, riêng tư và đầu ra. 1,465575 giây CPU trong worker, 0 giây GPU, không gắn kho, không cấp quyền tạm. Dự phòng riêng một giờ cho r1 không có biên nhận thời gian. Đóng cả hai mã phiên.

- 2026-12-16T02:26:53+07:00 vyonle/sc203-v38-r20-fitpair-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.32065 giờ GPU. SHA-256 cd3c77e073dc919b0491e5894f61a2795830231de4b039e2e29d7b294869fee4.

- 2026-12-16T02:27:15+07:00 vyonle/sc203-v38-r20-fitinput-r1 · GPU · 0 CPU và 1 GPU kể cả hàng đợi. Quota API còn 29.31569 giờ GPU. SHA-256 8d8302bbee297b4dbc279736e8c5e89c3480a984fdcbff0041ab789d8331ba4e.

- 2026-12-16T02:28:26+07:00 gianghuongtruong/sc203-v38-r20-fitteacher-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.73028 giờ GPU. SHA-256 e626fe1876abbada8244efc482bcbfdd8fb5cc72bfb961513f42d1704b61882a.

- 2026-12-16T02:37:25+07:00 maitvng/sc203-v38-r18-f100k5-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 a7638f5aff3c2309cd46401127eac7d2a85b20a99a7f5d7114fda0b7d24cdc7e.

[R20](../../artifacts/10_extension/v5/post_c3b/r20/training.json) đủ ba phiên học, 1.350,723553 giây GPU theo đồng hồ worker. Hai tài khoản xác minh bị từ chối 403 sau thu hồi, lần lượt lúc 02:35:45 và 02:37:47. Kho 14232926 riêng tư và không còn cộng tác viên. Đã tạo đủ năm gói CPU, chưa gửi. f100k5 của R18 dùng chỗ sau khi e100k5 của R17 hoàn tất.

- 2026-12-16T02:42:57+07:00 maitvng/sc203-v38-r18-direct18-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 82ac51d29a28b5fa4d6b0ac63cd8af5bedfa9f4ebe9bd6924bf455dda6cbdcae.

- 2026-12-16T02:48:11+07:00 maitvng/sc203-v38-r18-real18-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 972f9db334a4937bf2f122d6dab4a45f92bf0e7b8c374a8b14f74022e796659f.

- 2026-12-16T02:50:50+07:00 maitvng/sc203-v38-r18-level18-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 f12a0dd98a55bc731e83d11e5610a377c4ab2b199450353ebeea257f2981c42e.

- 2026-12-16T03:15:31+07:00 gianghuongtruong/sc203-v38-screen07-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 ce566b9e3a412561694210b01c4c9192332a22dcebacf6e34c2b8171edab1d01.

[screen07 r1](../../artifacts/10_extension/v5/post_c3b/screen07/failure.json) được xác nhận gửi 03:15:34 ngày 16/12 VN. Phiên riêng, CPU, không mạng, không gắn kho. Kết thúc lỗi kiểm kiểu trả về, không có tệp kết quả, chưa hoàn thành phép thử đầu tiên. Không tính thời gian chưa biết vào số đã đo. Dự phòng một giờ cho r1. [Bản sửa](../../artifacts/10_extension/v5/post_c3b/screen07/repair.json) có phiên riêng. Không gửi lại r1.

- 2026-12-16T03:22:41+07:00 hoangan269/sc203-v38-r17-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 1170d168778e0eb0156666827b038d37ffad466582a9645595d7ebaa521045b8.

- 2026-12-16T03:23:04+07:00 hoangan269/sc203-v38-r17-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 aa9b3a92c215f99e680c5b7dbfcf7ea87e65ff5c4b8a5a916a33ff0f2a823698.

- 2026-12-16T03:24:01+07:00 doanemily/sc203-v38-r17-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 ceb0f77b8d07c29f8eff310efd6df45c82a2826b94fb7e6f4b47cd7aa6154209.

- 2026-12-16T03:24:22+07:00 doanemily/sc203-v38-r17-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 3ae6df9d4fe1c03e207b5efc5d2a60c0fefd6a89277f5cfb5649cdbe95f6bdb8.

- 2026-12-16T03:25:16+07:00 nthkhanh/sc203-v38-r17-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 e377a151eec4b64728eb8628d59fc5c8ed5f5af6ab3a6889b359a7eb6b1a7e34.

- 2026-12-16T03:25:37+07:00 nthkhanh/sc203-v38-r17-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 004b456e8ce95780faa616b595d89e89f65960a095181308777af942e96584a2.

- 2026-12-16T03:26:22+07:00 hngnguynqucc/sc203-v38-r17-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 71441b4faccff5f8266b1d1f558f213d90b965f2db7586920d48a17419c3b433.

- 2026-12-16T03:26:36+07:00 hngnguynqucc/sc203-v38-r17-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 74c35669a4531cdf98071c5850b88e6cd9252bb08b7a7a8fb23b48e04dc51c76.

R17 có đủ năm kết xuất và tám phần FAD cùng mã băm thứ tự resampling. Cả bốn tài khoản được thu hồi ngay theo từng cặp và xác minh 403, chủ gốc đọc lại kho 14428140 riêng tư không cộng tác viên. [Bằng chứng](ACCESS.jsonl). Lần đọc đầu tiên khi đang tải kho trả 403 trên chủ gốc, đã kiểm lại sau xác nhận tạo và không gửi trùng.

- 2026-12-16T03:30:07+07:00 maitvng/sc203-v38-r17-summary-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 46ce57e78d37d74706235e1527203b292d8fdab817ca5cb56843769dfb839bb4.

- 2026-12-16T03:38:20+07:00 maitvng/sc203-v38-r18-simple18-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 72bfccb6764c8689783fedb8adceb9bb2124d03ee964d134ee728ac92ccf92b8.

R17 đủ 14 phiên có biên nhận, không còn quyền tạm. Hai lần kiểm danh mục trước simple18 gặp HTTP 429, cả hai dừng trước intent và lệnh gửi. Kiểm kê tiếp theo thành công với 257 mục, sau đó simple18 được xác nhận 03:38:24. Đã đọc lại cả năm trạng thái đang chạy lúc 03:38:29. Không gửi lại.

- 2026-12-16T03:39:38+07:00 gianghuongtruong/sc203-v38-screen07-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 616bced35701467a25db6eeb8854bd8bacde8c999c53e736ae1414b049b1a2b7.

screen07 r2 hoàn tất. Xác minh riêng tư, không Internet hoặc nguồn gắn thêm. Đã kiểm [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen07/receipt.json) sau khi thu. Không có quyền tạm. Không gửi lại r1 hoặc r2.

- 2026-12-16T03:57:59+07:00 maitvng/sc203-v38-r20-time20-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 b3b1889e7d2e9fc80ae1ca0b85b480dd0ddd13a7d4ce25da423125b7ba8d5d20.

- 2026-12-16T04:14:54+07:00 gianghuongtruong/sc203-v38-screen08-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 39e29ddc411efdce9bf4e93c9f29ca823786a10743d97e18d0509f7157bcbd3a.

- 2026-12-16T04:15:16+07:00 vyonle/sc203-v38-screen09-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.07133 giờ GPU. SHA-256 9d9b9501bc381481c087079d439a272604fc892274ed44679ceddd8187747e64.

Hai phiên screen08, screen09 đăng ký ở 71f080f đã thu và kiểm riêng. Tổng cộng hai phiên CPU chạy riêng tư với Internet tắt, không gắn kho và không có quyền tạm. [Biên nhận 08](../../artifacts/10_extension/v5/post_c3b/screen08/receipt.json) · [Biên nhận 09](../../artifacts/10_extension/v5/post_c3b/screen09/receipt.json). Không gửi lại.

- 2026-12-16T04:18:34+07:00 maitvng/sc203-v38-r20-free20-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 ea3d6d72802cabe5439f3a5085f537684ba4a545fd6dc73f46d969e7a585f3d6.

- 2026-12-16T04:30:08+07:00 maitvng/sc203-v38-r20-input20-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 b252ea7575b16114680b6bfb6e1da60adc5b398e1557432ac15dd7ade5938996.

- 2026-12-16T04:31:24+07:00 maitvng/sc203-v38-r20-teacher20-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 e8a8fd061d644e961b7925b9a563ab78c084484be20c6877dce5c1220019d166.

- 2026-12-16T04:39:30+07:00 vyonle/sc203-v38-screen10-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.07133 giờ GPU. SHA-256 05050db936854d9c39d52e1ea26e20e2ef5151d7ad1c97df3c40b39b3e52e86d.

screen10 tại 8d68a75 đã thu và khớp [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen10/receipt.json). Chỉ một phiên riêng, không mở quyền đọc. Sửa dòng in tổng hợp và đường dẫn khóa trong chương trình đóng gói, không gửi lại phép tính.

- 2026-12-16T05:10:09+07:00 hoangan269/sc203-v38-r18-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 98376b2b6f680668ca18e9b02636c12e618928dff2c1d3b93653a24a090342b3.

- 2026-12-16T05:10:23+07:00 hoangan269/sc203-v38-r18-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 e457e08c15bd84bf891cbec253779f776373b1d6b62668fc2ff22a7c1790547b.

- 2026-12-16T05:10:54+07:00 doanemily/sc203-v38-r18-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 cdeb1a027c3e55b8ef6eecce80ec90e1699c97dc977a6ea8f9e79841d5b14c76.

- 2026-12-16T05:11:06+07:00 doanemily/sc203-v38-r18-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 ebf68fe3fff97817791609d2961e84693db1b6687239dce67ddffafc049c8474.

- 2026-12-16T05:12:00+07:00 nthkhanh/sc203-v38-r18-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 79a81c24ddde06f8a7f227baaf9ebbb23cf4e3b9fc4ff59075fcac0d20647923.

- 2026-12-16T05:12:15+07:00 nthkhanh/sc203-v38-r18-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 e53d7574cbf624315fa76e5425d0b4d48430ca7e69fe7287394b5e326e47526f.

- 2026-12-16T05:13:02+07:00 hngnguynqucc/sc203-v38-r18-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 f11636e67f6e55e96a13e67b847d88064e0c9c90d8c77e345f7b1579068b5742.

- 2026-12-16T05:13:10+07:00 hngnguynqucc/sc203-v38-r18-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 77b46d5bff5bb7e73a228c05c12eb80697f5686bbc3cb1cd1e7259376b674f5c.

R18 đã thu đủ tám phần FAD từ bốn tài khoản theo đúng cặp 0/4, 1/5, 2/6, 3/7. Bốn lần kiểm lại đều nhận 403. Chủ kho 14430422 xác nhận số cộng tác viên bằng không sau khi đóng quyền cuối. [Biên nhận từng thao tác](ACCESS.jsonl). Không cấp lại quyền.

- 2026-12-16T05:15:38+07:00 maitvng/sc203-v38-r18-summary-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 86386bd85429c4cd030a1af5745407c02165844a787db68bf133b2c467ccd88f.

- 2026-12-16T05:16:04+07:00 gianghuongtruong/sc203-v38-r22-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 78d6cec842ca8007b4075d56864bdf59454a97f8ec61f0503726a54282694b68.

R22 đã thu, xác minh duy nhất phiên riêng tư v1 tắt Internet, không gắn kho và không mở quyền. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r22/receipt.json) ghim gói ở ba1a3b6 và kết quả. Không gửi lại.

- 2026-12-16T05:20:10+07:00 maitvng/sc203-v38-r20-mean20-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 3c9d19e25334d9a4475dae5d9c085230d8441ff25f91bdd0d9e2775a2c451fb5.

[Chốt sổ H](../../artifacts/10_extension/v5/post_c3b/r18/receipts.json) có 17 phiên v1 và đủ hai quyền học, bốn quyền FAD đã đóng. Đã thu summary, xác minh trước khi gửi mean20. Không gửi lại.

- 2026-12-16T05:39:32+07:00 vyonle/sc203-v38-screen11-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.07133 giờ GPU. SHA-256 cee1a64d493fe20045a2057f401f3594fc67219ac10b020e9cd2f6a6d219fdc5.

- 2026-12-16T05:39:43+07:00 gianghuongtruong/sc203-v38-screen12-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 fba93dacb8e8d38d6cfa77975ca98c2c9ab77a3d29aba2fa855be0deddfb51cd.

- 2026-12-16T05:40:49+07:00 maitvng/sc203-v38-r21-balance21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 57ca7017a7ea3ec9958198e0cd6b4b5e8100677b0bd6a5900ecfa90cbfe41dcb.

[screen11](../../artifacts/10_extension/v5/post_c3b/screen11/receipt.json) và [screen12](../../artifacts/10_extension/v5/post_c3b/screen12/receipt.json) tại 394b514 đã thu, kiểm giao thức, gói và đầu ra v1. Cả hai riêng tư và tắt Internet, không mở quyền. Không gửi lại.

- 2026-12-16T05:57:37+07:00 maitvng/sc203-v38-r21-band21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 5bc77325036bae25a9933fbb2123d18f3abf027b45aad3da50d739ebb4da7b2b.

free20 đã xác minh trước khi gửi band21. API lúc 05:58 xác nhận input20, teacher20, mean20, balance21 và band21 còn chạy. Không có quyền tạm mới. R23 chưa có LEASE hoặc phiên thực nghiệm.

- 2026-12-16T06:03:03+07:00 maitvng/sc203-v38-r21-frame21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 a53d7c9d150b603fbee53436f15d19e20393ff4d89bf93eb5c448a0051051cf3.

- 2026-12-16T06:19:52+07:00 maitvng/sc203-v38-r21-mean21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 5c1949f68b362f163d608b201aa5856b682cdb288e26f096cfd416dd7d75d4b0.

- 2026-12-16T06:21:31+07:00 maitvng/sc203-v38-r21-mean21-r1 · đối soát sau HTTP 429 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 5c1949f68b362f163d608b201aa5856b682cdb288e26f096cfd416dd7d75d4b0.

- 2026-12-16T06:30:27+07:00 maitvng/sc203-v38-r21-inverse21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 12863f1f908d293d369d6c6cd3ba04f5c14ebfead96763b6ad9e2dc8b26f1917.

- 2026-12-16T06:32:06+07:00 maitvng/sc203-v38-r21-inverse21-r1 · đối soát sau HTTP 429 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 12863f1f908d293d369d6c6cd3ba04f5c14ebfead96763b6ad9e2dc8b26f1917.

T đã thu và kiểm teacher20. mean21 có một yêu cầu HTTP 429 trước khi chạy. Biên nhận [phiên lỗi](../../artifacts/10_extension/v5/post_c3b/r21/failure_mean21.json) xác nhận v1 riêng tư, SHA đúng, không trả tệp. Chưa có điểm. Hai yêu cầu inverse21 nhận HTTP 429. Kiểm 06:32 VN không thấy trong danh mục 268 phiên, trạng thái và metadata 403. Tại 06:35 có bốn CPU đang chạy, gồm mean20, balance21, band21 và frame21. Chưa có cấp quyền mới.

- 2026-12-16T06:37:29+07:00 maitvng/sc203-v38-r21-inverse21-r1 · kiểm lại sau hai HTTP 429 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 12863f1f908d293d369d6c6cd3ba04f5c14ebfead96763b6ad9e2dc8b26f1917.

06:37:35 inverse21 nhận HTTP 429 lần thứ ba. Kiểm 06:37:52 với 268 phiên không có phiên mang tên này, tra trực tiếp trạng thái và metadata không trả kernel. Không có ACK hoặc tệp điểm. Giữ đủ ba ý định trong sổ. Không tự gửi lại cùng đợt.

- 2026-12-16T06:39:44+07:00 gianghuongtruong/sc203-v38-r24-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 413853bbc4be3e40ea7869177f9ab1b38e3692932ea827be800f6ef324a3e46b.

[R24](../../artifacts/10_extension/v5/post_c3b/r24/receipt.json) gửi lúc 06:39:46 sau xác minh d6ef4b2. Đã thu, kiểm v1 riêng tư, không Internet, không gắn kho, không cấp quyền. Thời gian đo trong worker 0,2430 giây, không có phiên lỗi. Không chấm thêm âm thanh.

- 2026-12-16T06:42:35+07:00 maitvng/sc203-v38-r21-mean21-r2 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 be1bf8e614213a49cd93e2b09a0a9d97a7f8975bfe1e7bf18d772e37fa13ba8f.

- 2026-12-16T06:51:45+07:00 hoangan269/sc203-v38-r20-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 37084fb3d5106607d973f14d9f7a168915e43dbb16c904149ce030c446c16956.

- 2026-12-16T06:51:55+07:00 hoangan269/sc203-v38-r20-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 ea60b08b4f5e670699fac3a1aed207607ecabb1b876033299c9e0c3d9ac30d52.

- 2026-12-16T06:52:28+07:00 doanemily/sc203-v38-r20-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 705e7e87175c490db8b161568de92fbd4d0c9b1ae360fb7638ccc3907023da01.

- 2026-12-16T06:52:38+07:00 doanemily/sc203-v38-r20-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 6d81d4abc6873949eb96223a012ea9aa105ae91a46b71e933eb48e85fa16e5f2.

- 2026-12-16T06:53:25+07:00 nthkhanh/sc203-v38-r20-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 c90ab6b5e8d38f2b7fee4c16a3b6074a841300be771ade276bdb5713e52747c6.

- 2026-12-16T06:53:36+07:00 nthkhanh/sc203-v38-r20-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 bd2cde110960750a4d7bae3108222107461d543b021797b5a5049f789194a4ce.

- 2026-12-16T06:54:06+07:00 hngnguynqucc/sc203-v38-r20-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 8bd6f30a8746d243325ccfca338e6ac8019613c2c1b2533c5dca399d42183d05.

- 2026-12-16T06:54:13+07:00 hngnguynqucc/sc203-v38-r20-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 abd2c58680e7f64ea34384480ca39f9080efe6ad6976d80a417cbc6b1e2e48ab.

mean21 r2 gặp HTTP 429 lúc 06:42:46, không ACK. Kiểm lại 06:43:29, không có trong danh mục 268 phiên, trạng thái và metadata không trả kernel. R20 đã kiểm đủ tám phần, SHA khác nhau và trọng số đúng thiết kế. [Biên nhận quyền](ACCESS.jsonl) ghi đủ bốn lần thu hồi và 403. Kiểm ở phía chủ sau khi thu phần 7, kho học và kho embedding riêng tư, không còn cộng tác viên.

- 2026-12-16T06:57:01+07:00 maitvng/sc203-v38-r20-summary-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 0ae1073073e3d8e78e2aed3ce6b1a9ffbea983af751e4e9d044ff92791a133e3.

- 2026-12-16T07:01:45+07:00 maitvng/sc203-v38-r21-mean21-r2 · đối soát sau HTTP 429 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 be1bf8e614213a49cd93e2b09a0a9d97a7f8975bfe1e7bf18d772e37fa13ba8f.

[Chốt T](../../artifacts/10_extension/v5/post_c3b/r20/receipts.json) đủ 17 phiên, sáu lần 403 và ba kho riêng trống quyền. Lúc 07:01:56 yêu cầu mean21 r2 sau đối chiếu vẫn nhận HTTP 429. Không tính là phiên. Chưa có ACK cho mean21 r2 hoặc inverse21.

- 2026-12-16T07:12:11+07:00 maitvng/sc203-v38-r21-mean21-r2 · kiểm lại sau hai HTTP 429 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 be1bf8e614213a49cd93e2b09a0a9d97a7f8975bfe1e7bf18d772e37fa13ba8f.

balance21 hoàn tất và kiểm đủ 560 đoạn. Đối chiếu sau khi giải phóng chỗ, còn hai CPU, không GPU. Yêu cầu mean21 r2 nhận HTTP 429 lần thứ ba, lúc 07:12:22. Kiểm 07:12:47–49 không có mean21 r2 hoặc inverse21 r1 trong danh mục 269 phiên, không có ACK và không có thông tin trạng thái hoặc metadata khả dụng cho hai tên. Không tính sáu yêu cầu không được chấp nhận là phiên. Hai CPU đang chạy là band21 và frame21. Không có quyền tạm mới.

- 2026-12-16T07:29:27+07:00 maitvng/sc203-v38-screen06-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 ec13cfceb8908c04aba1e967f82bf9c09d63d7917d3ff42f6677de5393c8c0cd.

- 2026-12-16T07:31:03+07:00 maitvng/sc203-v38-r21-mean21-r2 · cấp lại sau khi chủ nhận screen06 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 be1bf8e614213a49cd93e2b09a0a9d97a7f8975bfe1e7bf18d772e37fa13ba8f.

Đã thu và kiểm band21, frame21, mỗi phiên 560 đoạn trên 80 bản. Cùng balance21 là ba trong năm kết xuất P. Chưa cấp quyền cho phần tính FAD. screen06 được chấp nhận lúc 07:29:30. Cùng chủ sau khi ba kết xuất đã xong, máy chủ vẫn từ chối mean21 r2 lúc 07:31:23, HTTP 429, không chỉ dẫn thời điểm thử lại. Không gọi inverse21 lần nữa. Đối chiếu 270 mục, trạng thái và metadata hai tên lúc 07:31:43–44, không có phiên hay ACK. [Lịch sử](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json) tách các ý định này khỏi các phiên thực.

- 2026-12-16T07:47:33+07:00 gianghuongtruong/sc203-v38-r25-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 3c2b58a5cf27951b10f6fcf61d967c62719e253b143a190e84f3582d5d83a16b.

screen06 đã thu, kiểm SHA phiên riêng v1 và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen06/receipt.json). CPU 570,399 giây trong worker. Không có quyền cấp thêm. R25 đã xác minh kho số riêng tư, 30 tệp kể cả bản kê, không có cộng tác viên, xác nhận tiếp nhận phiên lúc 07:47:38.

[R25 đã thu](../../artifacts/10_extension/v5/post_c3b/r25/receipt.json) đúng phiên riêng v1 trên CPU, 59,943 giây trong worker, không sử dụng GPU. Kho số cùng chủ, 30 tệp, không có cộng tác viên khi kiểm lại sau phiên. Không cấp quyền tạm.

- 2026-12-16T08:05:00+07:00 vyonle/sc203-v38-r26-fit-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.07133 giờ GPU. SHA-256 fe8bf3d42bb2cac149d4c0e9966088a7faf23a919250e99d31b0334fda9a03e2.

- 2026-12-16T08:22:21+07:00 maitvng/sc203-v38-r26-render-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 7fa9469271d8c0bf3d2646529512a75840bdbfb9996216fd561b82a586f59c32.

[R26 fit](../../artifacts/10_extension/v5/post_c3b/r26/training.json) · cấp lúc 08:05:04, đã thu đủ 16 epoch và 6.720 bước, 906,385 giây trong worker. Thu hồi quyền crop và kiểm tra người đọc nhận 403 lúc 08:20:57. Từ phía chủ xác nhận kho 14232926 riêng, không cộng tác viên lúc 08:21:16. Chỉ sau đó đóng gói render. Render v1 nhận 08:22:27, xác minh riêng tư, CPU, không internet và SHA lúc 08:22:52. Không có quyền đọc tạm đang mở.

- 2026-12-16T08:46:25+07:00 vyonle/sc203-v38-screen13-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 28.81460 giờ GPU. SHA-256 7fcf7c38f5589043005d63d889c51bb8a98275832fd518591ba17f60ad54998d.

[screen13](../../artifacts/10_extension/v5/post_c3b/screen13/receipt.json) nhận phiên v1 lúc 08:46:28, đã thu và kiểm. Không gắn dữ liệu, không dùng GPU, không có quyền tạm. Worker dùng 20,402 giây CPU trên dữ liệu dựng.

Đến 08:55:23 ngày 16/12, API xác nhận render R26 còn RUNNING. Mã đã khóa phát thông báo sau mỗi 70 đoạn. Đã thấy đủ mốc đến 560. Không coi đây là biên nhận chấm hoàn tất. Không gửi lại, không sao chép log riêng vào Git.

- 2026-12-16T09:16:29+07:00 maitvng/sc203-v38-r21-mean21-r2 · sau kiểm nguồn Val cùng chủ · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 be1bf8e614213a49cd93e2b09a0a9d97a7f8975bfe1e7bf18d772e37fa13ba8f.

- 2026-12-16T09:18:12+07:00 maitvng/sc203-v38-r21-inverse21-r1 · sau kiểm nguồn Val cùng chủ · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 12863f1f908d293d369d6c6cd3ba04f5c14ebfead96763b6ad9e2dc8b26f1917.

Đối chiếu 273 mục và metadata riêng của từng tên. mean21 r2 nhận 09:16:54, inverse21 r1 nhận 09:18:28. Cả hai là v1 riêng tư trên CPU, không internet, cùng một kho Val và sáu nguồn kernel, SHA khớp gói gốc. [Biên nhận căn cứ](../../artifacts/10_extension/v5/post_c3b/r21/service_evidence.json) và [lịch sử từ chối](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json) tách riêng. Kiểm trạng thái lúc 09:20:12–13 xác nhận hai đối chứng và render R26 đều RUNNING. Chưa cấp quyền mới.

Đối chiếu lúc 09:24–09:26 VN. Đã thấy thông báo hoàn thành ít nhất 70 đoạn của từng phiên mean21 r2 và inverse21 r1, vượt qua vị trí lỗi cũ của mean21 r1. Render R26 đã báo hoàn tất phần phổ 560 đoạn và trong khi đọc thông báo đã thấy mốc 483/560 của direct26 ở bước PQ. Chỉ ghi nhận tiến độ. Trạng thái cả ba phiên đều là RUNNING sau khi ngắt quan sát. Hai biên nhận điều phối P đã qua kiểm tra theo lịch sử và điều kiện mới lúc 09:27:59. Chưa có kết luận về chất lượng.

Đã ghi nhận hai phiên mean21 và inverse21 qua đủ 560 đoạn dựng và chấm phổ, tới bước PQ lúc 09:56 VN. R26 có thông báo linear26 tới 243/560. Không suy thời điểm kết thúc từ luồng tạm ngắt. API 10:02:32–34 xác nhận cả ba vẫn RUNNING. Không gửi lại.

- 2026-12-16T10:05:22+07:00 gianghuongtruong/sc203-v38-r27-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 320209f8cda31263dccbd8fc8d5d4befa1be01778ae28059dff7f2b7d1795a20.

R27 nhận 10:05:28, chủ gianghuongtruong. V1 CPU riêng tư không Internet. Kiểm lại kho số R25 đúng chủ, đủ 30 tệp và không cộng tác viên trước gửi và khi giữ [biên nhận](../../artifacts/10_extension/v5/post_c3b/r27/receipt.json). Đã xác minh COMPLETE. Thời gian chương trình 12,167 giây. Không cấp READER hoặc gửi lại. Không cộng thành một biến thể phục hồi.

10:43:11–29 VN. mean21 và inverse21 đã có mốc PQ 363/560 và 423/560. R26 tới blend26 243/560. Đây là tiến độ đã thấy trước khi ngắt luồng. Cả ba vẫn RUNNING khi kiểm API. Tên hai phiên R28 và screen14 chưa có ở hai chủ. Kiểm lại trên từng chủ trước khi lập phiếu.

- 2026-12-16T10:49:34+07:00 vyonle/sc203-v38-screen14-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 28.81460 giờ GPU. SHA-256 56b0d6664cd8a2c1e577b814fd2dc56d89c2e4c99cefc64793959acf104ddb0f.

- 2026-12-16T10:50:01+07:00 gianghuongtruong/sc203-v38-r28-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 8d424455de739962f9395110c2702b341d48480d11310139d7131af531d7b1cb.

screen14 nhận 10:49:36 và R28 nhận 10:50:10 VN. Đã xác minh trực tiếp cả hai phiên riêng tư, v1, CPU, không Internet, không nguồn kernel hoặc cuộc thi. screen14 không gắn dữ liệu. R28 có đúng hai kho gianghuongtruong, một kho R25 ID 14438153 và kho R28 ID 14447960, không cộng tác viên. Kiểm SHA và tải hai gói kết quả đúng một lần. [screen14](../../artifacts/10_extension/v5/post_c3b/screen14/receipt.json) và [R28](../../artifacts/10_extension/v5/post_c3b/r28/receipts.json) đã COMPLETE, lần lượt 4,033 và 65,044 giây trong chương trình. Không có READER tạm.

11:01 VN · inverse21 đã COMPLETE, kiểm đủ 560 đoạn, SHA gói và ba đầu ra. Thời gian trong chương trình 6.051,246 giây. P đủ bốn kết xuất. mean21 r2 đang chạy tại lần kiểm 11:01:25. Chưa cấp quyền cho bốn tài khoản tính khoảng cách.

- 2026-12-16T11:10:07+07:00 hoangan269/sc203-v38-r21-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 89207bec1eddbe3e6cf68be3a1aac5f01087f7eaff23e9b22c207ca09c0629fb.

- 2026-12-16T11:10:18+07:00 hoangan269/sc203-v38-r21-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 e95a7ea6fa7e42bf1c683f9b96f5d2ecf6a8a1385fb1811d4eb8ad93a7da7f9b.

- 2026-12-16T11:11:11+07:00 doanemily/sc203-v38-r21-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 d3e9fd3513862eb43321afa79100164c31ec315aeac627dc790e7093f5aaebdd.

- 2026-12-16T11:11:24+07:00 doanemily/sc203-v38-r21-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 45f12576e585622e982d7a130350211e509da1fe79553829c626543870e6dfa1.

- 2026-12-16T11:13:17+07:00 nthkhanh/sc203-v38-r21-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 93442528a7457cb316aae1e129d1270947493d53e71cc00b641fbd17bfd438b5.

- 2026-12-16T11:13:26+07:00 nthkhanh/sc203-v38-r21-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 6264ab1497c3f2704254ffe73065059ba3f29576d389e1efff25d24f5cd48e01.

- 2026-12-16T11:14:11+07:00 hngnguynqucc/sc203-v38-r21-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 d58e42947dbe4a20df38c944516dd38f8aac93de2da60d8b5d90f082fcfa5ca3.

- 2026-12-16T11:14:21+07:00 hngnguynqucc/sc203-v38-r21-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 123495ca301edda3fe0c5b326c22fafb7e64cfc585d68c4969bb20827e87a4d6.

- 2026-12-16T11:17:40+07:00 maitvng/sc203-v38-r21-summary-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 50fb2120330adb6abf3f7cd4bfcb52f12f20806805e649dd21c2200a8866933b.

P đủ năm kết xuất đã xác minh. Kho embedding 14449144, bốn cặp 0+4, 1+5, 2+6 và 3+7 nhận đúng chủ. Từng READER đã thu hồi, kiểm HTTP 403 ở cả bốn chủ. Lúc 11:15:45 VN kiểm lại từ chủ kho còn 0 cộng tác viên. Đủ tám biên nhận và SHA phần đã gộp vào kho số 14449643. R21 summary nhận 11:17:46, đã xác minh v1 riêng tư CPU, không Internet, đúng toàn bộ tập nguồn trong giao thức.

- 2026-12-16T11:21:19+07:00 gianghuongtruong/sc203-v38-r26-summary-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 dee89d2bae4394e1bdbc1375759f82e95d68e4a9ae849837612a525e6e0b0c4d.

- 2026-12-16T11:25:31+07:00 maitvng/sc203-v38-r23-shape23-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 7878976da809c89ed293082be400624882dcdc6de41f9300a74e896778c16669.

- 2026-12-16T11:26:13+07:00 maitvng/sc203-v38-r23-sum23-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 c69cbe35bea754f952712f25b21024934d05f7977b3d482b0e352e7a8b9bb341.

- 2026-12-16T11:26:50+07:00 maitvng/sc203-v38-r23-log23-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 a919ab7d9ddfa9db160ec2de18c0d8a8d42f4ea48a6783eb3dc4965aad98f652.

- 2026-12-16T11:29:55+07:00 maitvng/sc203-v38-r23-log23-r1 · đối soát sau HTTP 429 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 a919ab7d9ddfa9db160ec2de18c0d8a8d42f4ea48a6783eb3dc4965aad98f652.

R21 summary đủ SHA. R26 xác minh render và summary COMPLETE, dùng hai kho số cùng chủ, 14438153 và 14449861, không có cộng tác viên. R23 sau kết quả T và P được kiểm và phản biện. shape23 r1 và sum23 r1 đã có phiên. [sum23 r1 lỗi trước chấm](../../artifacts/10_extension/v5/post_c3b/r23/failure_sum23.json). [log23](../../artifacts/10_extension/v5/post_c3b/r23/dispatch_hold.json) hai lần bị từ chối, không có ACK, không có phiên. Hai công việc SC203 khác trên chủ CPU được tính vào lần kiểm quota. Chưa mở quyền của R23.

- 2026-12-16T11:45:21+07:00 maitvng/sc203-v38-r23-sum23-r2 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 f9b05a7e85dccf812683b524ac9261e7d46cd1e5a451dc57e96d1116425362a5.

- 2026-12-16T11:47:46+07:00 maitvng/sc203-v38-r23-median23-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 050da3f7aba5fa21dc7b04c41c47dcf0cc3e1c910ea01b63c344c60f472cd740.

Đối soát 12:15 VN ngày 16/12. sum23 r2 nhận lúc 11:45:40, phiên CPU riêng tư v1, trùng nguồn của log23, đã qua điểm lỗi cũ. shape23 r1 và sum23 r2 đều đã ghi 560 đoạn và còn chạy. median23 r1 nhận HTTP 429 lúc 11:47:55, không có Retry-After. Xác minh riêng danh mục, trạng thái và metadata. Không có phiên cho log23, median23 hay plain23. Tổng bốn CPU hoạt động trên chủ, bao gồm hai công việc SC203 khác. Chưa cấp READER. Bốn tài khoản dự kiến cho phần FAD đều không có công việc hoạt động ở lần kiểm 12:02–12:03. Phải kiểm lại từng lần trước khi cấp.

- 2026-12-16T12:28:49+07:00 maitvng/sc203-v38-r23-plain23-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 105f6cfb49af9df8344636ce77895a1086cb7c76298655ce7afdbfaea9b76a8d.

Đã xác minh plain23 r1 nhận lúc 12:29:01, RUNNING lúc 12:29:27, v1 riêng tư đúng SHA và cùng tập đầu vào với log23. Lúc 12:29:43 có năm CPU hoạt động, ba của R23 và hai công việc SC203 khác. Không còn chỗ trống, không gửi tiếp trên chủ này khi chưa giảm tải. Hai phiên đầu đã dựng và đo phổ đủ 560 đoạn, còn chạy PQ. Không có điểm của R23 trong bài.

- 2026-12-16T12:31:13+07:00 gianghuongtruong/sc203-v38-screen15-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 90da6c926f4a4069f69d74039b6f0f711306315b724b8db9ae437e82739af827.

screen15 COMPLETE, v1 CPU riêng tư, không mạng, không kho hoặc phiên gắn kèm. Đã kiểm mã băm và lưu [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen15/receipt.json) cùng [kết quả](../../artifacts/10_extension/v5/post_c3b/screen15/result.json). Không phát sinh quyền. Không gửi lại.

- 2026-12-16T12:42:58+07:00 gianghuongtruong/sc203-v38-screen16-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 ebc7fedcf9ada85213eb4798a82789fee96203449988720efc97211f7f95e20d.

screen16 COMPLETE, một phiên v1 CPU độc lập không mạng. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen16/receipt.json) và [số liệu dựng](../../artifacts/10_extension/v5/post_c3b/screen16/result.json) đã khớp. Không quyền đọc hay kết nối dữ liệu. Không gửi lại.

- 2026-12-16T13:08:12+07:00 maitvng/sc203-v38-r23-log23-r1 · sau kiểm khả năng cấp phiên · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 a919ab7d9ddfa9db160ec2de18c0d8a8d42f4ea48a6783eb3dc4965aad98f652.

- 2026-12-16T13:20:38+07:00 maitvng/sc203-v38-r23-median23-r1 · đối soát sau HTTP 429 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 050da3f7aba5fa21dc7b04c41c47dcf0cc3e1c910ea01b63c344c60f472cd740.

Đối soát 23:47 VN ngày 16/12. Đã kiểm đủ biên nhận và tệp của shape23 r1, sum23 r2, median23 r1 và plain23 r1. log23 r1 đã được cấp sau hai lần từ chối nhưng dừng trước điểm, không có tệp đầu ra. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r23/failure_log23.json). Hai lượt chạy lỗi không báo thời lượng, dự phòng tổng 7.200 giây. Không có quyền R23 tạm thời.

- 2026-12-16T23:53:03+07:00 maitvng/sc203-v38-r23-log23-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 b64dca333bc3c369697db792482a0e469e02a882a78787066f095d88ff70abb7.

log23 r2 ACK 23:53:21 ngày 16/12. Đã xác minh qua API lúc 23:53:48 và 00:00:50, RUNNING, CPU v1 riêng tư, đúng SHA, không Internet, không cấp READER. Không gửi lại.

- 2026-12-17T00:13:06+07:00 maitvng/sc203-v38-r29-render-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 8f8c1286052005d2f5d4c0ae045edf908b1cd3d39e1115d7378c06530b37653b.

R29 render r1 ACK 00:13:37 VN ngày 17/12. API xác minh v1 CPU riêng tư, không Internet, đúng SHA và đầu vào. Kiểm kê 00:18:57–00:19:23 ghi nhận R23 log23 r2 và R29 render r1 RUNNING. Bốn chủ các phần FAD của R23 và chủ tổng hợp R29 đều trống lúc kiểm. Không cấp READER, không gửi trùng. Phải lấy lại kiểm kê và quota trước khi cấp phiên.

- 2026-12-17T00:29:27+07:00 gianghuongtruong/sc203-v38-screen17-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 676c753c211c3be43e299f4cd569cc4f0874c609ad88cb1e6c7b0943881bf779.

screen17 ACK 00:29:30 VN, COMPLETE. Đã kiểm [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen17/receipt.json) và [kết quả](../../artifacts/10_extension/v5/post_c3b/screen17/result.json). Một CPU riêng tư, không nguồn gắn kèm, không Internet, không quyền tạm. Không gửi lại.

- 2026-12-17T01:44:34+07:00 hoangan269/sc203-v38-r23-part0-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 532f7f3b2fcd58dbc0e2407a2c8c3b5cea80869a46da75fa915a3dbcd4040f8c.

- 2026-12-17T01:44:46+07:00 hoangan269/sc203-v38-r23-part4-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 22.99391 giờ GPU. SHA-256 bb6a56525d9551299adc11977170667e0cc41348470046bf53265d09a8445996.

- 2026-12-17T01:45:35+07:00 doanemily/sc203-v38-r23-part1-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 426ed0ab94e142648d2284058066b3428f9e73adb8b73855121adfe73dbc15ef.

- 2026-12-17T01:45:47+07:00 doanemily/sc203-v38-r23-part5-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 25.68390 giờ GPU. SHA-256 a20ade9d9114c922a9d9f53885d7e422d22f1ffa29ea2c702a6eb576da10cc3c.

- 2026-12-17T01:47:47+07:00 nthkhanh/sc203-v38-r23-part2-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 c984f31f6bac7669efde9eb9d4d061caf3e42be72191da3499706262c94e41fa.

- 2026-12-17T01:47:58+07:00 nthkhanh/sc203-v38-r23-part6-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 26.86586 giờ GPU. SHA-256 c730773dbf3c9c47171f7724e19de0de695c91f4f786ed3ed711f9babb7e5d2e.

- 2026-12-17T01:48:40+07:00 hngnguynqucc/sc203-v38-r23-part3-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 704af03871ed62d5a637ba60022c0a80fec77350cf4ca46f47618ce6a20dc85a.

- 2026-12-17T01:48:49+07:00 hngnguynqucc/sc203-v38-r23-part7-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 30.00000 giờ GPU. SHA-256 58a659e0e3eb320af474bbc8db9105e8b4e298e07fd5736e469dbe01d8debb96.

- 2026-12-17T01:54:34+07:00 maitvng/sc203-v38-r23-summary-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 5eddae3119b79cbf50afa6f73531d5bf5013d9edb2903515fc8d800f7bb47d10.

- 2026-12-17T02:01:01+07:00 vyonle/sc203-v38-r31-fit-r1 · GPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 28.81460 giờ GPU. SHA-256 6ee45071bd392b674e3f950f9bb3262a233746bfa727898c79f63b834bafd2fb.

- 2026-12-17T02:12:42+07:00 maitvng/sc203-v38-r31-local-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 1f3aef5c4c50a1d69401923e9db9629084156db7ae103835ab75594ca93fadad.

- 2026-12-17T02:13:37+07:00 maitvng/sc203-v38-r31-joint-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 291e7cec6319426501dcbe8bea2fef61d5506dcca8fa0b9df0c59e6b7527908c.

- 2026-12-17T02:59:36+07:00 gianghuongtruong/sc203-v38-screen18-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 555e0ac8f2327e01a99b3d020db301a8e6838a5fc0cd730c34bb2cb46bf8378d.

- 2026-12-17T03:00:11+07:00 vyonle/sc203-v38-screen19-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 28.66213 giờ GPU. SHA-256 ef4fb8e4d9602f51e60042b5c38df8c8e9338f6e37535fbbfe19fec2173f7f15.

- 2026-12-17T03:30:20+07:00 maitvng/sc203-v38-r32-shared-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 1005eeac64b3a95089401dace73bc07b0a115130b2fbadac077357164a6bdabe.

- 2026-12-17T03:31:52+07:00 maitvng/sc203-v38-r32-separate-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 b6a246c87c7090a89c3d03ab263249bf2d03164691d0ff2dfee56c0e09de30df.

- 2026-12-17T03:59:51+07:00 gianghuongtruong/sc203-v38-r33-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 c1853316966c0352a9bfc55817a92b8f5f91c0ead30e39e81f73699fa1bc9726.

- 2026-12-17T04:09:55+07:00 gianghuongtruong/sc203-v38-r33-r2 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 29.58521 giờ GPU. SHA-256 6c2449b3047f55e8af3e1ccda480a100e93ed9edb4b293808df8733622f478a0.

- 2026-12-17T05:11:38+07:00 maitvng/sc203-v38-r29-summary-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 3c1b93a9426527d823a5626727b980dfbbb6304f484e4261d2088e23aaa366ed. Điều phối e719fc6d54c835729be585e39eb29cdfbd9c35ce40170ee628a8d336356d087a.

- 2026-12-17T05:30:31+07:00 maitvng/sc203-v38-r30-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 2af7fb33a37a1397ec758908c03e10be02767dce8d470169b398650e18a97370. Điều phối e719fc6d54c835729be585e39eb29cdfbd9c35ce40170ee628a8d336356d087a.

- 2026-12-17T05:35:07+07:00 maitvng/sc203-v38-r31-summary-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 3468eb04c19c68c9dc7e1ba40f55a169be9019f474a4186727f7333e04f484df. Điều phối e719fc6d54c835729be585e39eb29cdfbd9c35ce40170ee628a8d336356d087a.

- 2026-12-17T06:01:06+07:00 maitvng/sc203-v38-screen20-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 c216cfe75676f3eb832ae2f4d9ab1579c516960569be6e36e3a4df497b2025c5.

- 2026-12-17T06:44:29+07:00 maitvng/sc203-v38-r34-lapped-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 114ff5bd6b85724431939560c49b572bcdfaa7e210fff12de2f52dc4d662e5bd.

- 2026-12-17T06:45:21+07:00 maitvng/sc203-v38-r34-energy-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 195f03f4458fc61eb0cf22ab65550be5c3760f82fc5ce02386e45b4df750eaa1.

- 2026-12-17T06:46:17+07:00 maitvng/sc203-v38-r34-direct-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 33b977e12f35952d1b48f3bd185758c87cb3c7afcfd0083a384ab0f8ead9eb42.

- 2026-12-17T07:26:45+07:00 maitvng/sc203-v38-r32-summary-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 79e8bc59bb326f3ab9958b53f86dc0d35b03481f7ae25940a627f36f6799f9a7. Điều phối e719fc6d54c835729be585e39eb29cdfbd9c35ce40170ee628a8d336356d087a.

- 2026-12-17T15:41:33+07:00 maitvng/sc203-v38-r34-summary-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 fce87d1f9f4fb87bbdb23da54de9db1ff0eb128a9abc73d0ac810e37d9f2d354.

- 2026-12-17T16:23:24+07:00 maitvng/sc203-v38-r35-fit-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 5ce5af48355e17bd94585e04cb797a336e25bb8d24bffcf6f2d2d8d06d5c2fb1.

- 2026-12-17T16:36:51+07:00 maitvng/sc203-v38-r35-share-r1 · CPU · 0 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 e174281547debd20c10f2f35f2f898995db4081bb0d1cda15f413535ad749dbc.

- 2026-12-17T16:37:44+07:00 maitvng/sc203-v38-r35-linear-r1 · CPU · 1 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 249fe8cf7cdb37332242f0d4d2df94c429ddbbdab6a45f33de3f55abab0bc1eb.

- 2026-12-17T16:38:39+07:00 maitvng/sc203-v38-r35-mean-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 c273ad16fd92924c6c4b46dc99712399bf4520abda1a9635d404b80a9e0a7db6.

- 2026-12-17T17:09:34+07:00 maitvng/sc203-v38-r36-agree-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 da3a8a121850826921858afbb38cd5917c82fd21bd6f6f41d737345965538693.

- 2026-12-17T17:10:33+07:00 maitvng/sc203-v38-r36-uniform-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 53a328738235a6e1a505c82e3342f251c0d0d09a2ef8f8126744eae53fcc34c4.

- 2026-12-17T18:27:53+07:00 maitvng/sc203-v38-screen21-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 37d228fe6834ae4368bed54540ed4a8145c57fd81cdb9f01c46ca61d3722d03d.

- 2026-12-17T18:33:43+07:00 maitvng/sc203-v38-screen22-r1 · CPU · 4 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 09201e3ec78410ac122bfce4db7dd6ffdc31332794789fab13665e9d2658ffe5.

- 2026-12-17T18:52:16+07:00 maitvng/sc203-v38-r35-summary-r1 · CPU · 2 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 b3d9ba7c224f12cdf3f69249196cb9f133bec503d8ddf6bb3518d07681f6ff5c.

- 2026-12-17T18:55:32+07:00 maitvng/sc203-v38-screen23-r1 · CPU · 3 CPU và 0 GPU kể cả hàng đợi. Quota API còn 0.25511 giờ GPU. SHA-256 6c5368f28b8ecc7ec0d8a52ac50d55e69636459ae8945e50afaf0f14dce43708.

# T6 · Seed nào được triển khai?

**Trước khi thử.** Ngẫu nhiên ở khởi tạo và thứ tự batch gây chênh lệch giữa các lần train. Chọn seed theo điểm đẹp nhất sau khi xem Val sẽ làm ước tính lạc quan. Các kết quả về số lần chạy ít ở lĩnh vực khác chỉ là lý do kiểm độ bền, không cho biết phương sai của Hybrid‑V5.

**Phép thử.** Giữ 20261201, báo riêng 20261202 và 20261203 theo cùng split, radar, lịch và quy tắc chọn epoch. Báo trung bình và độ lệch chuẩn mẫu ba seed. Bootstrap ghép cặp theo nguồn đo sai số do chọn nguồn. Ba seed chưa đủ để suy ra xác suất thành công của lần train mới. [Đăng ký](../artifacts/10_extension/v5/post_c3b/r05/confirm_protocol.json)

[Henderson và cộng sự](https://arxiv.org/pdf/1709.06560) · [Agarwal và cộng sự](https://arxiv.org/pdf/2108.13264) · [Bouthillier và cộng sự](https://arxiv.org/pdf/2103.03098)

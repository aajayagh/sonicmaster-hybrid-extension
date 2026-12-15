# Kiểm M3 từ cặp âm thanh phát triển

**Không phát hiện quyết định khác trên 139 quy tắc.** Lượt kiểm trước đây dùng ma trận dựng. Lượt này trích đủ 30 đặc trưng M3 từ 560 cặp đầu vào và teacher của 80 nguồn phát triển. Hai đặc trưng riêng về cấu trúc và điều biến được lấy từ hồ sơ cũ. Chưa có một quan sát xác nhận độc lập nào.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen04/protocol.json) · [đối chiếu gói](../../artifacts/10_extension/v5/post_c3b/screen04/receipt.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/screen04/result.json) · [thiết kế](SELF_REVIEW_SCREEN04_DESIGN.md).

## Đối chiếu sau khi thu

Đã kiểm 19 tệp đầu vào riêng của gói, SHA mã trên Kaggle, biên nhận phiên v1 và khóa tại b5606f9. Kết quả có SHA-256 2a2645a0e9d6ad7b4b82d21e1a5164a0089e84067be22bdaae746bb8d45a057e. Từng cặp được kiểm SHA âm thanh, căn chỉnh và tính lại utility. Tiêu chí là sai lệch tuyệt đối không quá 0,00001, không khác bất kỳ quyết định nào, đủ lô và đủ tám trường hợp kiểm nối tiếp. Không lấy thời gian chạy hoặc sai lệch nhỏ làm bằng chứng thay thế khi có quyết định khác.

| Đại lượng | Phạm vi | Sai lệch tuyệt đối lớn nhất |
|---|---:|---:|
| Giá trị utility đã qua vùng chết | 560 | 5.28991222e-07 |
| Xác suất R0 | 560 | 1.38788491e-07 |
| Xác suất R1 | 560 | 1.05922979e-07 |
| Lô cửa sổ so với từng cửa sổ | 8 × 30 | 7.94728596e-08 |

Không có sai khác mặt nạ. Hai mươi mặt nạ Q và sáu mặt nạ cũ của M3 có đối chiếu từ quyết định lưu trước. Với phần còn lại, quy tắc tham chiếu tái tạo bằng công thức cũ trên đặc trưng lưu trước. Không coi 139 quy tắc là 139 thí nghiệm độc lập.

## Giới hạn

1. Mã băm ma trận mới là 741246a5b8a884a3648e19f7af59a1db4bc05a00ac17602be001d40bf17aeda4. Ma trận thô cũ không có trong hồ sơ V37, nên chưa kiểm được từng phần tử của hai ma trận. Các phép chiếu có thể trùng ngay cả khi đầu vào khác nhau.
2. Cả hai tuyến vẫn dùng chung hàm chuẩn hóa, trích đặc trưng và nhiều quy tắc. Tám mẫu không đủ kiểm hết các trường hợp biên của việc xử lý theo lô. Chưa xác nhận thay đổi thiết bị hoặc độ dài.
3. Mã không tạo lại âm thanh, không chấm chất lượng và không học tham số. Chỉ tái dùng được quy trình trích đặc trưng. Phải tạo lại dữ liệu đầu vào, mặt nạ, khóa thứ tự và kiểm toàn tuyến khi có phương án R3.

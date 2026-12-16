# R33 · Phản biện riêng kết quả ghép lại đối chứng

**Giả thuyết mô tả đạt trên tập phát triển. Giữ nguyên quyết định loại shape23.** Trong 2.284 lượt chênh SSIM không dương sau khi tối ưu lại, 2.224 lượt sẽ có chênh dương khi cố định hỗn hợp gốc. Hỗn hợp cố định có thể khác PQ đích. Không coi nó là đối chứng hợp lệ thay cho phép so đã đăng ký.

[Thiết kế](SELF_REVIEW_R33_DESIGN.md) · [Sửa một chỉ số](SELF_REVIEW_R33_REPAIR.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r33/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r33/receipt.json).

## Có phải đổi công thức khoảng làm đổi kết luận?

Đã kiểm [cả hai phương pháp trên cùng mẫu](../../artifacts/10_extension/v5/post_c3b/r33/gap_intervals.csv). Chênh lệch là SSIM của shape23 trừ SSIM đối chứng. Cùng 80 bản Val, 560 đoạn, 10.000 lượt ghép, seed 42.

| Phép so | Số lượt có nghiệm | Điểm | Phân vị 95% | BCa 95% |
|---|---:|---:|---|---|
| D · trực tiếp với sum23 | 10.000 | +0,000122 | [+0,000010, +0,000234] | [+0,000012, +0,000237] |
| F · giữ cả cặp lẫn tỷ lệ | 10.000 | +0,000136 | [+0,000024, +0,000247] | [+0,000026, +0,000251] |
| E · chỉ giữ hai đầu mút | 5.120 | +0,000136 | [+0,000110, +0,001257] | Không tính |
| M · ghép lại với 188 hệ | 10.000 | +0,000136 | [−0,000212, +0,001042] | [−0,000257, +0,000961] |

Đổi cách tính khoảng không làm đổi dấu cận dưới ở D, F hay M. Chỉ khoảng phân vị của M quyết định theo R23. Khoảng của E có điều kiện, bỏ trống ở 4.880 lượt thiếu nghiệm. Phân vị 95% của chênh PQ khi giữ F là [−0,001208, +0,001200]. Dùng F để so cùng PQ ở mọi lượt là sai.

## Đổi cặp tối ưu có đủ giải thích chênh lệch không?

Đối chiếu [bảng dấu](../../artifacts/10_extension/v5/post_c3b/r33/gap_signs.csv) với [bốn nhóm rời nhau](../../artifacts/10_extension/v5/post_c3b/r33/gap_partition.csv) trong 2.284 lần M không dương.

| Điều kiện theo thứ tự đã khóa | Số lượt |
|---|---:|
| F đã không dương | 60 |
| F dương, E không ghép được PQ đích | 2.208 |
| F dương, E có nghiệm nhưng không dương | 0 |
| F và E dương, chỉ M không dương | 16 |

Có 58 lượt khác cũng thiếu E nhưng đã nằm trong nhóm 60 do F không dương. Không cộng chúng hai lần. Chỉ 16 lượt đảo dấu khi F và E cùng dương có thể quy trực tiếp cho việc mở rộng tập cặp trên cùng mẫu. Với 2.208 lượt, cặp cũ không khả thi, không thể tách riêng việc thay đổi miền ghép khỏi lựa chọn cặp mới.

[Các cặp](../../artifacts/10_extension/v5/post_c3b/r33/gap_optimizers.csv) thay đổi ở 7.995 lượt. Cặp sum23 và median23 xuất hiện 4.854 lượt, gồm 2.247 lượt M không dương. Bảng tần số không liên kết từng cặp với trạng thái E. Không suy ra rằng mọi lần E mất nghiệm đều chuyển sang cặp này. Khi E có nghiệm, 3.114 lượt có mức tăng điểm đối chứng lớn hơn dung sai 10⁻⁹. Không gán mọi thay đổi tên cặp cho tăng điểm thực.

## Có khớp nguồn và thống kê đã đăng ký không?

[Đủ 80 lần bỏ bản](../../artifacts/10_extension/v5/post_c3b/r33/gap_omissions.csv) có M dương. E thiếu nghiệm ở 34 lần. Cặp gốc không bảo đảm có thể so cùng PQ ngay cả khi chỉ bỏ một bản. Các giá trị M bỏ từng bản, giá trị toàn tập, hai cận phân vị và khoảng BCa của D đều tái hiện được. Sai lệch cực đại giữa hai thuật toán tìm biên trên 10.081 vị trí là 1,11 × 10⁻¹⁶. Sai lệch cộng các chênh lệch theo mẫu bằng 0. Không cộng các cận của các khoảng khác nhau.

Phiên r1 lỗi sau ước lượng, không có đầu ra. Kiểm r2 v1 riêng tư CPU không mạng, một kho của chủ, không có cộng tác viên. Mã tệp kết quả trùng biên nhận và bản tải. Worker r2 mất 29,071 giây. Kể cả 180 giây dự phòng cho r1, vẫn dưới một giờ. Đã kiểm riêng [mã lỗi](../../artifacts/10_extension/v5/post_c3b/r33/failure.json), nguồn gốc, phân nhóm, số dòng và các ô trống. Không gửi lại.

## Giới hạn khi đưa vào bài

Đây là chẩn đoán được thiết kế sau khi thấy R23. Mẫu lại có chung 80 bản, không tạo 10.000 quan sát thực độc lập. Kết quả nêu một trường hợp lợi thế khi cố định đối chứng không còn sau ghép lại. Không chứng minh nguyên nhân cảm nhận, độ phủ khoảng, tác dụng trên nguồn mới hoặc hiệu quả của một thuật toán phục hồi khác. Không dùng nó để sửa ngưỡng hoặc chọn V5.

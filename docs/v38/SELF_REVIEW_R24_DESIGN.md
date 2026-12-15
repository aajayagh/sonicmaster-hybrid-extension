# R24 · Tần suất khác nhau giữa các phiên bản của chính một bản thu

**Giả thuyết phát sinh từ R22.** Trên những bản thu có cả hai trạng thái nhãn, phiên bản gắn nhãn stereo có thường giảm sai số độ rộng đồng thời tăng sai số ma trận hơn các phiên bản còn lại của cùng bản thu hay không?

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r24/protocol.json) · [Lập luận và nguồn](../../learn/v38_31_recording_contrast.md) · [Đầu vào](../../scripts/v38/r24_inputs.py) · [Phép tính](../../scripts/v38/r24_worker.py) · [Kiểm biên nhận](../../scripts/v38/audit24.py).

## Phần đã biết và phần chưa kiểm

Đã biết [R22](SELF_REVIEW_R22.md) có 53/81 đoạn ở nhóm stereo và 198/560 trên toàn bộ Val thỏa cặp dấu. Nhóm stereo nằm trong tổng. Tỷ lệ gộp có thể khác vì mỗi bản thu đóng góp số đoạn gắn nhãn khác nhau. Chưa tính chênh lệch trong từng bản khi viết giao thức. Chỉ đối chiếu e100k5 trừ power17, giữ cùng cách tạo kênh tổng trước chỉnh phổ. Dùng sai số độ rộng đo theo R17 có ở tất cả các phiên bản. Tỷ số guard chỉ có trên nhóm con nên không dùng để nối hai nhóm.

- **Một đại lượng chính.** Lấy hiệu hai tỷ lệ trong từng bản thu có đủ hai nhóm. Mỗi bản thu như vậy đóng góp ngang nhau. Resample toàn bộ 80 bản, giữ bảy phiên bản cùng nhau. Bản thu chỉ có một nhóm vẫn ở mẫu và ở đối chiếu gộp. Không tự tạo trạng thái còn thiếu. Báo quy mô của cả ba loại bản thu.
- **Kiểm độ nhạy.** Áp dụng lại biên 0,00001 của R22 cho cả hai thay đổi. So thêm trọng số theo số cặp khác trạng thái. Dùng mẫu số chung 420, xác minh mọi thứ hạng bằng tích chéo nguyên, kiểm các ca dựng trên Kaggle và đối chiếu trực tiếp toàn bộ lượt ghép. Tránh vấn đề chia sớm của [screen11](SELF_REVIEW_SCREEN11.md).
- **Điều kiện diễn giải.** Cận BCa 95% phía dưới và cả 80 lần bỏ một nguồn phải dương, các lượt ghép không được đồng nhất. Cần đạt điều kiện ở cả hai biên để nói kết quả bền tại biên đã chọn. Báo cả trường hợp bất định và thay đổi dấu. Đây là giới hạn mô tả, không phải ước lượng tác động nhân quả của riêng stereo hoặc xác nhận trên nhạc mới.

Giữ nguyên A0, M0-PCM24 và 167 đối chứng của [R17](SELF_REVIEW_R17.md), toàn bộ kết quả FAD đã tính theo embedding ghép và điều kiện chọn. Không thêm phương án, không phát lại âm thanh, không cho phép đề cử. Một CPU Kaggle riêng tư, tắt Internet, không gắn kho, tối đa một giờ. Không cấp quyền tạm. R20 và R21 vẫn được ưu tiên.

# Kiểm thứ hạng khi nhiều tỷ lệ bằng nhau

**Kiểm kỹ thuật sau phát hiện ở [R22](SELF_REVIEW_R22.md).** Không đổi sự kiện, khoảng đã lưu, phép đo khôi phục hoặc quyết định. [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen11/protocol.json) · [Đầu vào](../../scripts/v38/screen11_inputs.py) · [Mã đối chiếu](../../scripts/v38/screen11_worker.py).

## Có những nguyên nhân nào?

- Ở nhóm mang nhãn stereo, trọng số các bản thu khác nhau giữa hai cách gộp. Trên toàn bộ 560 đoạn, mỗi bản có đúng bảy đoạn nên hai tỷ lệ phải bằng nhau về mặt đại số trong từng lượt. Một lỗi ghép theo ID cũng có thể làm sai kết quả. Đòi hỏi khớp cả chín ô mỗi bảng, SHA ma trận trọng số, số nguồn, số đoạn và các cực trị khi bỏ từng nguồn.
- Với tỷ lệ rời rạc, một sai khác cỡ làm tròn có thể đẩy một giá trị bằng ước lượng quan sát sang phía nhỏ hơn hoặc lớn hơn. Trong BCa, mỗi lượt bằng nhau góp một nửa vào xác suất dùng cho hiệu chỉnh độ chệch. Xem [mã gốc](../../scripts/v36/summarize_scores.py). Không được tự đặt dung sai cho việc quyết định hòa sau khi nhìn thấy cận.
- Kiểm độc lập bằng cách quy đồng các mẫu số nguyên trong từng bản thu. Mỗi bản đóng góp từ một đến bảy đoạn, bội chung nhỏ nhất không quá 420. Với nhiều nhất 80 bản được lấy lại, mẫu số không vượt 33.600. Tích chéo nằm gọn trong kiểu nguyên 64 bit. Xếp hạng bằng tích chéo trước khi lấy phân vị và kiểm từng dấu sau khi chia ở bước cuối. Đối chiếu thêm cách chia sớm. Cùng điều kiện cực trị bỏ nguồn, thứ tự và hỗ trợ của giao thức R22.

## Giới hạn diễn giải

Chỉ mở đầu vào riêng đã ghim của R22 trong một phiên CPU Kaggle độc lập, không gắn kho, không mở quyền. Kiểm đủ tám bảng, hai cách gộp, 10.000 lần, seed 42. Không chạy lại bộ chấm, không thay giá trị gốc. Báo khoảng của cả hai cách nếu khác và hạn chế phát biểu chính nếu cận dưới thực sự không vượt một nửa. Không quy nguyên nhân cho làm tròn nếu cách chia sớm không tái lập sai lệch. Không coi kiểm số học là xác nhận khoa học.

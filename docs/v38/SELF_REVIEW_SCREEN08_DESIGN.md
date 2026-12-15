# Kiểm thiết kế screen08 trước khi gửi

**Chỉ kiểm công cụ trên dữ liệu dựng.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen08/protocol.json) · [đầu vào](../../scripts/v38/screen08_inputs.py) · [worker](../../scripts/v38/screen08_worker.py) · [kiểm sau thu](../../scripts/v38/screen08_audit.py).

## Điểm nào chưa được kiểm?

Bốn lược đồ cũ của [screen07](SELF_REVIEW_SCREEN07.md) không có 45 đầu ra trực tiếp của R21. Không chạy lại bốn lược đồ đó. Khóa riêng lược đồ 184 hệ có 139 quy tắc ghép và thử hai cỡ lô 12, 40 nguồn. Vẫn yêu cầu đối chiếu từng hàng và 14 tình huống lỗi ở mỗi cỡ. Kiểm FAD ghép ở toàn bộ 10.000 lượt với mã nguồn đã ghim, seed 42, cùng các lần bỏ nguồn và nhóm. Ngưỡng cực đại 10⁻⁷ áp dụng cho hai FAD và hiệu của chúng. Các con số này dùng để kiểm tính nhất quán số của hai cách thực hiện.

## Có thể hai tổng biên đạt mà phép biến đổi sai hay không?

Có. Trả về chính ma trận ban đầu sẽ luôn giữ hai tổng biên. Vì thế cần nghiệm giải tích không tầm thường. Cho ma trận ban đầu toàn 1 cỡ hai nhân hai. Hai tổng biên buộc ma trận sau cân bằng có hai phần tử đường chéo bằng x và hai phần tử kia bằng 2 − x. Do phép đổi tỷ lệ theo hàng và cột giữ tỷ số tích chéo, x/(2 − x) phải bằng căn bậc hai của tỷ số này trên ma trận đề xuất. So với nghiệm giải trực tiếp. Ngoài ra, trường hợp gần tách rời có thể hội tụ quá chậm. Phép thử cố ý yêu cầu bộ giải từ chối kết quả chưa hội tụ tại giới hạn ban đầu.

Dùng ba ma trận stereo phức dựng riêng. Có trường hợp hai khối tách rời kèm hàng, cột bằng 0, một trường hợp dải động rộng và một ở đúng kích thước hệ số. Kiểm đủ hai biên rồi từng biên riêng trên từng ma trận. Đo lại sai số sau khi nhân bằng độ chính xác đơn, kiểm ô bằng 0 và tích chéo để phát hiện hai kênh bị thay đổi tương đối. Chỉ biên được yêu cầu mới quyết định ở đối chứng một trục. Đã kiểm cả hai hướng trong [kiểm thử hồ sơ](../../scripts/v38/test_screen08.py).

## Hạn chế và quyết định

Đây là thử nghiệm trên mảng dựng, không đo tính nhất quán của STFT sau phép đảo, không kiểm hết mọi dạng tín hiệu và không thay kiểm trên 560 đoạn phát triển. Lỗi sẽ được giữ lại, không sửa tiêu chí của R21. Không cho phép kiểm này đề cử phương pháp. Một CPU riêng, không GPU, không quyền đọc hoặc kho dữ liệu gắn thêm.

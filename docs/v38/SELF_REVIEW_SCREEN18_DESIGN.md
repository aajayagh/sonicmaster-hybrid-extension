# Kiểm riêng thiết kế một bước chỉnh pha chung

**Cho phép kiểm kỹ thuật sau khi đăng ký có trên origin.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen18/protocol.json) · [Lý do và tài liệu](../../learn/v38_45_shared_phase.md) · [Phép xoay](../../scripts/v38/phase_step.py) · [Bộ kiểm Kaggle](../../scripts/v38/screen18_worker.py) · [Kiểm biên nhận](../../scripts/v38/screen18_audit.py).

## Có thực sự thay đổi dạng sóng không?

Với cùng chiều dài, phân tích sau tổng hợp rồi tổng hợp lại phải gần như cho cùng tín hiệu. Đây là một đối chứng âm. Phép xoay phi tuyến dựa trên tương quan với phổ phân tích lại có thể tạo khác biệt. Trường hợp tương quan bằng không không xác định được góc. Đã ấn định giữ nguyên hệ số tại đó. Không đổi số bước theo sai số quan sát được.

| Nhánh | Điều kiện kiểm trước lần tổng hợp cuối |
|---|---|
| fixed | Trùng phổ mục tiêu. Dạng sóng sau khớp mức phải trùng đường trực tiếp cùng chuẩn hóa |
| joint | Xoay cả hai kênh theo góc chung tối ưu đối với phổ phân tích lại đã cố định |
| mirror | Dùng góc đối dấu. Mỗi hệ số dịch chuyển cùng độ dài với joint |
| independent | Mỗi kênh có một góc tối ưu riêng. Cho phép đổi pha tương đối |

Đối với từng ô, kiểm sai số bình phương bằng khai triển tọa độ thực và hai giá trị cực tiểu. Không kiểm bằng cách gọi lại hàm tính góc. Năm trường hợp đại số riêng gồm góc một phần tư vòng, triệt tiêu tương quan, đổi dấu thực, đích bằng không và phổ phân tích lại bằng không. Ở ví dụ triệt tiêu, hai tương quan thành phần khác không và trái dấu. Giữ nguyên pha cho nhánh chung, xoay riêng từng bên cho nhánh independent.

## Điều gì có thể làm sai diễn giải?

- Phép xoay chung bảo toàn tích chéo của hệ số đích trong từng ô. Hệ số đích đã đổi công suất so với phổ đầu vào. Không suy ra bảo toàn ma trận ban đầu theo dải hoặc độ rộng sau xuất.
- Dùng đúng tín hiệu và lệnh dB dựng của [screen16](SELF_REVIEW_SCREEN16.md). Mốc ma trận ở đây là phổ **đã đổi mức**. Không so trực tiếp các con số sau xuất giữa hai phép kiểm. Khớp RMS, cắt đỉnh và lượng tử hóa vẫn có thể ảnh hưởng kết quả.
- Có 12 tín hiệu và bốn nhánh, gồm ca dài 1.320.960 mẫu mỗi kênh. Mọi ô phải đạt trần kỹ thuật đã ghi. Đổi kênh kiểm toàn bộ đường phân tích, chỉnh pha, tổng hợp và khớp mức. Độ dịch dạng sóng và hai khoảng cách sau xuất chỉ dùng mô tả. Nếu góc hầu như không thay đổi, chưa có lý do thử trên Val chỉ vì qua kiểm kỹ thuật.
- Một CPU Kaggle riêng, tối đa một giờ, không đính kèm dữ liệu, không Internet, không mở quyền. Phép kiểm không cung cấp số đo trên nhạc, không tạo thêm lựa chọn V5. Một vòng phát triển nếu có vẫn phải đăng ký riêng và giữ ưu tiên xét project29 rồi joint31. Không đổi các lịch sử đã chốt.

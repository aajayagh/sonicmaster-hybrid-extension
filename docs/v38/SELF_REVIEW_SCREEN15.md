# Giữ hình ảnh stereo trên hệ số dựng

**Đạt kiểm tra đại số trước tổng hợp. Chưa có bằng chứng cải thiện âm thanh.** [Thiết kế](SELF_REVIEW_SCREEN15_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen15/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen15/receipt.json) · [Sai số từng ca](../../artifacts/10_extension/v5/post_c3b/screen15/result.json).

## Lượt kiểm riêng

Đã đối chiếu đăng ký a6f5cd0 ở origin trước gói CPU, biên nhận phiên v1 riêng tư, mã băm chương trình, bộ ca, số đầu ra và thời gian. Một CPU không mạng, không dữ liệu, không quyền mới. Đủ 15 trường hợp và bác 8 đầu vào lỗi, seed 42. Kiểm lại từng cờ, gồm cả trường hợp không cho phép hệ số hằng hoặc trả nguyên đề xuất.

| Đại lượng kiểm | Sai lệch lớn nhất, làm tròn lên | Mức đã khóa |
|---|---:|---:|
| Tổng năng lượng so với đề xuất | 4,45 × 10⁻¹⁶ | 10⁻⁸ |
| Ma trận phổ phức chuẩn hóa so với ban đầu | 5,46 × 10⁻¹⁶ | 10⁻⁸ |
| Đối chiếu QR và chia đôi | 5,56 × 10⁻¹⁴ | 10⁻⁸ |
| Đổi thứ tự ô | 5,58 × 10⁻¹⁴ | 10⁻⁸ |
| Ép hệ số biên độ về float32 | 4,87 × 10⁻⁸ | 10⁻⁶ |

Ba nhóm mất hạng đưa ra các kiểm tra khác nhau. Với tín hiệu mono, ngược pha hoặc lệch vuông pha cố định, hạng sau khi trừ trung bình bằng 0 và giữ được đề xuất. Ca chỉ có trái hoặc phải trong mỗi ô cho hạng 1 và co đúng 0,75. Cặp thực có hạng 2. Trong ca phức khuếch tán và ca rộng hạng 3, hệ số không hằng và đã thay đề xuất. Không coi một bộ sinh ngẫu nhiên là đại diện cho nhạc.

## Giới hạn của phép kiểm

Khoảng cách với ma trận ban đầu không cho biết ma trận đó đúng đến đâu so với tín hiệu sạch. Hơn nữa, STFT nghịch, chuẩn hóa mức, cắt đỉnh và lượng tử hóa vẫn có thể làm sai quan hệ vừa giữ. Thay đổi rất bé ở ô gần mất hạng có thể gây co cả dải. Phải kiểm riêng sau vòng phân tích lại và so với hệ số hằng theo dải. Chưa quyết định ứng viên hoặc mở nguồn mới.

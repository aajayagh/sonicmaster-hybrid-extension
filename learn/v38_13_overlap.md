# Độc lập theo bản thu, nghệ sĩ và cửa sổ

Các nguồn trong Val tách khỏi train theo source_id. Không thể dùng điều đó để khẳng định hai nhóm khác nghệ sĩ. Không loại nguồn đã chấm. R3 cần quy tắc chặn trùng trước khi hình thành tập, không xem điểm để chọn người biểu diễn hay bài nhạc.

- [Wang, 2003, §2.1–2.3](https://www.ee.columbia.edu/~dpwe/papers/Wang03-shazam.pdf) dùng cực đại cục bộ trong phổ và các cặp mốc có khoảng thời gian tương đối. Nhóm khớp cùng độ lệch giúp phát hiện cùng bản ghi khi đoạn cắt dịch thời gian.
- [Six, Panako, 2022, Summary và Statement of Need](https://doi.org/10.21105/joss.04554) đề cập truy hồi cả khi tốc độ hoặc cao độ thay đổi. Dấu vân tay dựa trên căn khớp dịch đơn thuần không phủ hết trường hợp này.
- [Akesbi, Desblancs và Martin, 2023, abstract](https://arxiv.org/abs/2310.13388) phân tích nhận dạng bằng đỉnh phổ trước biến đổi. Trước khi dùng kết quả âm để loại trừ trùng, cần kiểm đối chứng dương có nhiễu, sai lệch thời gian và thay đổi mã hóa.
- [Cortès-Sebastià và cộng sự, 2025, abstract](https://arxiv.org/abs/2506.21086) nghiên cứu tính bền với thay đổi tốc độ. Không suy ra độ nhạy của bộ lọc nội bộ từ số liệu của họ.

[V37](../scripts/v37/overlap.py) đã có so khớp cửa sổ trượt ngoài phép băm PCM. Giới hạn còn lại là độ phủ của crop 5 giây, lần thu khác, bản phối khác hoặc đoạn trùng ở ngoài vùng đã có. Giữ kiểm metadata và tín hiệu độc lập, lưu trường hợp thiếu thông tin. Không tải hai tập khóa để điền khoảng trống.

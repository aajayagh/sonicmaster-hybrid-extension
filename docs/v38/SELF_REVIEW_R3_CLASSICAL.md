# R3 · Đánh giá hồ sơ MusicNet, Musopen, URMP và MedleyDB 2.0

**Chưa chọn nguồn xác nhận.** [Danh mục và quyền](../../learn/v38_35_classical_registers.md) · [Mã kiểm](../../scripts/v38/r3_classical.py) · [Biên nhận](r3_classical.json) · [SHA tài liệu gốc](source_checks.csv).

## Có thể trộn hai kho nhạc để tăng số bản độc lập không?

Đã kiểm 330 ID của MusicNet bằng MD5 do Zenodo công bố. Tất cả có trường thời lượng ít nhất 30 giây. Có 121 tên tác phẩm, 32 nhãn nguồn và 156 bản piano solo. Trường nguồn có thể là nghệ sĩ hoặc kho lưu trữ. Không có cột riêng cho số kênh, quyền từng bản hoặc mã băm bản thu.

Bộ Musopen có 145 tệp gốc gắn nhãn FLAC, 145 MD5 và 145 SHA-1 khác nhau. Chỉ có bốn chuỗi ghi công nghệ sĩ, tương ứng 58, 32, 29 và 26 tệp. Tên nghệ sĩ ở một nhóm 26 tệp trùng trường nguồn của 80 bản MusicNet. Có 36 dòng MusicNet ghi đúng chuỗi “Museopen” sau khi bỏ phân biệt hoa thường và không có dòng ghi đúng “Musopen”. Chưa có căn cứ đổi tên rồi gộp các dòng. Không suy ra bất kỳ số bản trùng âm thanh nào.

So khớp chính xác tên đã chuẩn hóa với 500 tựa và các tên nghệ sĩ đã kiểm của 494 nguồn SC203 không cho giao nhau trong các trường đã xét. Sáu nguồn SC203 vẫn thiếu ghi công. Không có bằng chứng âm học về tính độc lập của hai kho với SC203, MAESTRO r05, EXT hoặc với nhau.

## Giới hạn quyết định

1. MusicNet cung cấp nhãn CC BY 4.0 ở hồ sơ Zenodo. Không có xác minh quyền từng bản và chưa thấy bằng chứng các bản giữ hai kênh phân biệt. Không tính số nghệ sĩ từ tên kho.
2. Musopen có chỉ dấu ở cấp bộ. Không có thông tin từng tệp về số kênh, tần số mẫu hoặc quyền trong danh mục đã kiểm. Cỡ mẫu tính theo tệp có thể che lặp lại cùng nghệ sĩ.
3. Tài liệu URMP nêu rõ tệp mono. Không dùng cho xác nhận stereo. Truy cập MedleyDB 2.0 Audio bị hạn chế. Không gửi yêu cầu, đăng ký hoặc mời người.
4. Đây là kiểm metadata. Không tải nhạc, đo chất lượng, chọn cửa sổ hoặc sinh suy hao. Các phân tích bổ sung sau này cần khóa trước điều kiện phân tách, quyền, phát hiện giọng và mức bao phủ. Không thay các yêu cầu độc lập R3.

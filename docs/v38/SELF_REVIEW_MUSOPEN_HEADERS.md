# Đối chiếu tiêu đề Musopen trước khi cân nhắc dùng cho R3

**145 tiêu đề đều khai báo hai kênh, 24 bit. Chưa có tập xác nhận.** [Phạm vi cũ](SELF_REVIEW_R3_CLASSICAL.md) · [Nguồn và chuẩn](../../learn/v38_39_musopen_streaminfo.md) · [Mã kiểm](../../scripts/v38/musopen_format.py) · [Tổng hợp](musopen_format.json).

## Trường nào thực sự được đọc?

Đã kiểm tất cả tệp FLAC gốc trong danh mục được ghim. Mỗi phản hồi 206 chỉ dùng phần từ byte 0 đến hết byte 41, gồm dấu hiệu tệp, tiêu đề và khối STREAMINFO. Không đọc khung âm thanh, không giải mã, không cắt đoạn, không chọn mã cho R3. Bộ kiểm từ chối phản hồi toàn tệp, sai khoảng, nén hoặc chuyển hướng ngoài kho trước khi đọc thân phản hồi.

Kiểm riêng bằng cách tách chuỗi bit theo độ dài 20, 3, 5 và 36. Kết quả khớp bộ đọc ban đầu và dấu băm danh sách tiêu đề. Có 58 trường hợp khai báo 44.100 Hz và 87 trường hợp 48.000 Hz. Cả 145 khai báo thời lượng ít nhất 30 giây. Không có bản nào khai báo 32 bit như phần mô tả chung của kho. Chưa biết độ sâu bit khi thu.

## Có đủ cơ sở để dùng các bản này không?

Có 145 MD5 khai báo khác nhau và không có trường toàn số 0. Chưa kiểm MD5 trên PCM. Hai kênh có thể giống nhau. Không suy từ mã băm riêng ra độc lập khi đổi độ dài, mức âm, lấy mẫu hoặc phiên bản tác phẩm. Bốn chuỗi nghệ sĩ và giao với MusicNet trong [danh mục](r3_classical.json) vẫn hạn chế độ đa dạng.

Chưa kiểm được quyền từng bản hoặc trùng âm thanh với lịch sử. Không tự chuyển tần số mẫu, không phát hành lại và không nhận là đã đủ dữ liệu. Chỉ khi có ứng viên qua R2 mới cân nhắc giao thức xác nhận đã khóa với điều kiện chọn nguồn và phép thử độc lập.

# screen20 · Phản biện trước khi thử phép chiếu stereo theo thời gian

**Chỉ cho phép kiểm tra kỹ thuật trên tín hiệu dựng.** Chưa có kết quả. Không mở vòng đo trên bản thu. [Suy luận và tiền lệ](../../learn/v38_49_local_stereo.md) · [Mã chiếu](../../scripts/v38/lapped_stereo.py) · [Mã đo](../../scripts/v38/screen20_worker.py) · [Kiểm biên nhận](../../scripts/v38/screen20_audit.py).

## Có đang lặp R12, R29 hoặc R32?

R12 giữ nguyên trạng thái kỹ thuật. Ở đây không chuyển cấu trúc từ bản khác. R29 khóa ma trận phức theo dải trước tổng hợp. R32 thay đổi pha theo một bước phản hồi. Ở đây ràng buộc là tích vô hướng thực của hai kênh theo thời gian sau dựng. Không dùng teacher, mạng hay nhãn. Kiểm đúng đại lượng yếu hơn này chưa trả lời liệu phương pháp có lợi cho nghe nhạc. Đặc biệt không thể lấy tỷ lệ clipping ở tín hiệu quá tải làm thước đo lỗi thuộc tính clip của nhóm.

## Làm thế nào để bác bỏ cơ chế?

Giữ đúng 12 ca, thứ tự bộ sinh seed 42 và đề xuất free của [screen16](SELF_REVIEW_SCREEN16.md). Ba nhánh là giữ năng lượng sau quay, giữ Gram không quay và giữ Gram sau quay. Khối dài 512 mẫu theo bước STFT đã dùng, phần dư nối vào khối cuối. Quay cặp từ biên ra mỗi bên 256 mẫu với góc tuyến tính lấy tại tâm từng mẫu. Biên ngoài giữ nguyên. Kiểm cả chiều dài chia hết và có dư. Hoán đổi kênh ở hai đầu vào trực tiếp của bộ chiếu, không diễn giải là kiểm lại toàn bộ quá trình tạo đề xuất.

- Năm phép thử nhỏ tách hướng quay của nhân tử cực, nguồn im, đích im, nguồn hạng một và đích thiếu hạng. Ngưỡng hạng nguồn 10⁻¹² theo trị lớn nhất. Nếu trị nhỏ nhất cần dùng của TBᵀ không vượt 10⁻¹²‖Y‖_F‖T‖_F, trả Y và đếm. Đích im với nguồn khác 0 cũng trả Y. Nguồn im luôn ra im. Nhánh năng lượng không cắt hạng.
- Từng khối kiểm năng lượng và đích tối ưu bằng công thức vết và định thức hoặc bất đẳng thức Cauchy–Schwarz. Chỉ loại khối trả Y do suy biến khỏi kiểm tối ưu, vẫn xét sai số và kiểm giữ nguyên. Mẫu số có sàn cho khối gần im. Kiểm Gram toàn sóng và cục bộ ở đúng tọa độ phân tích với hai nhánh ma trận. Không yêu cầu Gram cho đối chứng vô hướng.
- Yêu cầu 5 phép thử và 36 ô đều qua. Ngưỡng 10⁻⁶ cho đảo quay, tối ưu, năng lượng và Gram, 10⁻⁵ cho đổi kênh và đồng nhất. Tín hiệu noise và wide phải thay đổi trên 10⁻⁵ theo chuẩn tương đối và không dùng dự phòng. Im phải giữ im. Quá tải phải có mẫu bị chặn ở mọi nhánh. Sai số PCM24 tối đa 2⁻²² so với float32 đã chặn. Đo riêng độ lệch Gram sau xuất, không dùng để xếp hạng. Một lỗi giữ cơ chế ở trạng thái kỹ thuật.

## Chi phí và giới hạn

Phần chiếu gồm hai SVD mỏng tối đa hai cột mỗi khối, các phép nhân với ma trận tối đa 2×2 và một lượt quay rồi đảo. Với hai kênh cố định, số phép tính và bộ nhớ theo lô tăng tuyến tính với số mẫu. Một mảng hai kênh float64 dài 1.320.960 mẫu chiếm khoảng 20,2 MiB. Phát sinh nhiều mảng tạm và chi phí STFT của đề xuất, chưa đo đỉnh RAM. Một CPU riêng tư tối đa một giờ, không Internet, không nguồn dữ liệu hay kernel đính kèm, không cấp quyền. Không đo trên Mac. Dù qua mọi kiểm tra vẫn cần giả thuyết, đối chứng và đăng ký riêng trước khi dùng bản thu.

# Phản biện riêng về bộ Chopin

**Chưa đủ bằng chứng cho R3.** [Biên nhận](chopin_catalog.json) · [Nguồn](../../learn/v38_59_opus_fields.md) · [Mã](../../scripts/v38/chopin_catalog.py) · [Kiểm thử](../../scripts/v38/test_chopin_catalog.py).

## Có thể dùng tên tệp làm định danh tác phẩm không?

Kiểm 214 FLAC gốc, 213 có thời lượng công bố từ 30 giây. 214 bộ ba số byte, SHA-1 và MD5 khác nhau trong bản kê. Không mở hoặc kiểm mã băm âm thanh thực. Sáu khả năng cần tách ra khi đọc mã Op. trong tên tệp và tiêu đề.

| Trường hợp | Tệp |
|---|---:|
| Khớp số tác phẩm và số thứ tự | 123 |
| Cùng số tác phẩm, cả hai thiếu số thứ tự | 32 |
| Cùng số tác phẩm, một bên thiếu số thứ tự | 1 |
| Khác số tác phẩm hoặc khác số thứ tự | 4 + 10 |
| Chỉ tiêu đề có số tác phẩm | 4 |
| Hai trường đều không đọc ra số tác phẩm | 40 |

Hai cách tách mã, một theo biểu thức đầy đủ và một dò riêng phần đứng sau Op., cho cùng 4 và 10 mâu thuẫn. Trong 16 chuỗi ghi nghệ sĩ có hai cặp gần giống. Số lượt là 30 và 11 ở cặp thứ nhất, 4 và 3 ở cặp thứ hai. Đây là tín hiệu cần tra cứu. Không cộng gộp thành số người.

## Nếu bỏ qua tên tệp sẽ mất cờ nào?

Đối chiếu toàn bộ 110 bản MAESTRO đã chạm, 18 có trường tác giả ghi Chopin, 17 đọc ra mã Op. Theo cùng số tác phẩm có 173 cặp giữa 53 tệp và 16 bản lịch sử. Trong đó 113 cặp từ r05 và 60 từ C5. Khi yêu cầu thêm số thứ tự tường minh, có 14 cặp từ tên tệp, 13 cặp từ tiêu đề và 13 cặp xuất hiện cả hai nơi. Hợp có 11 tệp và 13 bản lịch sử. Cặp lệch liên quan Op. 28. Tên tệp ghi số 24, tiêu đề ghi số 21 và bản lịch sử gộp số 15 với 24. Không lấy mã từ trường nào làm sự thật. Hai mức đếm cùng là cờ chứ chưa xác nhận trùng âm thanh.

Không thấy tiêu đề hay chuỗi ghi nghệ sĩ khớp chính xác theo chuẩn hóa của kiểm kê cũ trên 420 bản học và 80 bản phát triển. Sáu bản thiếu ghi công. Cách kiểm này bỏ sót tên khác nhau, tên nhóm hay nghệ danh và không đủ để chứng minh độc lập.

## Kiểm tra quyền đến đâu?

PDF 28 trang khớp cả số byte lẫn MD5 và SHA-1 trong kho. Đã xem ảnh bìa và trang cuối, kiểm mục lục và tra toàn văn bản trích xuất. Nhãn CC0 xuất hiện ở bản kê chung. Không có trường rights hoặc licenseurl có nội dung ở 214 bản FLAC. Điều này không chứng minh các bản bị cấm dùng. Cần nguồn có thẩm quyền nối bản phát hành với từng bản ghi. Trang Musopen và Kickstarter trả 403 ở lần tra này. Không suy ra tình trạng quyền từ lỗi HTTP.

Chưa đủ bằng chứng quyền, trùng âm học hoặc khả năng tách các lần thu. Không chọn danh sách từ 213 dòng có đủ thời lượng. Cần xác nhận xuất xứ và quy tắc kiểm trùng trước khi sinh tập độc lập. Giữ nguyên quyết định R2.

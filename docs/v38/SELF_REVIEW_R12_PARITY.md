# Phản biện riêng về lỗi kỹ thuật R12

**Giữ bước tính FAD và kết luận khoa học cho đến khi mọi hàng đạt ngưỡng đã khóa.** [Giao thức gốc](../../artifacts/10_extension/v5/post_c3b/r12/protocol.json) · [Bổ sung quy trình sửa lỗi](../../artifacts/10_extension/v5/post_c3b/r12/repair.json). Không thay cách chọn ứng viên hay quy tắc SSIM cùng PQ.

## Chứng cứ và phạm vi

Mỗi nhánh đủ 560 ID, 80 nguồn. Mặt nạ và phép thử đồng nhất đều qua khi kiểm riêng. Khi có đủ bốn hồ sơ, đối chiếu trường target với joint như mã gộp. Mọi giá trị ở uncertain khớp joint. Oriented và uniform có target giống nhau, với đúng 7 ID mỗi nhánh vượt ngưỡng tương đối 10⁻⁶ so với joint. Các trường hợp này chỉ liên quan đến điều kiện khóa mức can thiệp giữa máy. Bản ghi 1689626_deg7 và 2092930_deg3 có target nhỏ nên sai khác tuyệt đối nhỏ vẫn có thể tạo tỷ số lớn. Hai máy cho cùng một cụm không đủ chứng minh nguyên nhân là loại CPU. Không suy từ sai khác này ra sai khác PQ hoặc SSIM.

## Vì sao chỉ sửa 14 hàng

Không chọn lại reference sau khi thấy kết quả. Trong summary12, chuẩn đã định trước là joint. Danh sách lỗi được xác định bằng đúng mẫu số có sàn 10⁻²⁰. Không có truy vấn chất lượng nào để xác định hàng lỗi. Đủ 2.226 hàng hợp lệ phải được giữ nguyên. Bảo lưu bốn phiên gốc. Không loại bất kỳ ID khỏi phân tích.

Trên chủ gốc, dùng lại nguyên các tệp mã trong gói kết xuất đã đăng ký và thêm trình điều phối riêng cho các hàng chưa hợp lệ. Không ép trường target bằng số từ máy khác. Dựng lại đúng hai đối chứng trên bảy đoạn, kiểm đủ các giá trị với joint trước mọi lệnh chấm, giữ sai số 10⁻⁶. Nếu một giá trị trượt thì không chấm đoạn nào trong lượt đó. Chỉ tiếp tục sau khi biên nhận xác nhận không có điểm mới, tối đa ba lượt kỹ thuật đã quy định. Không xem điểm để chọn máy hoặc chọn bản vá.

## Ảnh hưởng đến kết luận

Giữ cùng hàm chấm và phiên bản. Thứ tự ID trong tập con giữ nguyên nhưng nhóm tính theo lô của bảy đoạn có thể khác lô ban đầu, cần nêu giới hạn này trong báo cáo. Không thể xem lần sửa là xác nhận độc lập hoặc giấu bằng chứng ban đầu. Chỉ được dùng bản đầu tiên vượt kiểm tra. Không có quyền chia sẻ nào ở bước sửa. Trước khi tính FAD, kiểm từng SHA và các hàng giữ nguyên, tách đường dẫn đã sửa khỏi thư mục chứng cứ ban đầu. Gộp trên Kaggle bằng chính các worker và bộ so sánh đã đăng ký. Nếu không sửa được thì công bố trượt kỹ thuật và tiếp tục hướng khác.

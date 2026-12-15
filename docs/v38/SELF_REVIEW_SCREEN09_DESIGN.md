# Kiểm thiết kế ghép sai số thuộc tính cho các tập có số mẫu khác nhau

**Chỉ dùng nhãn và sai số dựng.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen09/protocol.json) · [mã kiểm miền](../../scripts/v38/attribute_panel.py) · [các trường hợp thử](../../scripts/v38/screen09_worker.py) · [kiểm sau thu](../../scripts/v38/screen09_audit.py).

## Vì sao không thể chỉ ghép một bảng số?

[Bộ chấm](../../scripts/extension/a1_followup_score.py) chỉ ghi sai số hữu hạn cho thuộc tính đang áp dụng. Một đoạn chỉ có vang sẽ không có hàng sai số cho 15 thuộc tính. Một đoạn mang nhãn nhưng thiếu sai số cần được báo riêng. Nếu điền 0 chung, hệ có lỗi tính toán có thể được thưởng. Nếu xác định số mẫu từ số kết quả còn lại, cánh bị thiếu còn có thể không đủ mẫu để kiểm. Giá trị 0 thực vẫn hợp lệ.

Mỗi quyết định và thứ tự đoạn phải được khóa từ trước. Bảng lỗi được gắn với mã quyết định, nguồn, nhãn, cánh và từng mã đoạn. Đọc nhãn duy nhất trong khâu đánh giá. Kiểm hàng thật và hàng mong đợi có chính xác cùng tập trường. Sai số không hữu hạn, âm, kiểu Boolean hoặc thừa trường đều bị từ chối. Từng luật dùng lại đúng quyết định áp dụng cho dạng sóng. Không lựa chọn theo sai số.

## Các tình huống có thể làm sai kết luận

- Lô 12 hoặc 40 nguồn, bảy phiên bản trên mỗi nguồn, dùng ba lược đồ của R18, R20 và R21. Tạo trật tự khác nhau cho từng bảng gốc. Đối chiếu mọi hệ và 15 thuộc tính bằng phép duyệt riêng theo khóa. Không mở nội dung của bất kỳ tập phát triển hoặc xác nhận nào.
- Trường hợp có 0, 9 và 10 đoạn. Đúng 10 đoạn và tỷ số 0,05 phải đạt quy tắc. Một nhóm gồm 14 đoạn của hai nguồn với sai số đầu vào chỉ nằm trên một nguồn. Khi bỏ nguồn ấy tỷ số không xác định. Một nhóm có bảy đoạn của một nguồn, không có cổng hợp lệ. Giữ số mẫu đầy đủ khi đánh giá độ nhạy.
- Dùng hệ đề xuất của từng lược đồ và một luật theo đoạn. Đối chiếu tính trên từng đoạn với cách cộng theo nguồn trước khi lấy mẫu, dùng cùng bộ trọng số đã ghim. So cả khoảng khi ước lượng được, số lần mẫu số bằng 0 và từng lượt bỏ nguồn. Chín lỗi cố ý phải bị từ chối, trong đó có trường hợp đổi nhãn và mẫu số toàn tập bằng không.

## Hạn chế

Hai phép tính dùng cùng hàm sinh trọng số và phương pháp lập khoảng. Không kiểm độ phủ của khoảng hay sự chính xác của nhãn trong thực tế. Mọi bất định về giọng hát và quyền sử dụng vẫn phải giải quyết trước một giao thức xác nhận. Chưa thay hàm chấm của các vòng R2. Không cho phép kiểm này thay đổi quyết định của bất kỳ vòng nào.

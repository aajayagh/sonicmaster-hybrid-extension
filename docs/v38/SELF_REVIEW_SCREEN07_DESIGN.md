# Phản biện thiết kế screen07 · Liên kết điểm và FAD

**Phạm vi là kiểm mã.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen07/protocol.json) · [danh sách giả định](../../scripts/v38/screen07_inputs.py) · [ghép theo mã đoạn](../../scripts/v38/panel_join.py) · [worker](../../scripts/v38/screen07_worker.py) · [kiểm biên nhận](../../scripts/v38/screen07_audit.py). Không có âm thanh, điểm thật, thiết kế ứng viên mới, hồ sơ nghệ sĩ hoặc dữ liệu xác nhận. Tên hệ dùng để kiểm lược đồ. Chưa chọn phương pháp.

## Có gì chưa được kiểm ở các vòng trước?

[screen03](SELF_REVIEW_SCREEN03.md) và [screen04](SELF_REVIEW_SCREEN04.md) kiểm phần tạo quyết định, [screen06](SELF_REVIEW_SCREEN06_DESIGN.md) dự kiến kiểm phần đặc trưng còn lại. Chưa kiểm các bảng điểm và embedding được xuất theo thứ tự khác nhau từ nhiều worker trên một lô có kích thước thay đổi. Nếu ghép theo vị trí, có thể gắn kết quả của bản thu khác dù đủ số hàng. Dữ liệu phát triển cũ được kiểm theo thứ tự cố định. Phép kiểm này phục vụ lô tương lai và không thay các kết quả đó.

## Dữ liệu dựng và bằng chứng cần có

- Bốn lược đồ lấy từ R17 với từng ứng viên, R18 và R20. Hệ thứ hai trong cùng vòng R17 không xuất hiện trong lược đồ của ứng viên thứ nhất. Mỗi lược đồ kiểm hai kích thước 12 và 40 nguồn, bảy mã đoạn mỗi nguồn theo thứ tự đan xen. Đủ cả trường hợp số nhóm bằng số nguồn và chia thành 20 nhóm. Có mặt nạ luôn dùng A0 và luôn dùng hệ giữ lại. Các mặt nạ tạo ngẫu nhiên, không sử dụng sai số hay nhãn.
- Mỗi bảng trực tiếp được xáo hàng riêng. Kiểm mã gói, mã lô, thứ tự, danh tính hệ và băm dữ liệu trước khi ghép. Từng kết quả phải khớp từng hàng với phép chọn trực tiếp theo đoạn. Có 14 trường hợp sai phải bị từ chối, gồm ghép bảng khác, đổi nguồn, thiếu dòng, dùng mask số nguyên, thay người nhận, đổi tên hệ và đảo hàng dữ liệu, sai bề rộng hoặc dữ liệu không hữu hạn. Thử nghiệm không đảm bảo chống giả mạo biên nhận, cần giữ SHA độc lập từ lúc xuất.
- FAD cũ nén hàng sạch trùng nhau và làm việc với tích Gram. Đối chiếu bằng cách lặp từng hàng theo số lần lấy nguồn. Nếu X và Y là hai ma trận đã trừ trung bình, viết X = Qx Rx và Y = Qy Ry qua QR rút gọn. Các thừa số trực chuẩn không thay giá trị kỳ dị khác không của X Yᵀ. Tổng trị kỳ dị của Rx Ryᵀ thay được tổng trị kỳ dị của X Yᵀ. Hai vết hiệp phương sai lấy từ bình phương chuẩn Frobenius của hai thừa số R, cùng mẫu số n − 1. Đối chiếu cả hai giá trị FAD và hiệu của chúng ở điểm gốc, 10.000 lượt bootstrap và các lần bỏ nguồn hoặc nhóm. Dữ liệu dựng có một trường hợp suy hạng.
- Phép kiểm đòi sai lệch tối đa không quá 10⁻⁷, đủ mọi trường hợp, đúng toàn bộ mã quyết định. Không được bỏ lượt hoặc đổi giới hạn. Không sử dụng cờ kỹ thuật này thay cho phép so ghép hoặc xác nhận độc lập.

## Giới hạn

Lệnh giải QR và SVD có thể sử dụng cùng thư viện đại số. Trường hợp dựng kiểm sự tương thích giữa hai công thức ở số chiều thấp và quy tắc sắp thứ tự các hàng. Nó không chạy CLAP, không đo cảm nhận, không kiểm soát sai số suy luận ở kích thước thật và không chứng minh hai tập độc lập. Cần kiểm tiếp mọi đầu ra khi có ứng viên, bao gồm nguồn gốc CLAP, điểm riêng, trường lỗi có điều kiện và thứ tự lô. Một phiên CPU riêng tư tối đa một giờ, không cấp quyền hoặc gắn nguồn. Không gửi lại lần thành công.

## Kiểm riêng sau lỗi phiên đầu

[Biên nhận r1](../../artifacts/10_extension/v5/post_c3b/screen07/failure.json) xác nhận lỗi trước khi hoàn tất trường hợp dựng đầu tiên. Khi thêm mã định danh để không ghép nhầm lô, nhánh trả hệ trực tiếp cũng bị thêm một phần tử. Kiểm so khớp chính xác với từng hàng ở dòng 88 của worker phát hiện lỗi. Không có đầu ra, không có FAD hoặc hệ thật nào được chấm.

[Bản sửa kỹ thuật](../../artifacts/10_extension/v5/post_c3b/screen07/repair.json) giới hạn thay đổi ở hàm resolve. Giữ mã lô trong bộ chứa của align, trả đúng mảng ở nhánh trực tiếp và chỉ import NumPy ở nhánh dùng mặt nạ. Kiểm mới dùng hai đối tượng nhận diện riêng cho A0 và M0, buộc kết quả là chính đối tượng đầu vào và từ chối mã lô khác. Dữ liệu dựng, khóa vị trí, hạt giống, tiêu chí và toàn bộ worker giữ nguyên. Chưa coi đạt cho tới khi có kết quả kiểm của Kaggle. Giữ r1 riêng, chỉ dùng r2 sau khi xác minh đăng ký trên origin.

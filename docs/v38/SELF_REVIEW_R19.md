# Phản biện riêng R19 · Mức tập trung của sai số đầu vào

**Kết luận giới hạn ở tập phát triển.** Trong các thuộc tính đã kiểm, chỉ clip có quá nửa mẫu số đến từ một bản thu. Ở đây một đoạn duy nhất mang thẻ clip trên bản thu đó chiếm 86,87% mẫu số. Kết quả giải thích vì sao cần kiểm độ nhạy. Chưa thể kết luận bản thu không hợp lệ hoặc có thể đổi tiêu chí.

[Đăng ký ban đầu](../../artifacts/10_extension/v5/post_c3b/r19/protocol.json) · [lỗi r1](../../artifacts/10_extension/v5/post_c3b/r19/failure.json) · [sửa đầu vào](../../artifacts/10_extension/v5/post_c3b/r19/repair.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/r19/receipts.json) · [phân rã](../../artifacts/10_extension/v5/post_c3b/r19/result.json) · [đủ 15 thuộc tính](../../artifacts/10_extension/v5/post_c3b/r19/concentration.csv).

## Đối chiếu độc lập

- Phiên đầu dừng tại phép kiểm sai lệch, không xuất kết quả. Hai bảng ẩn danh khớp theo byte sau khi thay đúng trường M0 từ [bản PCM24](../../artifacts/10_extension/v5/post_c3b/r05/export0/receipt.json). Mã tính, thứ tự nguồn, sai số X, A0 và các hệ khác, khoảng chấp nhận, các điểm gốc, cấu hình và hạt giống đều giữ nguyên. Phiên sửa chỉ đọc các con số của tập Val, không chấm lại tín hiệu.
- [Bộ kiểm](../../scripts/v38/audit19.py) đối chiếu kết quả với [R16](../../artifacts/10_extension/v5/post_c3b/r16/result.json) theo từng hệ. Đã kiểm lại toàn bộ khoảng BCa, tính xác định của các lần lấy mẫu, cực trị của phép bỏ nguồn, số lần đảo, hướng đảo và đúng nguồn có ảnh hưởng trong nhóm clip. Độ lệch lớn nhất do worker ghi là 1,286905 × 10⁻¹⁴ so với mức đã khóa 10⁻⁹. Chỉ chín hệ có sai số theo đoạn trong đầu vào. Các hệ còn lại dùng đồng nhất thức trên số đã gộp. Kết quả không xác minh lại bộ chấm bằng tín hiệu thô.
- Đã biết một bản thu làm thay đổi quyết định trước khi lập giả thuyết về mẫu số. Xác định nguồn có trọng số lớn nhất chỉ từ lỗi X. Phân tầng theo số lần xuất hiện trong từng lượt lấy mẫu ghép là phân tích mô tả. Không ước lượng xác suất qua cổng trên dữ liệu mới.

## Mẫu số lớn có đủ để suy kết quả không?

Không. Với cùng mẫu số 0,005773209 của 96 đoạn thuộc 63 bản thu, paired và n100k5 vẫn qua tiêu chí clip trên mẫu đủ. Với h100k5, phần chênh sai số của nguồn 1458848 chia cho mẫu số toàn nhóm là +0,109034. Tỷ số đầy đủ là +0,105700 [−0,038448, +0,122794]. Bỏ nguồn này cho −0,025396, các lần bỏ khác không đảo quyết định. Số nguồn đồng trọng số tương đương 1,322 từ nghịch đảo tổng bình phương tỷ phần chỉ mô tả sự phân bố sai số X. Không dùng để thay số bản thu hoặc sửa khoảng tin cậy.

| Số lần lấy nguồn có trọng số lớn nhất | Lượt ghép theo nguồn | Lượt h100k5 vượt 0,05 | Trung vị tỷ số |
|---|---:|---:|---:|
| Không có | 3.670 | 0 | −0,023630 |
| Một lần | 3.705 | 3.705 | +0,106178 |
| Từ hai lần | 2.625 | 2.625 | +0,116363 |

Trong 164 hệ, có 24 trường hợp từ trượt thành đạt riêng ở clip khi bỏ nguồn này. Các hệ dùng chung đầu ra và quyết định, không phải 164 phép lặp độc lập. Với 14 thuộc tính khác chỉ kiểm chín hệ. Bỏ nguồn đóng góp nhiều nhất ở bright làm n100k5 chuyển từ đạt sang trượt, ở clarity cũng vậy với onlys16. Không so tỷ lệ đảo giữa hai tập hệ khác kích thước.

## Có phải hiện tượng của một đối chứng duy nhất?

Hiệu tỷ số clip của h100k5 trừ M0 là +0,021607 [0,004119, 0,026168]. Trừ paired cho +0,092841 [0,001832, 0,104746]. Trừ fixed16 cho +0,014700 [−0,000094, 0,016576]. Các khoảng ghép này chưa hiệu chỉnh cho toàn bộ khảo sát. Không suy ra ưu thế của độ rộng thích nghi, cảm giác nghe hay mức méo cắt đỉnh từ phép kiểm độ phẳng phổ.

## Quyết định

Đóng chẩn đoán. Không mở R3, không loại nguồn, không thay trọng số, không thêm biến thể, không chọn trong các lần bỏ nguồn. Các phép so PQ, SSIM, KL và FAD của R16 được giữ nguyên. Dùng bằng chứng này để yêu cầu công bố mức tập trung và độ nhạy kèm với tỷ số nếu có xác nhận sau này. Tiếp tục can thiệp trực tiếp và đối chứng đã đăng ký ở R17, R18.

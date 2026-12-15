# R17 · Phản biện thiết kế tách kênh trước phép đo

**Chỉ thử trên tập phát triển.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r17/protocol.json) · [tiền lệ](../../learn/v38_20_spatial.md) · [hàm tổng hợp](../../scripts/v38/method17.py) · [chẩn đoán](../../scripts/v38/spatial17.py) · [phép so](../../scripts/v38/summary17.py).

## Có đang sửa theo chỉ số đã biết?

R15 làm lộ một vấn đề ở chỉ số stereo. Vì đã xem điểm, toàn bộ thử nghiệm này vẫn thuộc giai đoạn phát triển. Hai cách tổng hợp đều áp dụng cho mọi đoạn. Không có tham số chọn từ lỗi từng đoạn, nhãn, bản sạch hoặc PQ. Các thống kê không gian chỉ nằm ở nhánh phân tích. Với cả hai ứng viên, so với toàn bộ 164 hệ trước và ba đối chứng mới ở cùng PQ. Không bỏ g100k5 dù chính hệ đó vi phạm stereo.

## Có tách được nguyên nhân?

Đặt P là trung bình hai dự đoán không đổi kênh và F là trung bình cả bốn, đều đã hoàn nguyên. Tách kênh tổng và hiệu trước bước chỉnh phổ cố định. Giữ nguyên căn chỉnh, checkpoint và dòng dữ liệu. Các ô bên dưới xác định đúng thành phần thay đổi tại điểm ghép.

| Kênh tổng | Hiệu P | Hiệu F | Hiệu của teacher |
|---|---|---|---|
| P | neg của R15 | reverse17 | — |
| F | b100k5 | g100k5 của R15 | teacher17 |
| Gộp công suất | e100k5 | power17 | — |

Hai ô gốc dùng lại phép đo R15. Các tương tác bao gồm tác động của hiệu chỉnh R13, chuẩn hóa và cắt đỉnh. Không thể suy từ bảng này rằng xử lý kênh hiệu hoàn toàn không ảnh hưởng điểm kênh tổng. Dùng lại dự đoán của R15 giúp giữ nguyên đầu vào và tiết kiệm GPU. Hệ đề xuất khi triển khai vẫn cần bốn lượt chạy lõi.

- Muốn nói kết quả phù hợp với hiện tượng triệt tiêu, phải đồng thời thấy cận dưới phần năng lượng mất ở kênh hiệu so với kênh tổng dương, cận trên chênh tỷ số có dấu F trừ P âm và cận trên thay đổi sai số tuyệt đối b100k5 trừ g100k5 âm trên nhóm stereo. Các khoảng này mang tính mô tả. Chưa có phép thử cô lập một tầng của mạng.
- Sai số RMS không phân biệt hai bản bị đổi trái phải. Kiểm thêm ma trận phổ chéo chuẩn hóa theo từng dải và một phép hoán vị đã biết trên tám mẫu kiểm. Ma trận có thể bỏ sót sai khác nhanh theo thời gian. Không dùng nó làm thước đo cảm nhận hoặc thay ngưỡng cũ.
- Phương án gộp công suất có rủi ro khuếch đại thành phần thiếu nhất quán về pha. Pha tổng quá nhỏ được quy định rõ trong đăng ký. Không thử lại với một hằng số khác sau khi có điểm. Chỉ diễn giải lợi ích thêm nếu e100k5 đủ điều kiện và khoảng trực tiếp với b100k5 có cận dưới SSIM dương.

## Khả năng tái lập và bác bỏ

[Kiểm cấu trúc](../../scripts/v38/test_r17_contract.py) đối chiếu mô hình, nguồn, năm cấu hình, tách mã chấm, tệp kết xuất và phân công. Kiểm tương thích khi ghép lại, SHA đầu vào từng dự đoán, chênh lệch điểm cũ, thiên lệch theo hướng và khoảng theo nguồn phải chạy trên Kaggle. Không suy ra đã qua từ việc biên dịch. Thiếu R16 thì chưa thể gộp. Cả hai trượt thì đóng họ ghép này. Nếu R16 đủ điều kiện, giữ ưu tiên xác nhận R16. Không so kết quả trên các tập xác nhận để chọn lại.

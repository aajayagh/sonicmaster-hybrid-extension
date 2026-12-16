# R33 · Phân biệt thay tỷ lệ và đổi đối chứng

**Chỉ cho phép chẩn đoán hồi cứu.** [R23](SELF_REVIEW_R23.md) đã đóng. Không chọn lại hệ hoặc nâng đánh giá bài dựa vào việc giải thích đúng một trường hợp. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r33/protocol.json) · [Đầu vào](../../scripts/v38/r33_lock.py) · [Chương trình Kaggle](../../scripts/v38/r33_worker.py).

## Câu hỏi nào chưa được trả lời?

Ở R23, khi so trực tiếp với sum23, khoảng BCa của hiệu SSIM nằm trên không. Khi so với 188 đối chứng ở cùng PQ, cả 80 lần bỏ một bản đều cho hiệu dương nhưng khoảng phân vị từ 10.000 mẫu lại chứa không. So sánh hai cận đó đồng thời đổi đối chứng, điểm PQ và cách tính khoảng. Kết quả ban đầu chưa cho biết thay đổi nào quan trọng. [Cơ sở về phép cực trị](../../learn/v38_38_projection.md) giải thích vì sao không suy ra độ phủ ở điểm đổi cạnh.

Giữ đúng thứ tự đối chứng, 80 bản và bảy phiên bản của từng bản. Trên mỗi mẫu, đo SSIM của shape23 trừ SSIM đối chứng.

| Ký hiệu | Đối chứng | Có bảo đảm cùng PQ trên mẫu mới không? |
|---|---|---|
| D | sum23 | Không |
| F | e100k5 và sum23 với xác suất lấy sum23 bằng 0,9983126818224916 như R23 | Chỉ khớp trên mẫu đầy đủ |
| E | Hai đầu mút ấy, tính lại tỷ lệ theo PQ | Có khi hai đầu mút bao quanh PQ đích |
| M | Tính lại trên cả 188 hệ, gồm A0 và M0 | Phải khớp kết quả gốc và đủ miền ở mọi lần lấy mẫu |

F là đối chứng giả định vì độ lệch PQ có thể thay đổi theo mẫu. Cần báo độ lệch PQ của cả D và F. Khi E có nghiệm, M không lớn hơn E ngoài dung sai số học. Khi E thiếu nghiệm, không thể nói việc đổi đối chứng một mình gây ra mất lợi thế. Không ngoại suy E. Trên cùng mẫu có thể cộng D, F−D, E−F và M−E để thu M. Không cộng các cận phân vị.

## Dấu hiệu bác bỏ và rủi ro diễn giải

Giả thuyết là trong số các lượt M không dương, hơn một nửa vẫn có F dương. Bằng một nửa cũng bác giả thuyết. Ghi đủ bốn nhóm rời nhau theo thứ tự F không dương, E thiếu nghiệm, E không dương, E dương. Ba nhóm sau có F dương. Chỉ nhóm cuối buộc phải chuyển sang cặp khác để đảo dấu. Chuyển tên cặp có thể do đồng hạng, nên báo cả số lần thực sự tăng điểm đối chứng vượt dung sai.

Cùng một tập Val đã gợi ý câu hỏi, xác lập cặp và tỷ lệ, rồi được dùng lại. Không xem 10.000 lượt là 10.000 bản độc lập. Chỉ dùng hai cách tính khoảng để kiểm chẩn đoán. Không thay cận được đăng ký ở R23 hoặc diễn giải xác suất có điều kiện như xác suất trên nhạc mới.

## Có thể phát hiện phép ghép sai không?

- Kiểm bốn bộ bằng chứng đã lưu và lịch sử R25. Gói thêm chỉ chứa hai dãy số của từng đầu ra R21 và R23, điểm đối chiếu, giá trị chuẩn và dấu băm. Không truyền tên bản, nhạc, cột cho từng nguồn mới hoặc kết quả dở dang. X được bỏ trước phép so để khôi phục đúng R23.
- Trên Kaggle, kiểm năm tình huống dựng gồm đồng hạng, trùng PQ, đảo thứ tự và thiếu nghiệm. Đối chiếu hai thuật toán tìm biên tại 10.081 vị trí, tái hiện giá trị R23 và từng lần bỏ nguồn. Nếu sai ngoài biên, dừng kết luận và giữ bằng chứng.
- Chỉ dùng một CPU riêng tư của chủ kho R25 trong tối đa một giờ. Kiểm quyền, quota, trạng thái, lịch sử và đăng ký trên origin trước khi gửi. Ưu tiên phiên gộp R29 nếu sẵn sàng. Không tạo quyền đọc tạm.

# Phạm vi ghi công khi xét thêm URL CC BY 3.0

**Chỉ thêm được ba mã nghệ sĩ ở giao các trường metadata.** Không coi số mã là số nghệ sĩ độc lập hoặc số nguồn đủ quyền.

[Biên nhận](fma_attribution.json) · [Mã kiểm](../../scripts/v38/fma_attribution.py) · [Nguồn](../../learn/v38_36_fma_attribution.md) · [Đối chiếu độ dài](SELF_REVIEW_FMA_FULL.md).

## Câu hỏi phản biện

Nếu phạm vi hai URL cũ vô tình loại nhiều bản có đủ dữ liệu về giọng hát thì có thể đang đánh giá thấp khả năng xác nhận. Giữ nguyên cách đối chiếu và chỉ xét thêm URL CC BY 3.0 chính xác. Tách tác động khi đối chiếu tên nghệ sĩ ngoài hai nhóm. Đối chiếu ID phát hành, cờ tiêu đề và ghi công từ danh sách SC203 được phép, trùng SHA công bố ở mọi kết hợp giữa hai độ dài. Không mở nhạc hay trích đặc trưng.

| Phạm vi URL trong bản phát hành | ID bài | Mã nghệ sĩ | Hai chỉ dấu | Không có hai trường văn bản | Sau rà soát | Mã nghệ sĩ còn ở giao |
|---|---:|---:|---:|---:|---:|---:|
| BY 4.0 và CC0 | 6.005 | 908 | 356 | 356 | 350 | 29 |
| BY 3.0 | 1.271 | 293 | 7 | 6 | 6 | 3 |
| Hợp ba nhóm | 7.276 | 1.168 | 363 | 362 | 356 | 32 |

Hai chỉ dấu là cờ thô và trường thể loại. Các trường văn bản là mã ngôn ngữ và người viết lời. Cột sau rà soát đòi hỏi không có cờ, có tên nghệ sĩ và tên chuẩn hóa này khớp duy nhất mã nghệ sĩ đó trong toàn bộ 106.574 dòng. Mở rộng tra tên từ hai nhóm ra cả danh mục không đổi giao cũ. Không cộng các mã nghệ sĩ riêng giữa từng nhóm vì có thể lặp.

## Vì sao chưa thể đưa các bản này vào R3?

Có 1.279 mã thô có URL đang xét. Chỉ 1.271 có mặt trong danh mục phát hành. Trong đó 1.031 dòng ghi Creative Commons Attribution và 240 dòng ghi Attribution 3.0 International. Tên trường của hai bảng khớp nhau. Nội dung văn bản chính thức tại đường dẫn sử dụng tên khác. Chưa xác minh từng bản.

Trong hợp ba nhóm có 233 mã mang cờ, gồm 215 mã trùng ít nhất một giá trị SHA công bố ở bản đầy đủ hoặc bản cắt, kể cả trùng chéo độ dài. Chín mã có ít nhất một mã khác cùng giá trị băm nhưng gắn URL khác trong ba nhóm. Đây là số mã, không phải số cặp. Không suy ra chín trường hợp vi phạm hoặc lấy trường dễ hơn. Không dùng tên nghệ sĩ làm bằng chứng âm học. Hai chỉ dấu instrumental không bảo đảm vắng giọng hát ở đúng cửa sổ.

## Quyết định

Lợi ích về độ đa dạng theo nhãn nhỏ. Chưa mở rộng phạm vi nguồn thực nghiệm. Chỉ cân nhắc sau khi kiểm quyền từng bản, chống trùng, định dạng stereo và nhãn cho đoạn cần tạo. Không chọn cohort, không thay đổi R2 và không dùng metadata này làm đầu vào học.

# Phản biện giữa kỳ cho bản 43 ứng viên

**Dự đoán reject ở ICME.** Kết luận có cơ sở nhất là kết quả so ở cùng PQ phụ thuộc vào tập đối chứng. Bản này chưa chứng minh điều đó trên tập độc lập. Tự phản biện sau khi đọc riêng hai PDF, đối chiếu số, thử dựng lại và so với [hồ sơ năm bài ICME 2026](ICME_COMPARISON_UDMGQ.md). Dùng [hướng dẫn phản biện 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) để định hướng. Chưa có phiếu 2027 đã xác minh.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ](paper/SOURCE_MAP.md) · [R30](SELF_REVIEW_R30.md) · [R31](SELF_REVIEW_R31.md) · [Bản trước](SELF_REVIEW_BAND_DRAFT.md)

## Có dùng hai định nghĩa lợi thế lẫn nhau không?

- Trang 1 trình bày 29/43 đạt điểm, năm cận dưới dương và giao rỗng. Đây là các phép kiểm riêng theo đăng ký từng vòng. Bảng 46 xét 37 ứng viên. Phép mở rộng ở Bảng 63 và 64 xét 42 ứng viên trước joint31. Bảng 65–67 mới đưa joint31 vào. Không diễn giải 0/42 như một phép kiểm chung trên 43 ứng viên.
- Đối chiếu điểm ở trang 6 với sáu hàng Bảng 64. Tăng hệ số từ 4,157343 lên 4,224399 vẫn còn hai cận dương. Với cùng hệ số lớn, khi thêm đầy đủ hệ, hai chênh mới đổi dấu trong khi vẫn có nghiệm PQ. Chỉ h100k5 có cả cận trên âm. Không thể suy ra n100k5 thua có ý nghĩa hoặc mọi phương pháp tương đương. Việc chọn tập đối chứng thay đổi câu hỏi, và các hệ ra đời sau có lợi thế do lịch sử phát triển trên cùng tập.
- Hiệu SSIM dương ở Bảng 67 so với từng cách làm đơn giản cùng mạng đi kèm giảm PQ trung bình. Bảng 66 đối chiếu tại cùng PQ cho hiệu âm. M1 không có nghiệm ở điểm quan sát. Không dùng khoảng chỉ dựa trên 4.329 lượt ghép được làm căn cứ. Thiếu phép thử độc lập và đánh giá chi phí suy luận cùng mức.

## So với các bài đã nhận

| Bài tại ICME 2026 | Câu hỏi phản biện còn tồn tại |
|---|---|
| SongFormer | Khác với kiểm tra qua nhiều tập và khởi tạo, ở đây cùng 80 bản được dùng lặp lại. Hai dấu đảo có tái diễn khi thay nghệ sĩ hay không? |
| GAANet | Các đối chứng tháo từng thành phần của R31 là hữu ích. Chi phí huấn luyện, dựng và chấm không thay cho so độ trễ và chi phí suy luận tương đương. |
| SenSE | Chưa có cách kiểm mất nốt hoặc nguồn âm dù đã chỉ ra khác biệt giữa hai chỉ số stereo. |
| AudioMoG | Đã cố định PQ dự đoán. Không biết người nghe có đồng ý rằng chất lượng hai phía bằng nhau. |
| Robust Generative Audio Quality Assessment | Chưa có dữ liệu đo sự thay đổi hiệu lực của bộ dự đoán PQ khi thay miền. Khoảng theo bản thu có thể quá hẹp khi nhiều bản chung nghệ sĩ. |

## Tự chấm và quyết định

Phù hợp chủ đề khá. Độ mới trung bình vì hiệu ứng mở rộng tập đối chứng đã có thể dự đoán từ hình học bao lồi. Điểm đáng kiểm là việc đảo dấu khi vẫn ghép được PQ. Kỹ thuật khá, có đối chiếu bằng quy hoạch tuyến tính và kiểm lỗi do mất hỗ trợ. Thực nghiệm yếu vì thiếu tập mới. Trình bày trung bình do nhiều ký hiệu và phụ lục dài. Khả năng tái lập khá trên cùng hệ thống. Tự tin cao khi đánh giá thiếu bằng chứng ngoài mẫu. Không đủ căn cứ cho weak accept.

Ba bản signed-iso-02, 03 và 04 khớp từng byte cả PDF chính sáu trang, PDF phụ lục 26 trang và ZIP gồm phụ lục với 20 CSV. Kiểm hình trang 1–6 và phụ lục 21, 25, 26. Không tràn hộp, không thiếu tham chiếu. Còn cảnh báo khoảng trắng và epstopdf khi vô hiệu shell escape. Đã sửa bộ gói vốn chỉ lấy tên kết thúc bằng _policies.csv để kèm r30_projection.csv, giữ kiểm danh sách chính xác. 130 tệp sinh, 25 trích dẫn đã đối chiếu và 140 từ tóm tắt. Chưa kiểm được SHA lớp TeX gốc và tái lập khác môi trường.

Giữ đề cử theo đăng ký của R32. Nếu nghiên cứu phép đo trở thành đóng góp chính, cần khóa tương phản và kiểm dấu trên tập chưa xem. Không dùng lại MAESTRO r05 hay gán kết quả xác nhận cho phép chẩn đoán trên Val.

# Phản biện giữa kỳ cho bản 44 ứng viên

**Dự đoán reject ở ICME.** Câu hỏi có thể bảo vệ là kết luận thay đổi thế nào khi thay tập đối chứng mà vẫn ghép được PQ. Bốn bảng pha mới cho một ví dụ về giới hạn của chỉ số. Chúng chưa cung cấp phép xác nhận độc lập. Đây là lượt tự phản biện sau kiểm PDF. Chưa có phiếu chính thức 2027 đã xác minh.

[Bài](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ](paper/SOURCE_MAP.md) · [Hồ sơ R32](SELF_REVIEW_R32.md) · [Bản trước](SELF_REVIEW_SIGNED_DRAFT.md) · [Năm bài ICME 2026 và hướng dẫn](ICME_COMPARISON_UDMGQ.md)

## Người đọc có thể hiểu sai mẫu số nào?

Trang đầu tách 44 quyết định theo từng vòng khỏi hai phân tích độ nhạy trên 37 rồi 42 ứng viên. Trang 21 phụ lục đếm 18 vòng có quyết định trong 29 mã nghiên cứu. Tổng 217 phương án gồm 194 đã phân tích, 20 giữ kỹ thuật và ba ở R34 đang đo. Không được hiểu 29 ứng viên đạt ngưỡng điểm và năm cận dương là hai nhóm đủ điều kiện. Giao của chúng rỗng. Cũng không thể suy ra không có hiệu ứng hay điều kiện này bất khả thi ngoài mẫu.

## Bằng chứng pha có thay đổi quyết định không?

- Đọc Bảng 68–71 ở trang 27 cùng [hồ sơ hệ](paper/generated/r32_policies.csv). Chỉ common32 được xét. So riêng với free29, SSIM tăng 0,000315 nhưng PQ giảm 0,001482. Cận dương với các mức cố định M1 đã biến mất khi có 202 đối chứng cũ. Thêm hai đối chứng tại chỗ thay đầu trên khoảng từ 0,000076 thành 0,000014, giữ nguyên điểm và cận dưới. Không diễn giải khoảng chứa 0 thành tương đương.
- Đối chiếu [chẩn đoán](paper/generated/r32_diagnostics.csv) với dấu trong phương trình. Mức giảm sai số pha sau xuất có cận khác 0, song độ rộng có sai số tăng. Chưa định lượng ý nghĩa cảm nhận. Bảo toàn phổ chéo của hệ số đích không bảo đảm tín hiệu sau tổng hợp giữ được đặc tính đó. Số mẫu quá biên trước giới hạn khác tỷ số của nhóm clip.
- Trang 6 bài chính báo khoảng ở cùng PQ. Bằng chứng bổ sung đang chiếm nhiều chỗ hơn luận điểm. Phiên bản kế tiếp nên dành một bảng ở bài chính để tách tác động của mở rộng đối chứng và tác động của khoảng rộng hơn, có cả trường hợp không còn nghiệm. Số vòng phát triển lớn và việc tái sử dụng cùng bản thu hạn chế mọi diễn giải suy rộng.

## So với năm bài đã nhận

| Bài | Điều còn thiếu để trả lời phản biện |
|---|---|
| SongFormer | Cần kiểm lại trên bản thu và nghệ sĩ mới với cả hai tập đối chứng đã khóa. |
| GAANet | Các đối chứng pha tách vai trò xoay chung và xoay riêng. Số giây của phiên còn gồm chấm điểm, chưa phải chi phí suy luận. |
| SenSE | Pha và độ rộng không đo được mất nốt hoặc thay nhạc cụ. Không tuyên bố bảo toàn nội dung. |
| AudioMoG | Ghép PQ dự đoán chưa cho biết chất lượng cảm nhận ngang nhau. Còn thiếu đánh giá người nghe. |
| Robust Generative Audio Quality Assessment | Chưa có bằng chứng bộ dự đoán giữ thứ tự khi đổi miền. Lấy mẫu lại theo bản có thể bỏ qua phụ thuộc cùng nghệ sĩ. |

## Tự chấm giữa kỳ

Phù hợp chủ đề khá. Độ mới trung bình vì thêm đối chứng luôn có thể tăng biên tối ưu. Giá trị thực nghiệm nằm ở hai dấu đảo khi còn ghép được và trường hợp một bản chi phối tỷ số. Kỹ thuật khá trong phạm vi đã đo. Bằng chứng ngoài mẫu yếu. Trình bày trung bình vì nhiều hệ và ký hiệu. Khả năng tái lập tốt trong cùng môi trường. Tin cậy cao về quyết định chưa đạt. Không thay thế R6 cuối bằng phiếu của năm trước.

Đã xem trang 1–6 của bài chính và trang 1, 9, 21, 26, 27 của phụ lục. Ba lần dựng cách ly phase-iso-02, 03, 04 trùng hai PDF và ZIP chứa phụ lục cùng 22 CSV. Đã kiểm 132 từ, 25 trích dẫn, 136 tệp sinh, 357 bản nguồn lưu tại chỗ và nội dung gói. Không tràn hộp hay thiếu tham chiếu. Còn cảnh báo khoảng trắng, trang 9 chỉ có bảng và epstopdf khi tắt shell escape. Chưa đối chiếu được byte của class gốc. Không chốt V5, không nộp bài. Xem [các lệnh và SHA](REPRODUCE.md).

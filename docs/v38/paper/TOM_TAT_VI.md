# Giá trị của bộ chọn khi giữ cùng PQ · bản làm việc qua R12

**Chưa có cấu hình đủ điều kiện xác nhận độc lập.** Trên 560 đoạn từ 80 bản thu Val, cả 22 ứng viên qua ngưỡng điểm của nhóm. Khi so SSIM ở cùng mức chất lượng sản xuất dự báo (PQ), chưa ứng viên nào chứng minh được lợi thế trước tập đối chứng đầy đủ.

Ví dụ t50k5 có hiệu SSIM +0,008913 khi chỉ so với thay đổi cường độ cố định. Khi thêm các phương án đơn giản khác ở cùng PQ, hiệu còn −0,000490. Biểu đồ ở trang 4 trình bày khoảng ước lượng cho toàn bộ ứng viên. Mỗi nhóm so với tập đối chứng đã đăng ký của chính vòng đó.

Phép chẩn đoán G cho phép chọn đầu ra sau khi biết bản sạch. Ở mức PQ của t35k5, giới hạn lạc quan cao hơn biên 0,009997. Nó bỏ qua các ràng buộc về thuộc tính và không phải mức tăng V5 có thể đạt ở suy luận.

Từ kết quả đó, vòng Q học thêm một bộ chọn rủi ro trên 2.940 đoạn ngắn thuộc 420 nguồn train, tách rời 80 nguồn Val. Không huấn luyện lại lõi M0. Bốn ứng viên Q có hiệu SSIM so biên từ −0,005731 đến −0,005350. Cả bốn khoảng 95% có điều kiện đều ở dưới 0.

Cả 420 nguồn dùng để học và 80 nguồn để đánh giá đều lấy từ phần validation chính thức, tách theo mã bản thu. [Kiểm lại tên nghệ sĩ](../R3_SOURCE_AUDIT.md) xác minh được 416 tên theo bản thu train và 78 theo bản thu Val. Trong số đó, 15 bản Val ghi tên cũng gặp ở train. Không suy ra trùng bản thu. Chưa thể kết luận mô hình khái quát sang nghệ sĩ mới.

R11 đo trực tiếp 1.680 đầu ra. Cả bốn ứng viên giảm năng lượng theo dải có hiệu SSIM ở cùng PQ trong khoảng −0,002930 … −0,001270. Ở cùng quyết định giữ đoạn, hai cách đơn giản hơn là chỉnh tĩnh và chỉnh một dải đều có PQ và SSIM cao hơn. Giữ lại đủ 80 nguồn. [Phản biện R11](../SELF_REVIEW_R11.md).

Qua sáu vòng đã thử 104 luật mới gồm cả đối chứng và hai quy tắc chẩn đoán dựa trên bản sạch. Các vòng cùng dùng một tập phát triển. Chưa có xác nhận mới, phiếu nghe, kết quả Official Test hoặc bằng chứng khái quát qua teacher. Teacher có dùng thông tin suy hao trong prompt. Chỉ bộ chọn ở bước sau không cần nhãn.

- [Bản thảo tiếng Anh](main.pdf) và [phụ lục](supplement.pdf)
- [Bản đồ số liệu và commit](SOURCE_MAP.md), [kiểm trích dẫn](CITATION_CHECK.md) và [báo cáo](../REPORT_V38.md)
- [Phản biện nội bộ](../SELF_REVIEW_J_DRAFT.md). Chưa đủ điều kiện nộp hoặc phát hành.

R12 có thêm 20 phương án đăng ký. Bốn đầu ra đã được chấm riêng nhưng sai lệch năng lượng đích ở hai đối chứng khiến cả 16 luật theo ngưỡng chưa được đánh giá. Giữ đủ mọi nguồn. Tổng cộng qua 7 vòng có 124 biến thể đăng ký, 108 đã đo ít nhất một phần và 104 đã phân tích đầy đủ. [Lý do dừng phép so R12](../SELF_REVIEW_R12.md).

R13 đã học bộ chỉnh phổ trên đầu ra ngoài fold. Chưa có kết quả so cặp. Bản thảo chưa sử dụng con số chất lượng nào từ vòng này.

# Bản làm việc cho nhóm · U, D và M

**Chưa có cấu hình đủ điều kiện xác nhận.** Bản thảo hỏi liệu một bộ chọn theo từng đoạn có giữ được cấu trúc tốt hơn khi so ở cùng điểm chất lượng sản xuất do Audiobox dự báo.

Trên 80 bản thu Val với 560 đoạn, cả sáu ứng viên U, bốn ứng viên D và bốn ứng viên M đạt ngưỡng điểm tuyệt đối. Không ứng viên nào chứng minh được lợi thế trước tập đối chứng đầy đủ. Ví dụ t50k5 có hiệu SSIM +0,008913 khi chỉ so với thay đổi cường độ cố định, nhưng còn −0,000490 khi thêm các phương án đơn giản khác ở cùng PQ. Dùng SSIM giữa đầu vào và từng đầu ra làm tín hiệu chọn cũng chưa giải quyết được vấn đề.

M dùng thay đổi điều biến nhanh giữa đầu vào và teacher để quyết định lúc nào nên giữ teacher. Cả bốn hiệu SSIM so với biên 69 đối chứng tại cùng PQ đều âm. Ba vòng dùng lại cùng tập phát triển, đã thử 64 cấu hình mới gồm cả các đối chứng. Chưa có xác nhận độc lập mới hay đánh giá nghe. Chỉ bộ chọn không cần nhãn. Teacher dùng prompt có thông tin suy hao. Không dùng kết quả thử nghiệm này để xin chạy Official Test.

- [Bản thảo tiếng Anh](main.pdf) và [phụ lục](supplement.pdf)
- [Nguồn số và commit](SOURCE_MAP.md), [kiểm trích dẫn](CITATION_CHECK.md), [kết quả đầy đủ](../REPORT_V38.md)
- [Phản biện nội bộ](../SELF_REVIEW_UDM_DRAFT.md). Chưa đạt mức chốt bài. Không nộp, không phát hành.

Đây là ảnh chụp ở mốc r08. Các vòng sau phải được ghi vào Git và phản biện trước khi nâng phiên bản.

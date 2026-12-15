# SC203 · Bàn giao giữa kỳ V38 đến R14

**Chưa chốt V5 để xác nhận hoặc chấm chính thức.** Cả 26 ứng viên đã đánh giá đầy đủ đã qua các ngưỡng điểm của nhóm trên 80 bản thu Val với 560 đoạn. Chưa có ứng viên chứng minh được mức tăng SSIM khi giữ cùng chất lượng sản xuất dự báo (PQ) với tập đối chứng đầy đủ.

A0 là SonicMaster với prompt biết suy hao. M0-PCM24 là lõi hybrid đã đóng băng. Bộ chọn quyết định giữ đầu ra hybrid hay trả về A0. R10 huấn luyện bộ chọn trên 420 bản thu riêng, giữ nguyên lõi M0. R13 học cách chỉnh phổ từ dự đoán trên các nguồn nằm ngoài từng fold huấn luyện. R14 kiểm giới hạn của bộ chọn ngay cả khi được thấy bản sạch.

| Vòng | Phép thử | Luật mới | Qua điểm | Khoảng các hiệu SSIM ở cùng PQ | Đủ điều kiện |
|---|---|---:|---:|---:|---:|
| [R06](SELF_REVIEW_R06.md) | Utility và chỉnh phổ | 8 | 6/6 | −0,003107 … +0,000753 | 0 |
| [R07](SELF_REVIEW_R07.md) | Tương đồng với đầu vào | 36 | 4/4 | −0,011850 … −0,000159 | 0 |
| [R08](SELF_REVIEW_R08.md) | Điều biến theo thời gian | 20 | 4/4 | −0,001436 … −0,000218 | 0 |
| [R09](SELF_REVIEW_R09.md) | Giới hạn khi biết bản sạch | 2 | — | Chẩn đoán | — |
| [R10](SELF_REVIEW_R10.md) | Dự báo rủi ro ngoài fold | 23 | 4/4 | −0,005731 … −0,005350 | 0 |
| [R11](SELF_REVIEW_R11.md) | Điều chỉnh mức theo dải | 15 | 4/4 | −0,002930 … −0,001270 | 0 |
| [R12](SELF_REVIEW_R12.md) | Mặt nạ phổ phức | 4/20 đã đo riêng | — | Trượt kỹ thuật | Chưa xét |
| [R13](SELF_REVIEW_R13.md) | Chỉnh phổ học ngoài fold | 20 | 4/4 | −0,003599 … +0,001295 | 0 |
| [R14](SELF_REVIEW_R14.md) | Tối ưu có ràng buộc | 0 | — | Chẩn đoán | — |

Qua 9 vòng có 144 biến thể đăng ký, 128 được đo ít nhất một phần, 124 được phân tích đầy đủ. Khoảng trong bảng là từ điểm nhỏ nhất tới lớn nhất giữa các ứng viên. [Khoảng tin cậy theo nguồn](EVIDENCE_MAP.md) được tính riêng trong mỗi vòng.

**Điểm quan trọng cho nhóm.** R13 cải thiện cả PQ và SSIM trong 24 phép so giữ cùng quyết định theo đoạn. Bộ chỉnh áp dụng trên mọi đoạn đã là đối chứng mạnh. Khi so ở cùng PQ, y40k5 tăng 0,001295 SSIM với khoảng 95% [−0,004512, +0,003499]. Không nâng đối chứng lên ứng viên. R14 có 325 lượt dưới sàn PQ tại t35k5, chưa xác định có đủ dư địa. R15 đã đăng ký trước, chưa vào bản dựng này.

**Giới hạn.** Dùng lại cùng nhóm phát triển của validation chính thức. [Có 15 bản Val](R3_SOURCE_AUDIT.md) cùng tên ghi công với train. Không suy rộng qua nghệ sĩ. Không tái sử dụng MAESTRO đã xem ở V37.

**Việc cần người.** Chưa có ba bản phối MedleyDB đầy đủ và phiếu nghe thật. [Danh sách còn thiếu](BLOCKED_FOR_BAO.md). Official Test chỉ được chấm sau xác nhận độc lập, khóa gói và có tin nhắn duyệt mới đúng gói. Locked Confirm tiếp tục đóng.

[Bản thảo](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn từng số](paper/SOURCE_MAP.md) · [Tái lập](REPRODUCE.md) · [Phản biện](SELF_REVIEW_YF_DRAFT.md). Bản hiện tại chưa đủ điều kiện nộp.

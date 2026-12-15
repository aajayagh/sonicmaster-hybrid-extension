# SC203 · Bàn giao giữa kỳ V38 đến R12

**Chưa chốt V5 để xác nhận hoặc chấm chính thức.** Cả 22 ứng viên đã qua các ngưỡng điểm của nhóm trên 80 bản thu Val với 560 đoạn. Chưa có ứng viên chứng minh được mức tăng SSIM khi giữ cùng chất lượng sản xuất dự báo (PQ) với tập đối chứng đầy đủ.

A0 là SonicMaster với prompt biết suy hao. M0-PCM24 là lõi hybrid đã đóng băng. Bộ chọn quyết định giữ đầu ra hybrid hay trả về A0. R10 huấn luyện bộ chọn trên 420 bản thu riêng, giữ nguyên lõi M0. V38 đã đăng ký 104 biến thể mới qua 6 vòng tính đến R11, gồm cả đối chứng và phép chẩn đoán.

| Vòng | Phép thử | Luật mới | Qua điểm | Khoảng các hiệu SSIM ở cùng PQ | Đủ điều kiện |
|---|---|---:|---:|---:|---:|
| [R06](SELF_REVIEW_R06.md) | Utility và chỉnh phổ | 8 | 6/6 | −0,003107 … +0,000753 | 0 |
| [R07](SELF_REVIEW_R07.md) | Tương đồng với đầu vào | 36 | 4/4 | −0,011850 … −0,000159 | 0 |
| [R08](SELF_REVIEW_R08.md) | Điều biến theo thời gian | 20 | 4/4 | −0,001436 … −0,000218 | 0 |
| [R09](SELF_REVIEW_R09.md) | Giới hạn khi biết bản sạch | 2 | — | Chẩn đoán | — |
| [R10](SELF_REVIEW_R10.md) | Dự báo rủi ro ngoài fold | 23 | 4/4 | −0,005731 … −0,005350 | 0 |
| [R11](SELF_REVIEW_R11.md) | Điều chỉnh mức theo dải | 15 | 4/4 | −0,002930 … −0,001270 | 0 |
| [R12](SELF_REVIEW_R12.md) | Mặt nạ phổ phức | 4/20 đã đo riêng | — | Trượt kỹ thuật | Chưa xét |

Qua 7 vòng có 124 biến thể đăng ký, 108 đã đo ít nhất một phần và 104 đã phân tích đầy đủ. Hai đối chứng R12 lệch mức thay đổi ở cùng 7 đoạn. Cả ba lượt sửa không qua kiểm tra. R13 đã học bộ chỉnh phổ ngoài fold, giữ nguyên lõi M0. Chưa có kết luận trên Val.

Khoảng trong bảng đi từ điểm nhỏ nhất tới lớn nhất giữa các ứng viên, không phải KTC. [KTC theo nguồn](EVIDENCE_MAP.md) và [biểu đồ trong bài](paper/main.pdf). Mỗi vòng giữ các đối chứng đã đăng ký riêng. Ví dụ t50k5 có hiệu SSIM +0,008913 khi chỉ so cường độ cố định và −0,000490 khi so với toàn bộ mốc cùng PQ.

**Giới hạn.** Tập phát triển dùng lại phần validation chính thức. [Có 15 bản Val](R3_SOURCE_AUDIT.md) cùng tên ghi công với train. Không kết luận về nghệ sĩ mới. MAESTRO đã dùng ở V37 và không được dùng lại. R11 đã đóng sau so trực tiếp với các đối chứng đơn giản hơn. R12 dự kiến thử chọn vị trí thay đổi hệ số phức. Chưa đưa kết quả R12 vào bài.

**Việc cần người.** Chưa có ba bản phối MedleyDB đầy đủ và phiếu nghe thật. [Danh sách còn thiếu](BLOCKED_FOR_BAO.md). Official Test chỉ được chấm khi qua xác nhận độc lập, khóa gói và có tin nhắn duyệt mới cho đúng gói. Locked Confirm tiếp tục đóng.

[Bản thảo](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn từng số](paper/SOURCE_MAP.md) · [Tái lập](REPRODUCE.md) · [Phản biện](SELF_REVIEW_J_DRAFT.md). Bản hiện tại chưa đủ điều kiện nộp.

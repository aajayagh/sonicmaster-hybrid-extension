# SC203 · Bàn giao giữa kỳ V38 đến R15

**Chưa chốt V5.** Trong 31 ứng viên đã phân tích đủ, 26 vượt ngưỡng điểm và chỉ một có cận dưới dương khi so ở cùng chất lượng sản xuất dự đoán (PQ). Không ứng viên nào đạt đồng thời cả hai. Tập phát triển gồm 560 đoạn của 80 bản thu.

A0 là SonicMaster với prompt biết suy hao. M0-PCM24 là lõi hybrid đóng băng. Bộ chọn giữ đầu ra hybrid hoặc trả về A0. R13 học chỉnh phổ từ dự đoán ngoài fold. R15 trung bình các dự đoán sau khi hoàn tác đổi kênh hoặc đổi dấu, rồi chỉnh phổ.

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
| [R15](SELF_REVIEW_R15.md) | Đổi dấu và kênh | 25 | 0/5 | −0,003578 … +0,000838 | 0 |

Qua 10 vòng có 169 biến thể đăng ký, 153 đã đo ít nhất một phần và 149 được phân tích đầy đủ. Bảng ghi giá trị nhỏ nhất đến lớn nhất giữa các ứng viên. [Khoảng tin cậy theo nguồn](EVIDENCE_MAP.md) được tính trong từng vòng.

**Vì sao chưa chọn g100k5?** Hệ luôn dùng trung bình bốn dự đoán, tăng SSIM 0,000657 [0,000185, 0,001128] ở cùng PQ so với 154 đối chứng. Cận dưới sau hiệu chỉnh là 0,000138. Tuy vậy tỷ số sai số stereo vượt A0 là 0,331704 [0,269781, 0,393919] so với ngưỡng 0,05. Bỏ từng bản thu vẫn trượt. Chỉ số SSIM tính trên tín hiệu mono nên mất thông tin chênh lệch hai kênh. R16 được đánh giá riêng.

**Giới hạn.** Dùng lại cùng nhóm phát triển của validation chính thức. [Có 15 bản Val](R3_SOURCE_AUDIT.md) cùng tên ghi công với train. Không suy rộng qua nghệ sĩ. Không tái sử dụng MAESTRO đã xem ở V37.

**Việc cần người.** Chưa có ba bản phối MedleyDB đầy đủ và phiếu nghe thật. [Danh sách còn thiếu](BLOCKED_FOR_BAO.md). Official Test chỉ được chấm sau xác nhận độc lập, khóa gói và có tin nhắn duyệt mới đúng gói. Locked Confirm tiếp tục đóng.

[Bản thảo](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn từng số](paper/SOURCE_MAP.md) · [Tái lập](REPRODUCE.md) · [Phản biện](SELF_REVIEW_V_DRAFT.md). Bản hiện tại chưa đủ điều kiện nộp.

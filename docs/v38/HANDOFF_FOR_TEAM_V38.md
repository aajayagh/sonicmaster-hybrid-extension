# SC203 · Bàn giao giữa kỳ V38 qua R17

**Chưa có cấu hình V5 đủ điều kiện xác nhận.** Trong 35 ứng viên có 28 qua ngưỡng điểm. Ba ứng viên có cận SSIM dương khi so ở cùng chất lượng dự đoán (PQ). Không ứng viên nào đạt đồng thời. Đánh giá trên 560 đoạn của 80 bản thu.

A0 là SonicMaster với prompt biết suy hao. M0-PCM24 là lõi hybrid đóng băng. Sau khi chỉnh phổ, một số phương án chọn giữ bản đã chỉnh hoặc quay về A0. Các phương án thắng biên đều áp dụng cho mọi đoạn.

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
| [R16](SELF_REVIEW_R16.md) | Dự báo phân vị mức sạch | 5 | 0/2 | +0,002747 … +0,005483 | 0 |
| [R17](SELF_REVIEW_R17.md) | Tách kênh tổng và hiệu | 5 | 2/2 | +0,000124 … +0,000231 | 0 |

Khoảng trong bảng là từ điểm thấp nhất tới cao nhất giữa các ứng viên. [Khoảng tin cậy theo nguồn](EVIDENCE_MAP.md) ghi riêng cho từng phép so. Qua 12 vòng, 179 phương án đăng ký, 163 đo một phần trở lên và 159 phân tích đủ.

**Nguyên nhân chưa chọn.** g100k5 trượt stereo. n100k5 trượt PQ, airy và boom. h100k5 tăng 0,002747 SSIM ở cùng PQ với cận sau hiệu chỉnh 0,001557, nhưng trượt clip 0,105700 [−0,038448 … 0,122794]. Chỉ khi bỏ một bản thu thì kết luận mới đảo. Điểm chính giữ nguyên mọi nguồn. [R19](SELF_REVIEW_R19.md) xác định bản thu đó chiếm 86,87% mẫu số clip. Phép bỏ nguồn đổi riêng tiêu chí này ở 24/164 hệ.

**Giới hạn.** Các vòng dùng lại Val. [Có 15 bản](R3_SOURCE_AUDIT.md) trùng tên nghệ sĩ với nhóm học. Cả hai ứng viên R17 đạt ngưỡng stereo nhưng cận SSIM vẫn âm. R18 và R20 được theo dõi riêng. Không dùng lại MAESTRO r05 để xác nhận.

**Việc cần người.** Còn thiếu ba bản phối MedleyDB và phiếu nghe thật. [Giới hạn](BLOCKED_FOR_BAO.md). Chưa có gói khóa, chưa cần phê duyệt. Official Test cần tin nhắn mới đúng gói sau xác nhận. Locked Confirm vẫn đóng.

[Bản thảo qua R16 và R19](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Tái lập](REPRODUCE.md) · [Phản biện](SELF_REVIEW_DISCLOSURE_DRAFT.md). Có khai báo sử dụng AI, nhóm chưa duyệt hoặc nộp bài.

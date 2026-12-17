# SC203 · Bàn giao giữa kỳ V38 sau R35

**Chưa chốt V5.** Trên 560 đoạn từ 80 bản thu phát triển, 29/46 ứng viên đã xét qua ngưỡng tuyệt đối và 5/46 vượt cận SSIM ở cùng chất lượng dự đoán (PQ). Chưa ứng viên nào qua cả hai.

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
| [R18](SELF_REVIEW_R18.md) | Bộ lọc phức chung | 5 | 0/1 | +0,000600 | 0 |
| [R20](SELF_REVIEW_R20.md) | Phân bổ năng lượng theo thời gian | 5 | 0/1 | +0,000263 | 0 |
| [R21](SELF_REVIEW_R21.md) | Giữ hai tổng công suất | 5 | 0/1 | −0,000677 | 0 |
| [R23](SELF_REVIEW_R23.md) | Giữ hai trung bình công suất | 5 | 1/1 | +0,000136 | 0 |
| [R26](SELF_REVIEW_R26.md) | Mạng từ dạng sóng và phép phối | 3 | 0/1 | −0,104811 | 0 |
| [R28](SELF_REVIEW_R28.md) | Chọn theo dấu điều biến | 2 | 0/1 | +0,000261 | 0 |
| [R29](SELF_REVIEW_R29.md) | Chiếu công suất trong từng dải | 3 | 0/1 | +0,001639 | 0 |
| [R31](SELF_REVIEW_R31.md) | Mức và sai phân có dấu | 4 | 0/1 | −0,001817 | 0 |
| [R32](SELF_REVIEW_R32.md) | Xoay pha chung hai kênh | 3 | 0/1 | −0,000014 | 0 |
| [R34](SELF_REVIEW_R34.md) | Giữ mômen stereo cục bộ | 3 | 0/1 | −0,000255 | 0 |
| [R35](SELF_REVIEW_R35.md) | Dự báo cân bằng mid/side | 3 | 0/1 | −0,000033 | 0 |

Bảng ghi khoảng điểm của các ứng viên. [R25](SELF_REVIEW_R25.md) giữ bốn cận dương khi thêm X. [R27](SELF_REVIEW_R27.md) xét 37 ứng viên đầu, n100k5 và h100k5 giữ cận dương trong miền chung. Qua R35 có 220 phương án đăng ký, 200 phân tích đủ và 20 dừng kỹ thuật ở R12. [R30](SELF_REVIEW_R30.md) đã kiểm 42 ứng viên trước R31. Khi bổ sung đủ 197 đối chứng mỗi ứng viên, cả hai cận R16 đều mất. [Các khoảng tin cậy](EVIDENCE_MAP.md).

**Vì sao chưa chọn?** g100k5 trượt stereo. n100k5 trượt PQ, airy và boom. f100k5 trượt PQ và sáu thuộc tính. h100k5 và project29 trượt clip. joint31 trượt clip và cận so với 201 đối chứng. common32 giảm sai số pha nhưng trượt clip và cận. lapped34 gần nền hơn, xa bản sạch hơn, trượt clip 0,108033 và cận −0,000483. [R19](SELF_REVIEW_R19.md) cho thấy một bản chiếm 86,87% mẫu số clip. Giữ mọi nguồn. share35 giảm sai số cân bằng nhưng trượt clip, stereo và cận. project29 có tỷ số 0,189428 so với ngưỡng 0,05 dù cận SSIM dương +0,000311 với 192 đối chứng.

**Giới hạn.** Dùng lại Val, [15 bản](R3_SOURCE_AUDIT.md) trùng tên nghệ sĩ với nhóm học. [R24](SELF_REVIEW_R24.md) cho thấy sự kiện độ rộng tốt lên nhưng hiệp phương sai xấu đi thường gặp hơn ở phiên bản gắn nhãn stereo của cùng bản thu. Chênh 32,55 điểm phần trăm [18,25, 45,73]. Chưa xác nhận độc lập. shape23 qua các ngưỡng và có chênh SSIM dương khi bỏ từng bản. Khi lấy mẫu lại và khớp PQ với 188 đối chứng, cận dưới là −0,000212.

**Việc cần người.** Còn thiếu ba bản phối MedleyDB và phiếu nghe thật. [Giới hạn](BLOCKED_FOR_BAO.md). Chưa có gói khóa, chưa cần phê duyệt. Official Test cần tin nhắn mới đúng gói sau xác nhận. Locked Confirm vẫn đóng.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Tái lập](REPRODUCE.md) · [Phản biện](SELF_REVIEW_MOMENT_DRAFT.md). Bản PDF đến R34. Xem Bảng 6 bài chính và Bảng 72–75 phụ lục. Có khai báo AI. Chưa nộp.

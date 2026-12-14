# Bàn giao Hybrid-V5 · đang thực hiện

**C4 vẫn đóng.** [Cấu hình M0 và SHA](CONFIG_CANDIDATE.md) là mốc tham chiếu, chưa khóa ứng viên. [Bảng điểm và khoảng tin cậy](REPORT_V37.md) dùng Val như tập phát triển.

| Mốc | Đã xác minh | Việc còn lại |
|---|---|---|
| PCM16 | M0 − A0 PQ −0,04576 [−0,08143, −0,01633]. Clip và bright trượt. Cả bốn cấu hình khớp PQ từng clip và đủ 60 guard khi tái lập. | [Cặp đầu](../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) và [cặp sau](../../artifacts/10_extension/v5/post_c3b/r05/parity1.json) đủ để mở A1. |
| A1 và EnvA0 | Đã gửi hai lượt PCM24. [20 kiểm thử quy tắc](../../artifacts/10_extension/v5/post_c3b/r05/qa_selection.json) đạt. | Cần bảng điểm, độ nhạy, kết quả chọn và so M1 cùng PQ. |
| C3d.4, B6, C3e | Đã kiểm đối chứng và 2.940 ID ngoài fold. R1 giảm loss so R0 khi giữ V5 ở 80% đoạn, dưới mức sàng lọc 5%. | M3 phải qua đối chiếu utility trước chấm trên clip dài. |
| Xác nhận | 60 bản MAESTRO, 420 biến thể. 50 ca C5 riêng. Hai quyền tạm đã thu hồi. | Chốt một ứng viên, hai seed bổ sung, chấm độc lập, OOD, bài dài và gói nghe. |

MAESTRO chỉ có piano và dùng RIR Detmold thay cho danh sách OpenAIR chưa xác minh được. Thiếu ba bản MedleyDB đầy đủ và một số bảng lịch sử r04. Xem [việc cần hỗ trợ](BLOCKED_FOR_BAO.md). Chưa có phiếu nghe và chưa mở Official Test.

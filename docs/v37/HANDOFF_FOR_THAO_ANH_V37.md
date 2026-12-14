# Bàn giao Hybrid-V5 · đang thực hiện

**C4 vẫn đóng.** [Cấu hình M0 và SHA](CONFIG_CANDIDATE.md) là mốc tham chiếu, chưa khóa ứng viên. [Bảng điểm và khoảng tin cậy](REPORT_V37.md) dùng Val như tập phát triển.

| Mốc | Đã xác minh | Việc còn lại |
|---|---|---|
| PCM16 | M0 − A0 PQ −0,04576 [−0,08143, −0,01633]. Clip và bright trượt. Cả bốn cấu hình khớp PQ từng clip và đủ 60 guard khi tái lập. | [Cặp đầu](../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) và [cặp sau](../../artifacts/10_extension/v5/post_c3b/r05/parity1.json) đủ để mở A1. |
| A1 và EnvA0 | Đang chấm A1 và hai mức EnvA0 trên cùng waveform. [20 kiểm thử quy tắc](../../artifacts/10_extension/v5/post_c3b/r05/qa_selection.json) đạt. | Cần bảng điểm, độ nhạy, kết quả chọn và so M1 cùng PQ. |
| Đối chứng | [M2](../../artifacts/10_extension/v5/post_c3b/r05/export3/receipt.json) chuyển 156/560 clip về A0. [A0 prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blindref0/receipt.json) đã đủ 560 clip. | Đối chiếu M1 cùng PQ, M2 theo nguồn và M0 prompt chung sau khi chọn κ. |
| C3d.4, B6, C3e | Đã kiểm đối chứng và 2.940 ID ngoài fold. R1 giảm loss so R0 khi giữ V5 ở 80% đoạn, dưới mức sàng lọc 5%. | M3 phải qua đối chiếu utility trước chấm trên clip dài. |
| [O3](../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json) | Giảm MR-STFT 0,03782% [0,01290%, 0,10422%] so với O2 trên 16 nguồn/112 clip. | Không đạt 5%. Chưa mở M4–M7. |
| Xác nhận | 60 bản MAESTRO, 420 biến thể. 50 ca C5 riêng. [Kiểm phần mềm](../../artifacts/10_extension/v5/post_c3b/r05/confirmqa.json) đã qua. Chưa chấm ứng viên. | Chốt một ứng viên, hai seed bổ sung, chấm độc lập, OOD, bài dài và gói nghe. |

MAESTRO chỉ có piano và dùng RIR Detmold thay cho danh sách OpenAIR chưa xác minh được. Thiếu ba bản MedleyDB đầy đủ và một số bảng lịch sử r04. Xem [việc cần hỗ trợ](BLOCKED_FOR_BAO.md). Chưa có phiếu nghe và chưa mở Official Test.

Đã thu hồi quyền tạm của bộ crop C3e. Gói Val có hai quyền đọc riêng cho các phép đối chứng. Cần kiểm thu hồi từng quyền sau khi xong. [Nhật ký truy cập](ACCESS.jsonl)

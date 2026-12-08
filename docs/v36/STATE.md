# Trạng thái V36
Nhánh `bao/v5-blindprompt-ext-valgen`, gốc `1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374`.
DONE — Đã kiểm STOP, dung lượng, tạo nhánh từ origin/main và đặt hai cấu hình bảo vệ push. Hai checkpoint đã khớp SHA-256.
DONE — Đủ bảy ghi chép, khóa 10 ID parity, giao thức W4 và roster IAD 275 nguồn.
DONE — Audit Kaggle R2, val 500 nguồn/3.500 clip, hai giao rỗng, IAD 275, năm shard 700 clip.
DONE — Dữ liệu Dev — WAV input/clean và A0 gốc đã khớp SHA cho 280 clip, gồm 10 clip parity.
DONE — MedleyDB Sample đã chấm đủ 64 hàng, 2 bài/16 clip. ΔPQ so với A0 là −0,0751 cho v3 và −0,0685 cho γ=1. Cả hai ước lượng điểm dưới −0,05.
DONE — Bốn dataset input Dev/parity đã xác minh private. Cả ba trọng số scorer khớp SHA.
DONE — v3 trên CPU: max abs một chunk = 0; sai khác Mel-SSIM toàn clip = −8,86e−8.
DONE — Phép thử BCa và FAD có lặp nguồn đạt đối chiếu độc lập trên Kaggle CPU.
DONE — B2_gamma1 trên Dev 40/280 có PQ 7,598208, Mel-SSIM 0,791036. ΔPQ với A0_gt −0,04703, CI95 [−0,09524 đến −0,00695].
DONE — CPU parity 10/10. Max |ΔPQ| 0,00011826, trung bình |ΔPQ| 0,00002756, chunk v3 = 0. Cả 10 cặp khớp frame và độ trễ. GPU parity R1 cũng đạt 10/10 A0 giống byte với bản gốc, max abs chunk v3 bằng 0.
DONE — Cả 5 shard val đủ input. Đối soát Kaggle private đúng 3.500 ID/500 nguồn, gồm 1.822 FLAC riêng và 1.678 FLAC Parquet. Shard 3 đã qua bước chuẩn bị PCM trên Kaggle CPU, đủ 700/700.
DONE — Scorer phổ trên 10 clip khóa, 20 hàng input/A0. Max |ΔMel-SSIM| 3,38×10⁻⁸, MSD khớp, 7 guard hiện diện khớp danh sách.
BLOCKED_FOR_BAO — Ba đoạn MedleyDB đầy đủ, xem BLOCKED_FOR_BAO.md.
DONE — W4, 40 nguồn/280 clip. BLIND_PROMPT_ALERT do guard trượt từ 0 lên 2 (dark, vocal). ΔPQ v3_blind − A0_blind bằng −0,09457, CI95 [−0,14375 đến −0,05029].
DONE — C1 prompt gốc v1, Kaggle đã xác minh SHA FLAC và PCM của đủ 3.500 clip/500 nguồn, 0 tệp im lặng. Tài khoản aajayagh có quyền Reader và đã đọc đúng manifest cùng một FLAC.
DONE — C1 prompt chung v1, đã kiểm 3.500 FLAC và PCM, 0 tệp im lặng. Cả 3.500 cặp trùng ID, nguồn, shard, SHA input và số frame. Tài khoản aajayagh đã tải đúng manifest và một FLAC.
Lịch kiểm 15 phút của chat mang ID `a20bbb3e-e2e8-49f3-83f9-40ce3309a4fc`. Đã xác minh bản bàn giao trên origin. [Bản bàn giao tại e53517a](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/e53517ab067a0d7d97ac74220d5f80eb6af58759/docs/v36/HANDOFF_FOR_THAO_ANH.md)
END_REASON=ALL_DONE_REPORT_WRITTEN

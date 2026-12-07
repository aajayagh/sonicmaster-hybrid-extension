# Trạng thái V36
Nhánh `bao/v5-blindprompt-ext-valgen`, gốc `1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374`.
DONE — Đã kiểm STOP, dung lượng, tạo nhánh từ origin/main và đặt hai cấu hình bảo vệ push.
DONE — SHA-256 của best.pt và standalone_u.pt khớp hồ sơ khóa.
DONE — Đủ bảy ghi chép, khóa 10 ID parity, giao thức W4 và roster IAD 275 nguồn.
DONE — Audit Kaggle R2, val 500 nguồn/3.500 clip, hai giao rỗng, IAD 275, năm shard 700 clip.
DONE — Dữ liệu Dev — WAV input/clean và A0 gốc đã khớp SHA cho 280 clip, gồm 10 clip parity.
DONE — Kaggle Medley Sample R1 tạo 16 clip đúng tám CASES cho hai bài.
DONE — Scorer PQ trên 10 WAV A0 lưu trữ khớp cột pq_A0 trong 0,00000477.
DONE — Bốn dataset input Dev/parity đã xác minh private. Cả ba trọng số scorer khớp SHA.
DONE — v3 trên CPU: max abs một chunk = 0; sai khác Mel-SSIM toàn clip = −8,86e−8.
DONE — Phép thử BCa và FAD có lặp nguồn đạt đối chiếu độc lập trên Kaggle CPU.
DONE — B2_gamma1 trên Dev 40/280 có PQ 7,598208, Mel-SSIM 0,791036. ΔPQ với A0_gt −0,04703, CI95 [−0,09524 đến −0,00695].
DONE — CPU parity 10/10. Max |ΔPQ| 0,00011826, trung bình |ΔPQ| 0,00002756, chunk v3 = 0. Cả 10 cặp khớp frame và độ trễ.
DONE — Cả 5 shard val đủ input. Đối soát Kaggle private đúng 3.500 ID/500 nguồn, gồm 1.822 FLAC riêng và 1.678 FLAC Parquet.
DONE — Scorer phổ trên 10 clip khóa, 20 hàng input/A0. Max |ΔMel-SSIM| 3,38×10⁻⁸, MSD khớp, 7 guard hiện diện khớp danh sách.
BLOCKED_FOR_BAO — Ba đoạn MedleyDB đầy đủ, xem BLOCKED_FOR_BAO.md.
IN PROGRESS — Đã gửi 3 shard W4 CPU (98/91/91 clip) và 2 shard MedleyDB CPU (8/8 clip). Xuất A0 val còn chờ GPU parity R1.
Automation của chat — `a20bbb3e-e2e8-49f3-83f9-40ce3309a4fc`, mỗi 15 phút.
END_REASON=ACTIVE_WORK

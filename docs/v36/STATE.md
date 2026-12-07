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
DONE — B2_gamma1 đạt cả hai dung sai trên Dev 40 nguồn/280 clip. All PQ 7,598208 và Mel-SSIM 0,791036.
IN PROGRESS — GPU parity R1 xếp hàng. A0 CPU clip đầu lệch −0,00001335 PQ. Đang kiểm 9 clip còn lại cho MedleyDB và đo ΔPQ γ=1 với A0_gt.
IN PROGRESS — Val 0, 2, 3, 4 đủ 2.800 input. Shard 1 R3 đã gửi với 369 FLAC Parquet của R2, còn 7 biến thể nguồn 781886.
DONE — Scorer phổ trên 10 clip khóa, 20 hàng input/A0. Max |ΔMel-SSIM| 3,38×10⁻⁸, MSD khớp, 7 guard hiện diện khớp danh sách.
BLOCKED_FOR_BAO — Ba đoạn MedleyDB đầy đủ, xem BLOCKED_FOR_BAO.md.
NOT STARTED — Điểm W4, điểm MedleyDB và xuất A0 val.
Automation của chat — `a20bbb3e-e2e8-49f3-83f9-40ce3309a4fc`, mỗi 15 phút.
END_REASON=ACTIVE_WORK

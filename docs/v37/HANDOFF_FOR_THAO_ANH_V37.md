# Hybrid-V5 · kết quả đến 15/12/2026

**Không chạy C4.** [M0-PCM24](CONFIG_CANDIDATE.md) là ứng viên nghiên cứu duy nhất. Cả Val và [tập xác nhận độc lập](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) đều trượt. Giữ checkpoint c4_v3_learned epoch 20, γ=1 khi suy luận, F111, κ=0 và seed 20261201. SHA-256 `452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50`.

| Val 80 nguồn / 560 clip | PQ | SSIM | KL×1000 | FAD | Clip | Bright |
|---|---:|---:|---:|---:|---:|---:|
| A0 gốc | 7,64685 | 0,59811 | 0,84368 | 0,13276 | Mốc | Mốc |
| M0 PCM16 | 7,60109 | 0,78908 | 0,75480 | 0,07913 | +0,33071 | +0,06282 |
| M0 PCM24 | 7,60109 | 0,78908 | 0,75479 | 0,07887 | +0,08409 | +0,06282 |
| EnvA0 κ=0,5 | 7,60080 | 0,79044 | 0,72761 | 0,07808 | +0,08203 | +0,03450 |
| EnvA0 κ=1 | 7,59701 | 0,79024 | 0,76225 | 0,07837 | +0,07988 | +0,00684 |

**Val phát triển.** [ΔPQ của M0-PCM24 so A0](../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv) là −0,04576 [−0,08143, −0,01634]. Đạt biên −0,05 theo điểm, qua SSIM và KL, nhưng clip và bright vượt +0,05. Khi [bỏ riêng từng nguồn](NO_C4_REPORT.md), 1458848 làm clip về −0,03189 và 1466090 làm bright về +0,02410. Giữ tất cả nguồn. EnvA0 vẫn trượt clip và nằm ngoài miền PQ của M1. [M2, M3 và codec](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) không qua sàng lọc.

**Xác nhận độc lập.** Trên [60 bản piano MAESTRO, 420 clip](../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json), PQ của M0 là 7,33562 so với 7,52852 của A0. ΔPQ −0,19290 [−0,23107, −0,15984]. SSIM tăng 0,12864 và FAD giảm 0,12018. [Punch](../../artifacts/10_extension/v5/post_c3b/r05/independent_guards.csv) +0,19929 [0,09183, 0,33930] vẫn trượt khi bỏ bất kỳ nguồn nào. Thiếu vocal và dùng RIR Detmold. Không ngoại suy sang mọi thể loại.

**Kiểm tra bổ sung.** [Prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blind_contrasts.csv) cho ΔPQ −0,06198 so A0 cùng prompt, trượt clip và dark. [MedleyDB](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) cho ΔPQ +0,22658 trên Rainfall và −0,20032 trên Scotch Morris. Hai bài chỉ có giá trị mô tả. [Còn thiếu ba bản phối](BLOCKED_FOR_BAO.md).

**Độ ổn định và phạm vi còn lại.** [Seed 20261202](../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json) đã chấm đủ 560 clip. [Seed 20261203](../../artifacts/10_extension/v5/post_c3b/r05/seed20261203/receipt.json) đã chọn epoch 20, [xuất đủ 560 clip](../../artifacts/10_extension/v5/post_c3b/r05/seedeval12/seeds_manifest.json) và đã gửi chấm. Chưa đủ số đa seed, C5 hoặc bài dài. [Gói nghe](LISTENING_PACK.md) đã kiểm, chưa phát phiếu. Hai tập khóa vẫn đóng.

[Báo cáo](REPORT_V37.md) · [Lý do đóng C4](NO_C4_REPORT.md) · [Kiểm tra từ Git](REPRODUCE.md) · [Tiến độ](STATE.md)

# Hybrid-V5 · bàn giao kết quả Val, cập nhật 15/12/2026

**Đã chốt một ứng viên nghiên cứu. C4 đóng.** [M0-PCM24](CONFIG_CANDIDATE.md) dùng c4_v3_learned epoch 20, ghi đè γ=1 khi suy luận, F111, κ=0 và seed 20261201. SHA-256 checkpoint `452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50`. Luật A1 không chọn được cấu hình qua gate. EnvA0 cũng không có mức đạt nên giữ M0 để xác nhận theo phương án dự phòng.

| Val 80 nguồn / 560 clip | PQ | SSIM | KL×1000 | FAD | Clip | Bright |
|---|---:|---:|---:|---:|---:|---:|
| A0 gốc | 7,64685 | 0,59811 | 0,84368 | 0,13276 | Mốc | Mốc |
| M0 PCM16 | 7,60109 | 0,78908 | 0,75480 | 0,07913 | +0,33071 | +0,06282 |
| M0 PCM24 | 7,60109 | 0,78908 | 0,75479 | 0,07887 | +0,08409 | +0,06282 |
| EnvA0 κ=0,5 | 7,60080 | 0,79044 | 0,72761 | 0,07808 | +0,08203 | +0,03450 |
| EnvA0 κ=1 | 7,59701 | 0,79024 | 0,76225 | 0,07837 | +0,07988 | +0,00684 |

[Điểm và CI](REPORT_V37.md) · [So sánh M0–M7](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) · [Độ nhạy](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv) · [Đường M1](../../artifacts/10_extension/v5/post_c3b/r05/plot/pareto_detail.png). ΔPQ M0-PCM24 so A0 là −0,04576 [−0,08143, −0,01634]. M0 qua biên PQ theo điểm, KL và SSIM nhưng hai guard vượt +0,05. Bỏ riêng 1458848 làm clip về −0,03189, bỏ 1466090 làm bright về +0,02410. Giữ mọi nguồn. Cả hai mức EnvA0 dương nằm ngoài miền PQ của M1.

**Điểm yếu nằm ở nhóm reverb.** [ΔPQ của M0 so A0](../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv) là −0,11263 [−0,15374, −0,07997] trên 214 clip có reverb và −0,00441 [−0,05296, +0,03390] trên 346 clip còn lại. Hai mức EnvA0 cải thiện nhẹ PQ ở nhóm reverb nhưng làm giảm PQ ở nhóm còn lại.

**T5 đã xong. M3 chưa đủ điều kiện thay M0.** [Khi giữ V5 trên 404 clip](../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json), M3 loại 95,88% tổng thiệt hại ở nhóm M0 thua A0. So với M2, mức giảm MR-STFT trung bình là −0,29% [−0,89%, +0,36%], dưới mức yêu cầu 5%. Bright còn +0,06355. [Thử bù sai khác codec](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) làm MR-STFT tăng 22,78% [18,67%, 27,60%] so A0. Giữ teacher gốc.

**Prompt chung.** [M0 so với A0 khi cùng dùng prompt chung](../../artifacts/10_extension/v5/post_c3b/r05/blind_contrasts.csv) có ΔPQ −0,06198 [−0,09814, −0,03272], trượt clip và dark. Riêng việc đổi prompt cho M0 làm PQ giảm 0,01819.

**MedleyDB, 2 bài và 16 clip.** [Hiệu PQ của M0 so A0](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) là +0,22658 trên Rainfall và −0,20032 trên Scotch Morris. Hiệu gộp +0,01313 chỉ mang tính mô tả. Còn thiếu ba bản phối.

**Việc còn lại.** [Seed 20261202](../../artifacts/10_extension/v5/post_c3b/r05/seed20261202/receipt.json) đã [chấm đủ 560 clip Val](../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json). Seed 20261203 đã gửi. Chưa kết luận đa seed. Đã kiểm 470 đầu ra A0, đã đối chiếu [420 clip độc lập](../../artifacts/10_extension/v5/post_c3b/r05/cohortcheck0/cohortcheck.json) và hoàn thành [một lượt suy luận duy nhất](../../artifacts/10_extension/v5/post_c3b/r05/independent/independent_manifest.json). Đang chấm bốn hệ, chưa có điểm độc lập. MAESTRO chỉ có piano, dùng RIR Detmold thay cho danh sách OpenAIR chưa xác minh được. Còn C5 và bài dài. Đã kiểm [gói nghe nội bộ](LISTENING_PACK.md) gồm 40 câu từ 40 nguồn Val, chưa phát. Chưa có phiếu nghe thật. [Sáu bảng r04](RECONCILE.md) đã đủ.

[Không chạy C4](NO_C4_REPORT.md). Điều kiện Val đã trượt. Chưa mở hai tập khóa. [Mã và bằng chứng chọn](../../artifacts/10_extension/v5/post_c3b/r05/candidate.json) · [Kiểm tra từ Git](REPRODUCE.md) · [Tiến độ](STATE.md)

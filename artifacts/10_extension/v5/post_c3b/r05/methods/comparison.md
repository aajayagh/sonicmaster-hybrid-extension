# Hybrid-V5 · so sánh các phương pháp trên Val

**Giữ M0-PCM24 để xác nhận nghiên cứu. Không có phương pháp đã chấm nào đủ điều kiện mở C4.** M3 loại nhiều thiệt hại ở nhóm M0 thua nhưng trượt bright và không giảm loss trung bình so M2. M2 giảm thiệt hại trên những clip M0 thua A0 nhưng tăng loss trung bình và vẫn trượt bright. Chuyển đường bao phổ từ A0 sửa được bright, còn clip vẫn trượt. [Ứng viên duy nhất](../candidate.json) dùng γ=1 khi suy luận, F111, κ=0 và seed 20261201. [Quyết định và các ngưỡng](../decision_v37.json).

## Chất lượng và điều kiện chọn

Trên Val phát triển, mỗi hàng dùng cùng 560 clip từ 80 nguồn. Nhóm reverb có 214 clip từ 79 nguồn. A0 giữ PCM16 phát hành. Các đầu ra V5 dùng FLAC PCM24. Mỗi CI95 dưới đây ghép theo nguồn với 10.000 lượt, seed 42. M3 chọn A0 hoặc V5 theo rủi ro dự báo từ 28 đặc trưng radar. Phép so chính giữ V5 ở 404 clip như M2. M1 tăng mức dùng tín hiệu A0 bằng hệ số r cố định. M2 trả cả đoạn về A0 khi utility hiệu dụng trung bình đạt 0,5. [Công thức M1, M2](../protocol_envA0.json) · [Luật M3](../protocol_M3.json). PQ và SSIM cao hơn tốt hơn. FAD, KL và MSD thấp hơn tốt hơn.

| Phương pháp | PQ | ΔPQ so A0 [CI95] | SSIM | KL×1000 | FAD | PQ reverb | MSD reverb | Điều kiện trượt |
|---|---:|---|---:|---:|---:|---:|---:|---|
| A0 | 7,64685 | Mốc | 0,59811 | 0,84368 | 0,13276 | 7,46807 | 0,37730 | Mốc |
| M0 | 7,60109 | −0,04576 [−0,08143, −0,01634] | 0,78908 | 0,75479 | 0,07887 | 7,35545 | 0,37857 | bright, clip |
| EnvA0 κ=0,5 | 7,60080 | −0,04606 [−0,08211, −0,01664] | 0,79044 | 0,72761 | 0,07808 | 7,36046 | 0,37687 | clip |
| EnvA0 κ=1 | 7,59701 | −0,04984 [−0,08659, −0,01982] | 0,79024 | 0,76225 | 0,07837 | 7,36249 | 0,37614 | clip |
| M1 r=0,25 | 7,61487 | −0,03198 [−0,06057, −0,00936] | 0,77253 | 0,72770 | 0,09201 | 7,38711 | 0,37699 | clip |
| M1 r=0,5 | 7,62415 | −0,02270 [−0,03801, −0,01022] | 0,70972 | 0,75821 | 0,12474 | 7,42464 | 0,37654 | clip, punch, SSIM |
| M1 r=0,75 | 7,64361 | −0,00324 [−0,00846, +0,00152] | 0,64597 | 0,78217 | 0,14080 | 7,45571 | 0,37637 | clip, punch, SSIM |
| M1 r=1 | 7,64758 | +0,00073 [−0,00118, +0,00305] | 0,59784 | 0,84320 | 0,13274 | 7,46982 | 0,37761 | SSIM |
| M2 | 7,61443 | −0,03243 [−0,06631, −0,00541] | 0,78207 | 0,76146 | 0,07640 | 7,38173 | 0,37821 | bright |
| M3, R1 giữ 404 | 7,62120 | −0,02565 [−0,05801, +0,00045] | 0,77403 | 0,75223 | 0,07956 | 7,38515 | 0,37734 | bright |

[M3 PCM24](../m31/result.json) · [Bảng điểm](../val_systems.csv) · [Hiệu ghép cặp và CI](../val_contrasts.csv) · [Guard theo thuộc tính](../val_guards.csv). Mọi hàng V5 trong bảng đạt biên PQ −0,05 so A0 theo điểm. M1 trượt yêu cầu tăng SSIM ít nhất 0,12 ở r=0,5, r=0,75 và r=1. Chỉ r=1 qua mọi guard. Đầu ra r=1 gần A0 đã căn thời gian, nên vẫn giữ A0 phát hành làm mốc riêng. [Kiểm tra hai đầu dải r](../m1tail0/m1_tail.json).

[Đường Pareto M1](../plot/pareto_detail.png) không bao phủ mức PQ quan sát của cả hai mức κ dương. [Kết quả so cùng PQ](../env_result.json) có 3.755 và 151 lượt nội suy hợp lệ trong 10.000 lượt, đều dưới 9.500. Không đủ bằng chứng kết luận EnvA0 cải thiện SSIM tại cùng PQ.

## Lợi ích trung bình và các ca thiệt hại lớn

H là MR-STFT của hệ đang xét trừ MR-STFT của A0 trên cùng clip. H dương nghĩa là hệ có loss lớn hơn A0. Tỷ lệ giữ lợi ích tính trên 515 clip M0 thắng A0. Tỷ lệ loại thiệt hại tính trên 45 clip M0 thua. Hai tỷ lệ đều tính theo tổng độ lớn của chênh lệch. CVaR90 là trung bình 56 giá trị H lớn nhất. Số âm ở cột giảm loss nghĩa là loss tăng.

| Phương pháp | MR-STFT | Giảm loss so M0 [CI95] | Giữ lợi ích | Loại thiệt hại | P95 của H | CVaR90 |
|---|---:|---|---:|---:|---:|---:|
| M0 | 1,02457 | Mốc | Mốc | Mốc | 0,00826 | 0,06178 |
| M1 r=0,25 | 1,10866 | −8,21% [−9,18%, −7,17%] | 76,34% | 4,80% | 0,00797 | 0,05939 |
| M1 r=0,5 | 1,23944 | −20,97% [−23,15%, −18,56%] | 39,75% | 1,46% | 0,01408 | 0,06368 |
| M1 r=0,75 | 1,32479 | −29,30% [−32,41%, −25,88%] | 15,63% | 22,43% | 0,02095 | 0,05750 |
| M1 r=1 | 1,37625 | −34,32% [−38,13%, −29,84%] | 0,01% | 92,69% | 0,00717 | 0,01476 |
| M2 | 1,03412 | −0,93% [−1,30%, −0,45%] | 96,37% | 54,41% | 0,00000 | 0,02826 |
| M3, R1 giữ 404 | 1,03717 | −1,23% [−1,76%, −0,07%] | 94,80% | 95,88% | 0,00000 | 0,00255 |

[M3](../m31/result.json) · [M1](../m1tail0/m1_tail.json) · [M0 và M2](../m2tail0/m2_tail.json). M2 trả 156 clip về A0, giảm CVaR90 của H từ 0,06178 xuống 0,02826. MR-STFT trung bình lại tăng 0,00956 [0,00474, 0,01329]. Cả M1 lẫn M2 đều không đạt mức giảm loss 5% đã đăng ký.

### M3 và M2 khi cùng trả 156 clip về A0

[Trên PCM24](../m31/result.json), M3 có ΔMR-STFT +0,00304 [−0,00380, +0,00924] so M2. Mức giảm loss tương đối là −0,29% [−0,89%, +0,36%]. M3 đạt các biên ΔPQ và ΔFAD theo điểm nhưng chưa đạt mức giảm loss 5% với cận dưới CI dương. CVaR90 thấp hơn theo điểm. M3 giữ ít lợi ích hơn trên nhóm M0 thắng A0. Tỷ lệ loại thiệt hại chỉ đo trên nhóm M0 thua, không phải tỷ lệ giảm loss toàn tập.

[Trên PCM16](../m30/result.json), ΔMR-STFT của M3 so M2 cũng dương, +0,00256 [−0,00452, +0,00814]. Cả hai định dạng đều trượt bright. [Chi tiết các phép so, chi phí và sai lệch nhỏ của M2](../../../../../../docs/v37/REPORT_V37.md).

## Độ nhạy khi bỏ từng nguồn

**Nguồn 1458848 có ảnh hưởng lớn đến guard clip.** Đây là nguồn duy nhất khiến kết luận của guard clip đảo khi bỏ riêng ở từng hàng dưới đây. Tính trên 63 nguồn, 96 đoạn có suy hao clipping. Dùng toàn bộ nguồn khi xét ngưỡng +0,05.

| Hệ | Guard clip [CI95] | Khi bỏ riêng 1458848 | Tỷ số theo median |
|---|---|---:|---:|
| M0 | +0,08409 [−0,04607, +0,09920] | −0,03189 | −0,00183 |
| EnvA0 κ=0,5 | +0,08203 [−0,04208, +0,09648] | −0,02831 | −0,00101 |
| EnvA0 κ=1 | +0,07988 [−0,03904, +0,09373] | −0,02507 | −0,00003 |
| M1 r=0,25 | +1,39123 [−0,03546, +1,57719] | −0,02414 | −0,00077 |
| M1 r=0,5 | +1,00623 [−0,01263, +1,13963] | −0,00779 | −0,00030 |
| M1 r=0,75 | +0,32543 [+0,00093, +0,36808] | +0,00302 | +0,00075 |

**Punch vẫn trượt sau mọi lần bỏ một nguồn.** Ở M1 r=0,5, guard punch là +0,13399 [0,07460, 0,20030]. Ở r=0,75, giá trị là +0,17630 [0,11988, 0,23789]. Cả hai dựa trên 40 clip từ 36 nguồn. M2 đạt clip nhưng bright còn +0,05694 trên 30 clip từ 28 nguồn. Khi bỏ riêng từng nguồn 1466090, 1806770 hoặc 751372, bright của M2 lần lượt về +0,01747, +0,04360 hoặc +0,04203. [Chi tiết từng nguồn](../env_result.json) nằm trong trường `guards`, theo từng hệ, thuộc tính và `leave_source_out`.

M3 đạt clip ở −0,00383 và trượt bright ở +0,06355 [−0,01004, +0,18578]. Chỉ hai lần bỏ từng nguồn làm bright đổi kết luận, 1466090 đưa về +0,02492 và 751372 đưa về +0,04880. [Giữ tất cả nguồn trong kết quả chính](../m31/result.json).

## Các nhánh chẩn đoán

| Nhánh | Bằng chứng và quyết định |
|---|---|
| M3 | [R1 thắng R0 trên crop](../c3e/risk_coverage.csv) ở mức giữ V5 80%. [Trên toàn clip PCM24](../m31/result.json), R1 không giảm loss so với R0 ở mức giữ 404 hay 448 clip. Không mở R3–R5 hoặc MLP. |
| M4, M5 thích nghi | [O3](../oracle0/result.json) giảm MR-STFT 0,03782% [0,01290%, 0,10422%] trên 16 nguồn và 112 clip. Chưa đủ căn cứ mở xử lý cục bộ. Các mức r cố định đã được kiểm ở M1. |
| M6, M7 | [Thiếu điều kiện để huấn luyện](../decision_v37.json). M5 thích nghi chưa mở, M6 và M7 chưa có đối chứng vòng trước đủ điều kiện. |

[C3d.6](../codec0/codec_paired.json) thử cộng vào X phần chênh giữa A0 và tín hiệu chỉ đi qua codec. Trên cùng 560 clip, MR-STFT tăng 22,78% [18,67%, 27,60%] so A0. Do trượt tiêu chí loss, không thay đầu vào A0 trong decoder. [Kết luận T5](../decision_v37.json) giữ nguyên M0-PCM24 cho xác nhận nghiên cứu.

[Toàn bộ kết quả và giới hạn](../../../../../../docs/v37/REPORT_V37.md) · [Lý do đóng C4](../../../../../../docs/v37/NO_C4_REPORT.md)

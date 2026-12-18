# Hybrid V5 · Kế hoạch chẩn đoán và cải thiện sau C3b

**Ngày lập 12/12/2026 · Bắt đầu ở C3c.1 · C4 đang dừng.** Mục tiêu là xác định khi nào V5 làm mất lợi ích A0 đã mang lại, tìm thành phần gây ra tổn thất và kiểm tra xem có thể nhận biết rủi ro khi suy luận hay không. Kết quả có thể dẫn tới sửa quy trình xuất audio, sửa định tuyến, hoặc giữ kiến trúc hiện tại nếu chưa có bằng chứng cải thiện.

## 0. Bảng theo dõi

[Hướng dẫn chạy lại và biên nhận checkpoint C3](../../V5_C3_REPRODUCE.md)

Mỗi lần làm một dòng. Khi xong, đánh dấu, ghi đường dẫn kết quả, mã phiên bản, ngày chạy và quyết định vào cuối file. Các thư mục đầu ra dưới đây tính từ `artifacts/10_extension/v5/post_c3b/<run_id>/`. Chọn một `run_id` cho mỗi phiên bản giao thức, ví dụ `r01`.

| Xong | Bước | Công việc | Đầu ra chính | Điều kiện bắt đầu |
|---|---|---|---|---|
| [x] | C3b | Chấm 3 cấu hình clean, 560 clip | [Quyết định](../../../artifacts/10_extension/v5/clean_retrain/c3b/summary.json) | Cả ba trượt guard |
| [x] | Thăm dò | Tách 8 tổ hợp trên 2 mẫu, 3 cấu hình | [54 phép đo gồm cả nhánh P](../../../artifacts/10_extension/v5/clean_retrain/c3b/edge_cases.json) | Chỉ dùng để xây giả thuyết |
| [x] | C3c.1 | Thống kê tổn thất so với A0 | `r01/c3c/harm_by_tag.csv`, `r01/c3c/harm_by_clip.csv`, `r01/c3c/leave_source_out.csv` | Đối chiếu đủ 45 guard |
| [x] | C3c.2 | Kiểm tra parity, ghi gate, pha và năng lượng | `r04/c3c/telemetry/`, `r04/c3c/parity.json` | r04 đã nhận đủ 560 ID. Phân tích hướng đổi phổ chạy cùng lượt C3d |
| [x] | C3c.3 | Tách ảnh hưởng RMS, clipping và lượng tử hóa | `c3c/export.csv`, `c3c/export_summary.md` | Dùng waveform float ở C3c.2 |
| [x] | C3d.1 | Render và chấm tám tổ hợp trên cùng checkpoint | `r04/c3d/clips/`, `r04/c3d/protocol.json` | Đủ 560 clip từ 80 nguồn |
| [x] | C3d.2 | Tính hiệu ứng và tương tác chính | `r04/c3d/effects.csv`, `r04/c3d/interaction_ci.json`, `r04/c3d/factorial_fad.json` | Đủ tám tổ hợp cho từng ID |
| [x] | C3d.3 | Đo mức cải thiện của O1/O2 khi biết clean | `r04/c3d/oracle_screen.json`, `r04/c3d/decision.json` | O3 còn phụ thuộc bằng chứng về lợi ích cục bộ |
| [ ] | C3d.4 | Kiểm tra gate có dùng đúng thông tin và vị trí | `r04/c3d_controls/controls.csv`, `r04/c3d_controls/control_summary.json` | Đã gửi hai shard Private, mỗi shard 280 clip. Kiểm F111 ngay khi render |
| [x] | C3d.5 | Quét cường độ dùng A0 theo công thức M5 | `r04/c3d/strength.csv`, `r04/c3d/strength_summary.json` | F111 là cấu hình cố định có MR-STFT tốt nhất trong lượt quét |
| [ ] | C3d.6 | Tách ảnh hưởng codec trên một nhánh thử riêng | `c3d/codec_parity.json`, `c3d/codec.csv` | Chỉ khi nghi mất thông tin do codec và có thể tái tạo đúng A0 |
| [ ] | C3e | Dự đoán rủi ro ngoài fold theo nguồn | `c3e/oof/`, `c3e/risk_coverage.csv` | Oracle cho thấy còn dư địa |
| [ ] | M | Đối chứng M0–M7 theo từng vòng | `methods/comparison.md` | Chọn nhánh bằng kết quả C3d/C3e |
| [ ] | Xác nhận | Đa seed, dữ liệu độc lập, OOD, nghe mù | `confirm/decision.json` | Đóng băng công thức và tiêu chí |
| [ ] | C4 | Trở về giao thức test 7.000 | `clean_retrain/locked_c4_selection.json` | Chỉ khi đủ điều kiện khóa |
| [x] | V37 / C3d.4 | Đã kiểm cả hai shard, 80 nguồn và 560 clip | [Đối chứng gate](../../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json) | Dịch gate làm giảm PQ nhẹ |
| [x] | V37 / C3d.6 | Khớp PCM16 của A0 trên 560 clip, T làm tăng loss 22,78% | [Đối chứng codec](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) | Không thay đầu vào A0 |
| [x] | V37 / C3e và M | Đủ 2.940 crop ngoài fold, đã đối chiếu M1–M3 trên Val. M4–M7 chưa đạt điều kiện mở | [So sánh](../../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) · [Quyết định T5](../../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json) | [M0-PCM24](../../v37/CONFIG_CANDIDATE.md) là ứng viên nghiên cứu. [C4 đóng](../../v37/NO_C4_REPORT.md) |

**Tiến độ ngày 13/12/2026.** C3d đã chấm đủ 560 clip và có kết quả factorial, PQ, FAD và quét cường độ. O1 giảm MR-STFT 0,70% so với M0. O2 giảm thêm 0,48% so với O1. Cả hai thấp hơn mức sàng lọc 5%. Guard clip của O2 giảm từ +0,3307 xuống −0,0604, còn guard bright xấp xỉ +0,0628. C3d.4 vẫn đang mở. [Kết quả oracle](../../../artifacts/10_extension/v5/post_c3b/r04/c3d/oracle_screen.json) · [Quyết định](../../../artifacts/10_extension/v5/post_c3b/r04/c3d/decision.json)

### Việc cần làm theo thứ tự

1. **Đang chờ dữ liệu r04.** Đã nhận 280/560 clip từ shard 0 local và 1, 3, 5 nhóm A. Còn shard 2, 4, 6, 7 nhóm B. Chỉ nhận một bản hợp lệ mỗi ID nếu hai lượt cùng hoàn thành. Kiểm tra biên nhận trả hai notebook nguồn về Private và xác minh tài khoản phụ mất quyền đọc sau lượt mượn dữ liệu.
2. **Khép C3c.2–3.** Kiểm đủ 560 ID, 80 nguồn, hash, parity và giá trị hữu hạn. Chạy `v5_c3c_summarize`, kiểm `parity.json`, `routing_by_group.csv`, `export_summary.md` và phân tích bổ sung theo §2. Chạy `v5_c3d_guard_effects` cho bright/clip. Kết quả hai guard chỉ là kiểm tra sớm của C3d.
3. **Hoàn tất C3d.1–3.** Bổ sung phần chấm còn thiếu cho 4.480 cặp, kiểm hai đầu F000/F111, đo hiệu ứng và oracle O1/O2. Chỉ mở O3 khi cần quyết định cục bộ. Có thể thu đối chứng C3d.4 cùng lượt render sau kiểm parity. Chạy C3d.5–6 theo điều kiện, ghi cả lý do bỏ qua vào `decision.json`.
4. **Chọn một thay đổi để kiểm tra.** Nếu export giải thích phần tụt, xác minh cách xuất trước. Nếu hệ số chung đủ tốt, thử M1 trước khi train. Chỉ tạo dữ liệu ngoài fold C3e khi oracle có lợi ích vượt phương án đơn giản. Xác nhận độc lập theo §6 trước khi mở C4.

## 1. Điểm xuất phát và các ràng buộc

### 1.1. Bằng chứng đã có

| Thí nghiệm | Quan sát | Cách sử dụng |
|---|---|---|
| E2, E4 trên Pilot Dev 280 | Đã thay radar bằng oracle modulation giữa keepP và A0, thử cả gamma học và gamma 1 | Dùng làm mốc khi xem xét target |
| E3 trên cùng checkpoint | Ba cổng lấy từ các proxy riêng. So với E4 cùng pha và gamma, ΔPQ All −0,0625, Reverb −0,1330 | Cần đo trực tiếp tương tác sau render trước khi đề xuất thêm head |
| V5 Iter1, B4–B6 | Đã thử học lại utility, thay target, so sánh local/global và trọng số loss | Đối chiếu khi chọn baseline, tránh train trùng |
| Clean Val 560 | Cả ba cấu hình đạt KL và SSIM. Fixed trượt clip +2,4798. Learned trượt clip +0,3762 và bright +0,0669. Learned chạy gamma 1 trượt clip +0,3307 và bright +0,0628 | Dùng learned chạy gamma 1 làm mốc chẩn đoán M0 |
| 1458848_deg7 | big + clip + mud. Sai số flatness của M0 trước xuất 0,000977, sau PCM16 0,002401. Phần thay đổi tập trung ở frame nhỏ hơn −60 dBFS | Kiểm tra độ nhạy export và phần sai số còn lại trước xuất |
| 1466090_deg4 | bright. Năng lượng trên 6 kHz của clean 3,13%, A0 3,47%, M0 4,76%. Pha gần như bỏ A0. Biên độ dành khoảng 2,17% cho A0 theo thống kê đã đo | Kiểm tra khi nào định tuyến bỏ qua A0 có lợi |

E3 dùng utility biên độ theo log-magnitude, pha theo E2 và residual theo chênh lệch bật/tắt residual. E3 thay hai cổng cùng lúc so với E4. Kết quả này chưa xác định riêng cổng nào gây giảm PQ hoặc liệu ba head học chung sẽ hành xử ra sao. [Mã E3/E4](../../../scripts/extension/v5_oracle_b2_dev_gpu.py#L279) · [Kết quả cũ](../../../artifacts/10_extension/v5/oracle_b2_dev280/results_table.md) · [Diary](../../../SONICMASTER_DIARY.md#L807)

### 1.2. Giao thức chung

- Dùng đúng split C3 gồm 420 nguồn train và 80 nguồn validation, mỗi nguồn 7 biến thể. Chấm toàn bộ 560 clip với 1.320.960 frame stereo tại 44,1 kHz, đúng đoạn C3b. Train hiện có 2.940 crop. Nếu cần huấn luyện trên bản dài, phải chuẩn bị riêng audio train tương ứng và kiểm tra hash.
- Quy ước `X` là input, `S` là A0 prompt gốc, `C` là clean, `P` là đầu ra predictive trước residual, `Y` là V5 đầy đủ. M0 dùng `c4_v3_learned_gamma1`. Giữ cả `c4_v3_learned`, `c4_gamma1_fixed` và Base-CTF để kiểm tra độ nhạy. Phân biệt checkpoint train gamma cố định với thao tác đặt gamma khi suy luận.
- Giữ nguyên các file C3b. Đọc hash checkpoint, split, manifest, scorer và chế độ inference từ biên nhận. Lưu `protocol.json` gồm các hash, commit và hash code đang chạy, phiên bản thư viện, seed, ngưỡng, định nghĩa metric và danh sách arm trước mỗi vòng. Kiểm tra cache theo toàn bộ cấu hình. Ghi file tạm rồi đổi tên sau kiểm tra. Khi chạy lại chỉ tiếp tục shard có cùng giao thức và thiếu kết quả hợp lệ.
- Mọi chia tập, bootstrap và kiểm tra trùng lặp dùng `source_id`. Mỗi lượt bootstrap lấy lại toàn bộ biến thể của cùng nguồn ở tất cả arm. Dùng 10.000 lượt với seed 42 cho phân tích mới, báo CI 95%, số nguồn và số clip. Giữ BCa/jackknife theo plan khi xác nhận. Tính lại tỷ số từ tử và mẫu từng lượt. Báo số lượt không xác định khi thiếu nhãn hoặc mẫu số bằng 0.
- Tổng hợp các nhóm All, Reverb, Non-Reverb, Single, Double, Triple và từng guard đủ mẫu. Dùng PQ, SSIM, KL×1000, Reverb MSD, 15 guards và FAD-CLAP pooled. FAD tính từ embeddings của cả nhóm. Chỉ dùng nhãn suy hao và clean để tạo target hoặc đánh giá. Kiểm tra feature trước inference để phát hiện rò rỉ.
- Val 560 đã được xem để hình thành giả thuyết. Ghi rõ đây là tập phát triển. Hai mẫu bất thường luôn nằm trong điểm chính. Báo phân tích bỏ từng nguồn riêng để đo độ nhạy. Giữ Official Test 7.000 đóng cho tới bước C4. [Quy tắc ban đầu](PLAN_HYBRID_V5_FINAL.md#L188)

## 2. C3c · Xác định mẫu nào mất lợi ích và vì sao

### C3c.1 · Thống kê trước khi render

**Chạy nhanh từ thư mục gốc bằng PowerShell.** Lệnh chỉ đọc spectral.json, đối chiếu số ID, tính lại guard và đếm các trường hợp A0 cải thiện rồi V5 làm giảm lợi ích.

```powershell
@'
import json
from pathlib import Path

root = Path("artifacts/10_extension/v5/clean_retrain/c3b")
data = json.loads((root / "spectral.json").read_text())
summary = json.loads((root / "summary.json").read_text())
arm = "c4_v3_learned_gamma1"
assert len(data) == 560
print("tag n A0_better_than_input V5_loses_benefit guard")
for tag, entry in summary["guards"][arm]["attributes"].items():
    rows = [
        tuple(row[key]["guard_errors"][tag] for key in ("input", "A0", arm))
        for row in data.values() if tag in row["input"]["guard_errors"]
    ]
    assert len(rows) == entry["n"]
    if not entry["eligible"]:
        continue
    delta = sum(y - s for x, s, y in rows) / sum(x for x, s, y in rows)
    assert abs(delta - entry["normalized_vs_A0"]) < 1e-8
    print(tag, len(rows), sum(s < x for x, s, y in rows),
          sum(s < x and y > s for x, s, y in rows), round(delta, 5))
'@ | D:\Miniconda\python.exe -
```

**Mốc kiểm tra.** Bright có 30 mẫu, A0 cải thiện 28, M0 mất một phần lợi ích ở 15 trong 28 mẫu, guard +0,06282. Clip có 96 mẫu, các số tương ứng là 73, 27 và +0,33071. Đây là số lần sai số tăng, kể cả mức tăng rất nhỏ.

**Quy trình đã thực hiện ở C3c.1**

1. Ghép [điểm phổ](../../../artifacts/10_extension/v5/clean_retrain/c3b/spectral.json), [PQ](../../../artifacts/10_extension/v5/clean_retrain/c3b/pq.json) và manifest bằng `sample_id`. Xác nhận đủ 80 nguồn × 7 ID, không trùng. Chỉ so sánh các arm có điểm cùng loại.
2. Với mỗi thuộc tính có nhãn, lấy sai số tuyệt đối so với clean của X, S, Y lần lượt là `eX, eS, eY`. Tính `B_A0 = eX − eS`, `B_V5 = eX − eY`, `H = eY − eS`. H dương nghĩa là Y xa clean hơn S. Với PQ và SSIM, dùng `H = score(S) − score(Y)` khi có đủ điểm. Giữ riêng từng đại lượng vì khác đơn vị.
3. Chia bốn nhóm theo dấu của `B_A0` và `H`. A khi A0 cải thiện và V5 giữ hoặc tăng lợi ích. B khi A0 cải thiện và V5 mất lợi ích. C khi A0 chưa cải thiện và V5 tốt hơn A0. D là phần còn lại. Gắn thêm cờ `eY > eX`, cờ hòa điểm và trường hợp mất trên 50% lợi ích ban đầu trong nhóm B.
4. Lưu một dòng cho mỗi `sample_id × arm × tag` gồm source, nhóm, ba sai số, hai lợi ích, H, mức đóng góp `H / sum(eX)` vào guard. Tính guard bằng `sum(H) / sum(eX)` trên cùng tag. Thống kê theo tag và nhóm gồm số lượng, tỷ lệ, trung bình, median, P90, P95, trung bình 10% tệ nhất, max và CI. Liệt kê số quan sát thực tế trong đuôi. Tách đếm theo clip duy nhất khi tổng hợp nhiều tag.
5. Xếp hạng các nguồn ảnh hưởng lớn nhất. Tính lại guard khi bỏ lần lượt từng nguồn, ghi độ dịch chuyển và số lần đổi trạng thái đạt/trượt. Chọn cả mẫu V5 thắng lẫn thua A0 trong cùng nhãn để đối chiếu ở C3c.2.

**Hoàn tất khi** mọi guard của cả ba cấu hình khớp C3b trong 1e−8, có bảng A–D, bảng theo nguồn và danh sách mẫu đối chứng. Nếu sai, kiểm tra lại manifest, tag và mẫu số trước khi dùng GPU.

**Lượt r01 đã chạy.** Script đối chiếu manifest đóng gói, 560 clip từ 80 nguồn, 5.358 phép so sánh và 45 guard. Với M0, 6 trong 28 mẫu bright được A0 cải thiện đã mất hơn một nửa lợi ích, trong khi clip có 1 trong 73 mẫu. Khoảng tin cậy bootstrap của guard M0 là [−0,0292, 0,1644] cho bright và [−0,0751, 0,3711] cho clip. Khi loại từng nguồn để kiểm tra độ nhạy, ba nguồn đổi trạng thái bright và một nguồn đổi trạng thái clip. Loại nguồn 1466090 đưa bright về +0,02410. Loại nguồn 1458848 đưa clip về −0,03186. [Script](../../../scripts/extension/v5_c3c_harm.py) · [Nhóm và CI](../../../artifacts/10_extension/v5/post_c3b/r01/c3c/harm_by_tag.csv) · [Ảnh hưởng từng nguồn](../../../artifacts/10_extension/v5/post_c3b/r01/c3c/leave_source_out.csv)

### C3c.2 · Quan sát định tuyến

1. Tái sử dụng [loader và render C3b](../../../scripts/extension/v5_c3_validation.py#L262), [decoder V5](../../../scripts/extension/v5_core.py#L627) và [probe hai mẫu](../../../tmp/c3b_edge_probe.py) trên máy hiện tại. Bản chạy theo shard dùng [probe r04](../../../scripts/extension/v5_c3c_probe.py). Các nguồn Kaggle đã đổi quyền sau C3b, đối chiếu đúng phiên bản có output theo SHA.
2. Chạy thử hai mẫu đã biết và 6 mẫu đối chứng từ nguồn khác, gồm cả Reverb, Non-Reverb và các trường hợp V5 thắng. So sánh forward gốc với forward gắn probe trên cùng thiết bị. Yêu cầu max sai số waveform ≤ 2e−6, đủ frame, hữu hạn, sai lệch guard hai mẫu ≤ 1e−6 so với C3b. Ghi thời gian, VRAM, dung lượng mỗi clip rồi tính ngân sách cho 560 mẫu.
3. Chia theo nguồn, đề xuất 8 shard × 10 nguồn. Giữ alignment tối đa 512 mẫu, chunk 8 giây, overlap 50%, Hann overlap-add, chuẩn hóa toàn track và khớp RMS như C3b. Đo thêm A0 gốc và A0 đã căn để tách sai số căn chỉnh.
4. Lưu `u_wb`, `u_loc`, `u_eff`, `g_ms`, `gm_eff`, `gp`, `rg`, gamma, năng lượng X/S/P/Y, cosine pha P–S, tỷ số biên độ, năng lượng residual, RMS gain và peak. Ghi theo thời gian và 24 dải decoder, tách Mid/Side khi phù hợp. Lưu riêng thống kê trên 6 kHz. Giữ độ phân giải gốc của radar trước nội suy.
5. Tính tỷ lệ ô có `u_eff = 0`, `u_eff = 1` và khoảng giữa. Báo cả trung bình thô lẫn trọng số năng lượng A0. Bỏ padding và hiệu chỉnh phần cửa sổ chồng nhau khi gộp theo track. So nhóm A/B trong cùng tag, cùng mức năng lượng. Lưu kết quả trước và sau deadzone.
6. Nếu nghi deadzone, thử hoán đổi duy nhất `u_eff` bằng `u_loc` kẹp trong [0,1] trên checkpoint đóng băng. Đo riêng lợi ích, thiệt hại và thay đổi PQ. So với B2 threshold cũ. Phân biệt tương quan của gate với tác động thực tế khi đổi gate.

**Hoàn tất khi** có 560 ID duy nhất, không NaN, parity đạt và xác định được vùng nào thường xuyên có H dương. Có thể dùng chung lượt forward cho C3c.3 và C3d.1 để tiết kiệm GPU.

Lượt thử r02 đã ghi đủ tám mẫu từ tám nguồn. Forward gốc và forward gắn probe khớp tuyệt đối, sai lệch overlap-add lớn nhất là 4,77e−7. Lượt r03 khớp waveform nhưng dùng hiệu hai tổng tích lũy để đo từng dải. Phép trừ này làm sai số liệu năng lượng ở một số dải yếu. Lượt r04 cộng trực tiếp các bin trong từng dải và chỉ mở 8 shard sau khi so thống kê của cả tám mẫu với r02. Các shard lưu kết quả từng ID và tổng hợp khi đủ 560 ID. [Parity r02](../../../artifacts/10_extension/v5/post_c3b/r02/c3c/smoke_summary/parity.json)

### C3c.2 bổ sung · Hướng thay đổi phổ và stereo

- Tận dụng năng lượng theo dải đã lưu trong r04. Xác minh thứ tự kênh và chuẩn hóa Mid/Side trong code trước khi tổng hợp. Với X, S đã căn, P, Y và C, tính tỷ phần năng lượng trên 6 kHz và tỷ lệ Side trên tổng năng lượng Mid + Side. Tính trên cùng cửa sổ, loại padding, dùng tổng năng lượng trước khi lấy tỷ lệ. Ghi riêng vùng gần im lặng, không chia cho 0. Nếu thiếu C hoặc thiếu độ phân giải, tính từ audio cùng đoạn ở lượt C3d.1.
- Với mỗi thuộc tính q, đo dấu của `(qY − qS) × (qS − qX)`. Đếm là đảo hướng có hại khi tích âm, S gần C hơn X và Y xa C hơn S. Báo riêng trường hợp đi cùng hướng nhưng quá mức, hòa và thiếu dữ liệu. So A/B theo tag, phân biệt S đã căn với A0 gốc. Lưu `c3c/direction_ms.csv` theo ID, số nguồn và CI. Đây là phép giải thích bổ sung, giữ nguyên 15 guard và không dùng clean để routing.

### C3c.3 · Tách ảnh hưởng của export

| Arm | Biến đổi từ cùng waveform | Đối chiếu |
|---|---|---|
| X0 | Float32 trước RMS match | Mốc ban đầu |
| X1 | Float32 sau RMS match | X1 − X0 đo RMS |
| X2 | X1 kẹp vào [−1,1] ở float32 | X2 − X1 đo cắt đỉnh |
| X3 | X2 xuất PCM24 và đọc lại | X3 − X2 đo lượng tử 24 bit |
| X4 | X2 xuất đúng PCM16 của C3b và đọc lại | X4 − X2 đo lượng tử 16 bit |
| X5 | Dither TPDF trước lượng tử PCM16, ghi số lần bão hòa | X5 − X4, lặp 3 seed đã cố định |

- Dùng chung mask thời gian cho mọi arm của một clip. Phân tích chính lấy RMS mono X1 theo frame 2.048, hop 512, quiet dưới −60 dBFS, báo độ nhạy ở −50 và −70 dBFS. Chỉ dùng mask để phân rã đóng góp sau khi tính metric trên toàn track.
- Đo flatness, năng lượng trên 6 kHz, số mẫu vượt full scale trước export, số mẫu sát full scale sau export, crest factor, sai số phổ. Ghi cả giá trị có dấu và sai số tuyệt đối. Tách thay đổi do lượng tử hóa khỏi thay đổi khoảng cách tới clean.
- Kiểm tra riêng đoạn giây 6–9 của `1458848_deg7`, sau đó tổng hợp 96 mẫu clip và toàn Val. A0 đã lưu PCM16 nên mọi so sánh với A0 dùng bản phát hành hiện có. Đánh giá nhân quả export dựa trên biến đổi của cùng waveform V5.
- Nếu X4 làm xấu điểm chủ yếu ở frame quiet, báo độ nhạy của metric và thử nghe các đoạn có mức thay đổi lớn. Nếu X1 đã kém A0 đáng kể, tiếp tục bóc tách fusion. Hai cơ chế có thể cùng xảy ra. Các arm X0–X5 là chẩn đoán, điểm chính vẫn theo X4.

## 3. C3d · Xác định đóng góp của từng hành động

### C3d.1 · Render đủ tám tổ hợp

Đóng băng M0. Tính P, S, gate và residual một lần trên mỗi chunk. Ba bit theo thứ tự biên độ, pha, residual. Bit 1 dùng thành phần V5 hiện tại. Bit 0 dùng biên độ hoặc pha A0 đã căn, hoặc tắt residual. Residual bật giữ đúng hệ số và gate M0.

| Arm | Biên độ | Pha | Residual |
|---|---|---|---|
| F000 | A0 | A0 | Tắt |
| F001 | A0 | A0 | Bật |
| F010 | A0 | V5 | Tắt |
| F011 | A0 | V5 | Bật |
| F100 | V5 | A0 | Tắt |
| F101 | V5 | A0 | Bật |
| F110 | V5 | V5 | Tắt |
| F111 | V5 | V5 | Bật |

- Thêm mốc A0 gốc, A0 đã căn, predictive-only trước residual, Base-CTF và input. Dùng F000 để kiểm tra tái tạo A0 qua STFT. Đối chiếu F111 với M0. Chấm sau iSTFT, overlap-add, RMS match riêng từng arm và export X4. Lưu thêm metric float X1 để phân biệt tương tác do PCM16.
- Cần 4.480 cặp ID–arm cho bảng factorial. Kiểm hash và ghi biên nhận từng shard. Lưu đặc trưng và điểm cho mọi arm, WAV/FLAC cho những mẫu cần nghe. Chỉ xóa cache tạm do lượt chạy tạo ra khi đã kiểm tra khả năng tái hiện và tổng hợp.
- Mỗi shard phải có đủ 8 arm trên cùng ID. Nếu một arm lỗi, chạy bù đúng ID, ghi lý do. So khớp điểm F111 với C3b, báo max sai lệch theo metric và kiểm tra sai lệch đổi quyết định guard.

### C3d.2 · Tính hiệu ứng và tương tác

1. Chọn một metric tại một thời điểm. Quy về loss D càng nhỏ càng tốt, lấy âm PQ và âm SSIM khi tính chênh lệch. Đánh giá thêm MR-STFT, log-magnitude, KL×1000, MSD trên Reverb, guard và độ bất nhất STFT sau tái tạo. Ghi công thức, cửa sổ và chuẩn hóa trước chạy.
2. Tính hiệu ứng đổi từng bit trong cả bốn bối cảnh còn lại. Ví dụ đóng góp pha ở cấu hình đầy đủ là `D111 − D101`. Tính Shapley trung bình trên sáu thứ tự thêm hành động. Tổng ba giá trị phải bằng `D111 − D000` trong sai số số học.
3. Tính tương tác biên độ–pha khi residual tắt bằng `D110 − D100 − D010 + D000`. Lặp khi residual bật rồi lấy hiệu hai tương tác để đo tương tác bậc ba. Làm tương tự với biên độ–residual và pha–residual. Báo tỷ lệ đảo dấu hiệu ứng theo bối cảnh, CI theo nguồn, riêng nhóm A/B và các guard.
4. Tính FAD pooled từng arm, bootstrap lại embeddings theo nguồn. Xem cả chênh lệch trung bình và phần đuôi. Nếu nhiều so sánh, ghi rõ chỉ số chính đã chọn trước, báo phân tích còn lại là thăm dò.
5. Nếu chỉ một thành phần thường xuyên gây hại, ưu tiên sửa đúng thành phần đó. Nếu hiệu ứng đổi dấu theo bối cảnh và chênh lệch có ý nghĩa thực tế, đánh giá chính sách chọn tổ hợp. Chỉ diễn giải tác động trong phạm vi checkpoint và hành động đã thử.

### C3d.3 · Oracle sau render và quyết định đi tiếp

Chọn trước loss chính có tham chiếu clean, đề xuất MR-STFT. Báo thêm oracle theo từng guard dưới dạng giới hạn chẩn đoán. Khóa cách xử lý hòa điểm, ưu tiên M0 nếu bằng nhau. Lưu arm thắng theo ID rồi áp dụng cùng lựa chọn khi chấm PQ, SSIM, FAD, MSD và guards.

| Oracle | Cách làm | So với |
|---|---|---|
| O1 | Chọn A0 gốc hoặc F111 theo từng clip | M0 và A0 |
| O2 | Chọn trong A0 gốc và tám arm đã render | O1, cùng loss và export |
| O3 | Chọn theo vùng thời gian–tần số, có ràng buộc mượt | O2 sau tái tạo toàn track |

O3 chỉ triển khai khi còn lý do thử chọn cục bộ. Đề xuất bắt đầu với vùng 1 giây × 4 dải radar, thử trên các nguồn thăm dò, khởi tạo từ O2 và thay từng vùng. Dùng cửa sổ chuyển tiếp cố định. Sau mỗi lượt, đo lại waveform toàn clip, ghi số lần đổi và độ bất nhất phổ. O3 là tìm kiếm xấp xỉ. Lưu riêng oracle dùng clean, loại khỏi ứng viên triển khai.

**Quyết định sau C3d.** Ghi trong `decision.json` các số liệu, CI và lý do chọn nhánh. Đề xuất dùng mức giảm tương đối 5% của loss chính so với mốc trước, CI 95% của mức cải thiện nằm trên 0 và kiểm tra ΔPQ ≥ −0,01, ΔFAD ≤ +0,005 làm tiêu chí sàng lọc nội bộ. Khóa hoặc điều chỉnh các ngưỡng đề xuất trước khi chạy. Đây là ngưỡng nghiên cứu bổ sung.

| Kết quả | Việc tiếp theo |
|---|---|
| O1 có lợi, O2 tăng thêm ít | Thử dự đoán rủi ro cấp clip trước |
| O2 vượt O1, tương tác đáng kể | Dự đoán lợi ích tổ hợp hoặc hiệu chỉnh đồng bộ các gate |
| O3 vượt O2 sau render | Đầu tư mô hình rủi ro cục bộ |
| Chỉ guard clip nhạy với export | Tách nhánh xử lý export, xác minh trên cùng chuẩn đầu ra |
| Oracle cải thiện loss nhưng làm xấu PQ hoặc FAD rõ | Xem lại target và metric, chưa train các head mới |
| Cả O1–O3 đều ít lợi ích | Dừng hướng dự đoán rủi ro theo tập hành động này, kiểm tra predictive branch và khả năng biểu diễn của decoder |

### C3d.4 · Gate có sử dụng đúng thông tin và vị trí?

Ngày 13/12/2026 đã gửi hai job Private, tắt Internet trên tài khoản chủ dữ liệu `maitvng`. Hai job đầu dừng trước khi chấm do tên biến checkpoint trong mã khởi chạy. Lượt v2 dùng đúng checkpoint và bộ chấm đã gắn. Mỗi job tính bù cue còn thiếu, đo mức dùng A0 có trọng số theo năng lượng A0 và kiểm khớp waveform khi giữ nguyên gate. Tổng hợp 10.000 bootstrap ghép cặp theo nguồn sau khi đủ 560 clip. Theo dõi bằng `python -m scripts.extension.v5_c3d_status --watch`. [Nhóm 1](https://www.kaggle.com/code/maitvng/sc203-v5-c3d-r04-controls-1-v2) · [Nhóm 2](https://www.kaggle.com/code/maitvng/sc203-v5-c3d-r04-controls-2-v2)

1. Đóng băng checkpoint. Đối chiếu đường can thiệp không đổi với F111. Chỉ sửa đầu vào radar hoặc bản đồ utility trong mỗi phép thử. Giữ nguyên X, S, P và residual thô, tính lại các hệ số phụ thuộc gate rồi render như M0. Kiểm tra các tensor giữ nguyên. Nếu không tách được cue phụ thuộc A0, bỏ hai phép thử cue và ghi lý do.
2. So M0 với lần lượt thay cue phụ thuộc A0 bằng 0 sau chuẩn hóa, hoán vị cả khối cue đó giữa các nguồn khác nhau cùng độ dài, thay bản đồ utility bằng trung bình theo thời gian từng dải trong clip, và dịch vòng bản đồ theo thời gian cùng độ dịch cho mọi dải. Can thiệp bản đồ trước deadzone trên frame hợp lệ, lưu phép hoán vị và ba seed 42–44. Giữ audio A0 đúng của clip ở decoder.
3. Ghi MR-STFT, PQ, guard, thay đổi mức dùng A0 và CI ghép cặp theo nguồn. Nếu dịch hoặc lấy trung bình không làm giảm chất lượng đáng kể, ưu tiên so M1–M3 trước O3/M4. Nếu sai cue làm giảm chất lượng, kiểm tra thêm ảnh hưởng của dữ liệu ngoài phân phối. Không suy ra vai trò của toàn Transformer từ riêng các đối chứng gate.

### C3d.5 · Mức can thiệp trung gian có đáng học?

- Dùng đúng M5 với r cố định trong {0, 0.25, 0.5, 0.75, 1}. Đây là tăng mức dùng A0 từ M0, khác với đổi latent hay gamma. Tái sử dụng điểm M1 nếu trùng cấu hình. Kiểm r = 0 với F111, r = 1 với F000 và A0 gốc, báo sai lệch thay vì mặc định tương đương.
- Lưu loss từng ID × r sau X1 và X4. So oracle chọn r theo clip với oracle chỉ chọn hai đầu, O1/O2 và hệ số chung tốt nhất. Báo tỷ lệ nghiệm giữa có lợi vượt sai số đo, mức giảm loss và CI theo nguồn. Một lựa chọn theo loss chính dùng chung cho mọi metric. Hệ số tối ưu trên Val chỉ là mốc thăm dò.
- Nếu mức giữa vượt cả hai đầu và hệ số chung theo tiêu chí §3, đưa chênh lệch loss theo r vào C3e ngoài fold, so với M1 được chọn trên train. Nếu không, giữ hành động đơn giản hơn. Không thêm head chỉ vì có nhiều nghiệm giữa gần hòa.

### C3d.6 · Có cần trừ phần thay đổi do codec?

- Mở khi thấy sai lệch phổ hoặc pha ở A0 trước ghép mà căn chỉnh và export chưa giải thích được. Thử tám ID smoke trước. Tạo N bằng encode/decode không restoration và S_float bằng pipeline A0 gốc. Khớp codec, seed, chunk, padding, gain, độ dài và mốc thời gian. Kiểm S_float qua đúng export so với A0 lưu sẵn theo dung sai khóa trước chạy. Nếu không đạt, ghi thiếu gì và dừng nhánh này.
- Trên cùng miền float trước export, so X, N, S_float và `T = X + (S_float − N)`. Kiểm đẳng thức `S_float − X = (N − X) + (S_float − N)`, peak, pha và độ trễ. Không trừ trực tiếp A0 PCM16 với N float. Phần chênh vẫn có thể chứa tương tác decoder. Smoke chỉ kiểm tính đúng, đánh giá lợi ích trên đủ 560 ID nếu đạt parity.
- So T với S_float dưới cùng export, gồm cả nhóm A0 đang có lợi. Chỉ khi có lợi ích theo §3 mới thử thay ứng viên S bằng T trong decoder, giữ gate M0 để cô lập tác động rồi mới cân nhắc tính lại cue. Báo chi phí VAE và kiểm tra độc lập. Không kết hợp với thay đổi gate trong lần so đầu tiên.

**Chốt sau các đối chứng.** Ghi trạng thái từng nhánh (đã chạy, bỏ qua kèm lý do, hoặc bị chặn), mốc so sánh, CI, chi phí và một lựa chọn tiếp theo trong `c3d/decision.json`. Các phép thử mới là chẩn đoán. Không chọn bằng nhãn thật khi triển khai, không đổi tiêu chuẩn C4.

## 4. C3e · Rủi ro có dự đoán được khi không có clean?

### C3e.1 · Tạo dữ liệu ngoài fold

- Chia 420 nguồn train thành 5 fold × 84 nguồn theo seed cố định. Với mỗi fold, fit radar, deadzone và Stage 2 bằng 336 nguồn còn lại. Chọn epoch trong phần train bằng split nội bộ hoặc lịch cố định. Giữ toàn bộ biến thể của một nguồn cùng fold. Ghi hash train/held-out của mọi model.
- Render 84 nguồn ngoài fold, ghép đủ 2.940 ID qua 5 lượt. Kiểm tra giao với Val 80 bằng 0. Nếu dùng crop để sàng lọc thì ghi rõ độ dài và kiểm lại kết quả trên track đầy đủ trước khi kết luận. Không tạo target học từ dự đoán trên chính các nguồn dùng fit model.
- Chọn target theo C3d. Với O1, học `H = D(Y,C) − D(S,C)`. Với O2/O3, tạo chênh lệch loss từng hành động so với M0. Ở cấp vùng, kiểm tra local target có dự báo được lợi ích sau render. Nếu cần ngưỡng ε, xác định theo độ nhiễu đo trên train và đóng băng trước Val.
- So ba target gồm xác suất `H > ε`, hồi quy H và phân vị 90% của H. Kiểm tra mô hình có nhận biết được cả mức thiệt hại và các trường hợp V5 thắng lớn. Tránh dùng tag thật để chọn nhánh lúc suy luận.

### C3e.2 · Đối chứng feature và mô hình

| Arm | Thông tin được dùng |
|---|---|
| R0 | Điểm utility hiện tại, thử cả trước và sau deadzone |
| R1 | 28 cue radar hiện có |
| R2 | Chênh lệch P và A0 về biên độ, pha và năng lượng |
| R3 | Chênh lệch V5 và A0, tính cả chi phí tạo V5 sơ bộ |
| R4 | Utility, bất đồng và trạng thái decoder |
| R5 | R4 cộng năng lượng, quiet mask khả dụng lúc suy luận và transient |

1. Fit baseline hằng theo tỷ lệ lớp, logistic cho nhị phân, ridge cho hồi quy, quantile regression cho phân vị. Chỉ nâng lên MLP nhỏ khi có lợi ích ngoài fold. Fit chuẩn hóa, hiệu chuẩn xác suất và chọn ngưỡng trong train. Dùng split theo nguồn lồng nhau khi báo điểm ngoài fold cho cả chuỗi.
2. Báo AUROC, AUPRC kèm tỷ lệ dương, Brier/ECE, Spearman, recall của 5% mẫu có H lớn nhất và đường risk–coverage. Định nghĩa coverage là tỷ lệ quyết định giữ V5. Với cùng coverage, so với R0, chọn ngẫu nhiên và oracle. Đo lại chất lượng sau render toàn track.
3. Chỉ đi tiếp nếu R1–R5 giảm tổn thất so với R0 ở cùng coverage trên dữ liệu ngoài mẫu và giữ được lợi ích ở nhóm A. Nếu chỉ dự đoán tốt cấp clip, ưu tiên M3. Nếu tín hiệu cục bộ có thêm lợi ích sau render, thử M4/M5. Nếu không có lợi ích ổn định, dừng trước M6/M7.

## 5. M · Sửa từng thành phần và đối chứng

Giữ cố định split, teacher, scorer, điều kiện inference và ngân sách train giữa các arm cùng vòng. Đánh giá bằng điểm ngoài mẫu. Mọi tham số dưới đây là lựa chọn thí nghiệm, cần ghi trong giao thức trước khi xem kết quả.

| Vòng | Arm | Thay đổi | So sánh chính |
|---|---|---|---|
| 1 | M0 | V5 clean learned, gamma 1 khi suy luận | Mốc |
| 1 | M1 | Tăng mức dùng A0 bằng hệ số hằng, cùng công thức M5 | Tác dụng của tăng A0 đồng loạt |
| 1 | M2 | Dùng threshold trên utility hiện có để chuyển về A0 | Giá trị của tín hiệu cũ |
| 1 | M3 | Rủi ro cấp clip, chọn A0 hoặc V5 | So M2 ở cùng coverage |
| 2 | M4 | Nội suy phổ phức theo rủi ro cục bộ | So M3, đo triệt tiêu pha |
| 2 | M5 | Hiệu chỉnh utility chung bên trong decoder | So M1/M4 cùng mức dùng A0 |
| 3 | M6 | M5 cộng loss phạt thiệt hại so với A0 | So với M5 train lại cùng lịch |
| 3 | M7 | Thêm CVaR trên phần đuôi tổn thất | So với M6 cùng seed |

- M4 dùng `Zout = ZS + (1 − r) × (ZV5 − ZS)`. Ghi tỷ lệ ô bị triệt tiêu biên độ và STFT consistency. M5 dùng `u_safe = u_eff + r × (1 − u_eff)`, sau đó tính lại cả ba gate bằng công thức V5. Kiểm tra r = 0 khớp M0 và r = 1 tiến gần A0 khi gamma = 1. Đo sai lệch sau căn chỉnh và tái tạo. Nếu r cần waveform V5, dùng hai lượt rõ ràng và báo chi phí.
- M6 dùng `L_base + λ × mean(max(0, H − ε))` với loss khả vi. M7 thêm `β × CVaR_0.9(max(0,H−ε))`. Chọn λ, β trên train, báo kết quả hệ số 0. Tính phần đuôi trên đủ nguồn, tránh ước lượng phân vị từ batch quá nhỏ. Nếu thay đổi backbone, đo lại hiệu chuẩn của mô hình rủi ro.
- Báo mức giữ lợi ích trên các mẫu M0 thắng A0, mức giảm thiệt hại ở các mẫu thua A0, tỷ lệ trả về A0, P95 và CVaR, PQ All/Reverb, FAD, KL, SSIM, MSD, guards, độ trễ, VRAM và tham số. So lợi ích với baseline đơn giản nhất. Chỉ mở vòng sau khi vòng trước cho thấy lý do cụ thể.

## 6. Xác nhận và quay lại C4

1. Lập biên nhận phương pháp mới trước xác nhận. Chốt một ứng viên, baseline, metric chính, margin, seed, export, thủ tục chọn checkpoint và cách xử lý thất bại. Quy tắc chọn ba cấu hình gamma cũ chỉ áp dụng cho C3b ban đầu.
2. Train lại các cấu hình quan trọng với ít nhất ba seed ghép cặp. Báo từng seed, trung bình, độ lệch chuẩn, CI theo nguồn. Chọn seed triển khai theo quy tắc định trước. Giữ điểm C3b ban đầu trong báo cáo.
3. Tìm và kiểm tra tập xác nhận độc lập chưa tham gia train hoặc chọn phương pháp, đối soát ID nguồn và trùng audio. Ghi rõ nếu chưa tìm được. Pilot, Dev, Locked Confirm và Val đã dùng để phân tích không được tính lại như một lần xác nhận mới.
4. Kiểm tra OOD, bài dài và nghe mù A0/M0/ứng viên, cân loudness và random hóa thứ tự. Chọn cả ca thắng, ca thua và mẫu ngẫu nhiên. Đánh giá riêng treble, méo, tiếng nền và chuyển tiếp. Lưu phiếu thật và báo quy mô mẫu.
5. Trên Val 560, giữ hard gate ban đầu cho ứng viên mới. Mọi tag có n ≥ 10 phải đạt `sum(eY−eS)/sum(eX) ≤ 0,05`, KL×1000 ≤ 1,05 × A0 và SSIM ≥ A0 + 0,12. Báo riêng xác nhận độc lập và các điều kiện đã chốt ở bước 1. Nếu chưa đủ điều kiện, lưu lý do và dừng trước C4.
6. Khi đạt, ghi biên nhận riêng của giao thức mới, sau đó tạo file khóa C4 theo [plan gốc](PLAN_HYBRID_V5_FINAL.md#L197) với hash mọi checkpoint, cấu hình, hash code, deadzone, gamma, ngưỡng rủi ro, export và kết quả lựa chọn. Kiểm tra loader C4 hỗ trợ đúng cấu hình. Chỉ chạy một V5 đã khóa cùng các mốc quy định trên Official Test 7.000. Tiếp tục C5 và D theo plan gốc.

## 7. Nhật ký từng bước

Sao chép một dòng sau mỗi lần chạy. Nếu dừng, ghi rõ điều kiện chưa đạt và công việc cần làm trước khi chạy lại.

| Ngày | Bước / run_id | Code, dữ liệu, checkpoint | Số nguồn / clip | Parity và kết quả | Đường dẫn | Quyết định |
|---|---|---|---|---|---|---|
| 12/12/2026 | C3b | Clean learned, fixed và override | 80 / 560 | selected = null | [Summary](../../../artifacts/10_extension/v5/clean_retrain/c3b/summary.json) | Mở C3c |
| 12/12/2026 | Probe hai mẫu | Ba cấu hình C3b | 2 / 2 | Max sai lệch điểm 7,36e−8 | [Chi tiết](../../../artifacts/10_extension/v5/clean_retrain/c3b/edge_cases.json) | Kiểm tra trên toàn Val |
| 12/12/2026 | C3c.1 / r01 | Điểm và manifest C3b | 80 / 560 | Đủ 45 guard, tạo 5.358 phép so sánh | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r01/c3c/protocol.json) | Mở kiểm tra C3c.2 |
| 12/12/2026 | C3c.2 thử / r02 | Learned, gamma 1 | 8 / 8 | Forward sai lệch 0, overlap-add ≤ 4,77e−7 | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r02/c3c/smoke_summary/parity.json) | Lặp kiểm tra bản tổng hợp theo lô r03, sau đó chạy toàn Val |
| 12/12/2026 | C3c.2 thử / r03 | Learned, gamma 1 | 8 / 8 | Waveform đạt. Phép tổng tích lũy lệch ở dải năng lượng yếu | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r03/c3c/smoke_summary/parity.json) | Dừng shard r03, thử lại với cộng trực tiếp theo dải |
| 12/12/2026 | C3c.2 thử / r04 | Learned, gamma 1 | 8 / 8 | Sai lệch chuẩn hóa của thống kê dải tần tối đa 7,52e−7 so với r02. Đủ 1.200 audio đã đối chiếu SHA-256 | [Parity dải tần](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/smoke_summary/telemetry_parity.json) · [Audio](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/audio_verification.json) | Chạy C3c.2 và C3c.3 toàn Val |
| 12/12/2026 | C3c.2–3 / r04 Kaggle | Learned, gamma 1, T4 | 70 / 490 được giao Kaggle | Nhóm A qua kiểm tra mount và parity trên hai mẫu. Nhóm B đang chờ GPU tại thời điểm bàn giao | [Nhóm A](https://www.kaggle.com/code/maitvng/sc203-v5-c3c-r04-a-v1) · [Nhóm B](https://www.kaggle.com/code/maitvng/sc203-v5-c3c-r04-b-v1) | Giữ shard 0 chạy local, nhận và đối chiếu 7 shard Kaggle trước khi tổng hợp |
| 12/12/2026 | Nhóm B đổi acc / r04 | Learned, gamma 1, T4 | 40 / 280 | Lượt riêng tư trên `aajayagh` đã vào hàng đợi. Hai notebook nguồn được mở tạm với biên nhận khôi phục Private | [Lượt trên aajayagh](https://www.kaggle.com/code/aajayagh/sc203-v5-c3c-r04-b-public-switch-v1) | Theo dõi parity, trả hai nguồn về Private khi lượt kết thúc và tổng hợp sau khi đủ 560 clip |
| 12/12/2026 | C3c.2–3 / r04 kiểm kê | Local + Kaggle A | 40 / 280 | Shard 0, 1, 3, 5 mỗi shard 70 ID. Hai lượt B còn QUEUED tại lần kiểm tra | [Dữ liệu](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/telemetry) | Chờ 280 ID còn lại, chưa kết luận toàn Val |
| 12/12/2026 | C3c.2–3 / r04 local nối tiếp | GTX 1650, M0, shards 2/4/6/7 | 50 / 350 đã nhận | Shard 2 local đã nhập đủ 70 ID. Shard 4 đang chạy. C3d smoke đủ 8 ID, max lệch overlap-add 4,77e−7 | [Parity thử C3d](../../../artifacts/10_extension/v5/post_c3b/r04/c3d_smoke_full/oracle_screen.json) | Chờ đủ 560 để chạy chấm C3d và đối chứng. Hai notebook nguồn đã về Private. Theo dõi thu hồi quyền đọc A0 của tietietie |
| 12/12/2026 | C3c.2–3 / r04 hoàn tất | M0, local shards 0/2/4/6/7, Kaggle A 1/3/5 | 80 / 560 | Max lệch overlap-add 4,77e−7. Guard clip X1 +0,08373, PCM24 +0,08305, PCM16 +0,33070. Bright PCM24 và PCM16 đều +0,06282 | [Parity](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/parity.json) · [Guard theo export](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json) · [Hai guard factorial](../../../artifacts/10_extension/v5/post_c3b/r04/c3d_guard_diagnostics/interaction_ci.json) | C3d chấm bộ chỉ số đầy đủ. Đã xác minh A0 Private, thu quyền tietietie và trả hai notebook về Private |
| 14/12/2026 | T0 / r05 | C3b score-r1, bootstrap 10.000 theo nguồn | 80 / 560 | M0 − A0 PQ −0,04576 [−0,08143, −0,01633], tái lập 45 guard | [Bảng](../../../artifacts/10_extension/v5/post_c3b/r05/baseline.json) | C4 đóng |
| 14/12/2026 | C3d.4 / r04 | Hai shard v2, tổng hợp V37 | 80 / 560 | Identity 4,77e−7, dịch bản đồ làm PQ giảm nhẹ | [Đối chứng](../../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json) | Chỉ kết luận trên gate |
| 14/12/2026 | B6 / r05 | Uniform r1, CTF Local r1, score-r2 | 40 / 280 | v3 − Uniform PQ +0,00393, v3 − CTF Local +0,35285 | [B6](../../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json) | Đã dùng kết quả có sẵn |
| 14/12/2026 | T8 / r05 | Sáu ghi chép, đăng ký giao thức trước chạy | — | Chưa chấm mới A1 | [Giao thức](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_A1.json) | PCM16 phải khớp trước PCM24 |
| 14/12/2026 | A1 / r05 kiểm tra mã | CPU, score-r1 | 80 / 560 | Khớp 60 guard từ điểm PCM16 cũ | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/selfcheck.json) | Còn kiểm parity sau render |
| 14/12/2026 | T6.2 / r05 chuẩn bị | MAESTRO, POLIPHONE và Detmold | 60 + 50 nguồn tách biệt | Đã có 110 SHA clip khác nhau, 10 bài dài | [Nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/external/maestro_manifest.json) | Chưa chấm xác nhận |
| 14/12/2026 | T6.2 / r05 sinh suy hao | MAESTRO, POLIPHONE, Detmold, degrade-r2 | 60 / 420 và 50 / 50 riêng | Đủ 240 Single, 120 Double, 60 Triple. Không có vocal. Chưa suy luận ứng viên | [Kiểm kê](../../../artifacts/10_extension/v5/post_c3b/r05/external/audit.json) | Kiểm độ lệch phân bố và chấm đúng một lần sau chọn |
| 14/12/2026 | T6.2 / r05 kiểm trùng | C3 500 crop, 80 Val, MAESTRO | 110 nguồn ngoài | Không trùng PCM với Val. Dò lệch thời gian đạt tương quan tối đa 0,486 | [Kết quả](../../../artifacts/10_extension/v5/post_c3b/r05/external/overlap.json) | Báo riêng giới hạn crop |
| 14/12/2026 | C3e / r05 ngoài fold | Radar, Stage 2, 5 fold, seed 42 khi bootstrap | 420 / 2.940 | Ở coverage 0,8, R1 − R0 MR-STFT −0,00739 [−0,01345, −0,00329]. R2 thua R0 | [Đường rủi ro](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv) | Mở đối chứng M3 toàn Val, chưa đổi ứng viên |
| 14/12/2026 | A1 / r05 parity PCM16 | render0-r1, render1-r1 | 80 / 560 mỗi cấu hình | Khớp từng PQ. Max sai lệch 60 guard 4,44×10⁻¹⁶ | [Cặp 0](../../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) và [cặp 1](../../../artifacts/10_extension/v5/post_c3b/r05/parity1.json) | Mở xuất PCM24 |
| 14/12/2026 | T3–4 / r05 kiểm luồng audio | CPU riêng tư, tín hiệu tổng hợp | 560 ID thử, 2 arm | 10 kiểm tra đạt, FLAC trùng byte | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/transferqa.json) | Có thể tách GPU render và CPU chấm. Chưa kết luận chất lượng |
| 14/12/2026 | T6/T10 / r05 danh sách | Metadata MAESTRO, C5 và MedleyDB | 60/420, 50/50, 2/16 | Xác minh thứ tự ID và tệp đi kèm ngay cả khi đảo thứ tự đầu vào | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/roster_preflight.json) | Chưa dùng lượt xác nhận |
| 14/12/2026 | T6 / r05 kiểm cách ghép | Kaggle CPU, tín hiệu tổng hợp, không nạp mô hình | Chưa chấm thật | 9 ca đạt, gồm kiểm gói 420 ID và ghép 4 cột. Chưa dùng lượt đánh giá độc lập | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/confirmqa.json) | Chờ một ứng viên sau T5 |
| 14/12/2026 | T3 / M2 r05 | CPU, ngưỡng utility 0,5, PCM24 | 80 / 560 | 156 clip trả về A0, khớp mọi ID định trước | [Biên nhận M2](../../../artifacts/10_extension/v5/post_c3b/r05/export3/receipt.json) | Chờ ghép điểm và thống kê phần đuôi |
| 14/12/2026 | T4 / A0 blind r05 | CPU, prompt chung | 80 / 560 | Đã xác minh mốc và phiên bản bộ chấm | [Biên nhận blind](../../../artifacts/10_extension/v5/post_c3b/r05/blindref0/receipt.json) | Chỉ chấm đối chứng sau khi chọn κ |
| 14/12/2026 | T5 / O3 r05 | GPU, bốn dải, vùng 1 s, chuyển tiếp 50 ms | 16 / 112 | Giảm 0,03782% [0,01290%, 0,10422%] so O2, dưới ngưỡng 5%. Giữ thay đổi ở 6 clip | [Kết quả O3](../../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json) | Chưa mở M4–M7, vẫn kiểm M3 và M1 cùng PQ |
| 14/12/2026 | T3 / M1 r05 | GPU, r = 0,25 / 0,5 / 0,75 / 1 | 80 / 560 mỗi mức | F111 khớp SHA từng ID, đủ 2.240 SHA đầu ra | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/mix0/m1_manifest.json) | Bốn CPU đang chấm, chưa so cùng PQ |
| 14/12/2026 | T0 / bảng r04 | main a4f6e72, sáu tệp gốc | 80 / 560, riêng MSD 79 / 214 | Đủ 4.480 dòng export, 3.014 dòng hiệu ứng, 2.800 dòng mức trộn | [Đối soát](../../v37/RECONCILE.md) | Đã gỡ yêu cầu bổ sung bảng |
| 14/12/2026 | T3 / M2 r05 | CPU, MR-STFT PCM24 | 80 / 560 | Giảm 54,41% tổng thiệt hại trên nhóm M0 thua nhưng loss trung bình tăng 0,00956 [0,00474, 0,01329] | [Chi tiết](../../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json) | Không đạt sàng lọc 5% |
| 14/12/2026 | T2, T3 / r05 | A1, EnvA0, bốn M1 | 80 / 560 mỗi mức | Đã kiểm các bộ điểm và 24 ca thử EnvA0, κ=0 sai số 0 | [Smoke](../../../artifacts/10_extension/v5/post_c3b/r05/export2/smoke.json) | Ghép theo nguồn |
| 14/12/2026 | T6 / A0 ngoài mẫu | A0 đóng băng | 60 / 420 và 50 / 50 | Đủ 470 ID và SHA, chưa dùng lượt đánh giá ứng viên | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/teacher/receipt.json) | Chờ ứng viên duy nhất |
| 14/12/2026 | T2 / A1 r05 | PCM16 gốc, PCM24 mới, CI theo nguồn | 80 / 560 | Cả ba trượt guard. M0 clip +0,08409 và bright +0,06282, ΔPQ −0,04576 [−0,08143, −0,01634] | [Bảng A1](../../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) | Không có cấu hình qua gate |
| 14/12/2026 | T3 / EnvA0 và M1 | κ = 0, 0,5, 1 và 5 mức r | 80 / 560 | Hai κ dương sửa bright, clip vẫn trên 0,05. Cả hai ngoài miền nội suy M1 | [Đối chứng](../../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) | Giữ κ=0 theo dự phòng |
| 14/12/2026 | T5 / ứng viên nghiên cứu | M0-PCM24, γ=1, F111, seed 20261201 | 80 / 560 | Chỉ chọn để xác nhận. M3 và codec còn xếp hàng. Không đạt điều kiện 1 của T9 | [Lý do đóng C4](../../v37/NO_C4_REPORT.md) | Tiếp tục xác nhận, không mở Official Test |
| 14/12/2026 | T6.4, T10.5 / gói nghe r05 | Val phát triển, M0-PCM24 | 40 / 40 | Đủ 240 WAV, 10 câu mỗi nhóm, sai lệch mức âm dưới 0,000001 LU. Khóa tách riêng | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/listening-job0/receipt.json) | Chưa phát phiếu, chưa có điểm nghe |
| 14/12/2026 | T3 / M1 r05 | Bốn mức r, cùng PCM24 | 80 / 560 | Loss tăng từ 8,21% đến 34,32% so M0. r=1 khớp S đã căn trong 7,75e−7 | [Độ nhạy M1](../../../artifacts/10_extension/v5/post_c3b/r05/m1tail0/m1_tail.json) | Giữ κ=0, không mở M5 thích nghi |
| 14/12/2026 | T6.2 / kiểm đầu vào | CPU, năm nguồn private, không suy luận | 60 / 420 | Khớp toàn bộ ID và hash, không chấm điểm trong phép kiểm | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/cohortcheck0/cohortcheck.json) | Đã gửi một lượt GPU xác nhận, không gửi lại |
| 15/12/2026 | T6.1 / một seed lặp | Hoàn tất 20261202, lịch v3, radar cố định | Train 420 / 2.940, Val 80 / 560 | Epoch 19, khớp split và SHA radar | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/seed20261202/receipt.json) | Đã gửi đánh giá Val, giữ 20261201 |
| 15/12/2026 | T3, T10.4 / phân nhóm Val | Từ điểm ghép cặp đã có, M0 PCM24 − A0 | Reverb 79 / 214, còn lại 80 / 346 | ΔPQ lần lượt −0,11263 và −0,00441. So với M0, cả hai κ dương tăng nhẹ PQ ở reverb và giảm ở nhóm còn lại | [Hiệu và CI95](../../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv) | Chỉ mô tả, giữ κ=0 |
| 15/12/2026 | T10.1 / chuẩn bị C5 | 17 RIR mới, 17 clip, 16 EQ | 50 / 50 | Đã đăng ký báo cáo ghép theo nguồn và phân bố theo bản thu trước khi chấm | [Giao thức](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_C5_report.json) | Chạy sau T6, chưa có số C5 |
| 15/12/2026 | T6.1 / xuất seed 20261202 | M0 PCM24, γ=1, κ=0 | 80 / 560 | Đủ 560 SHA đầu ra, render 1.200,12 giây | [Manifest](../../../artifacts/10_extension/v5/post_c3b/r05/seedeval11/seeds_manifest.json) | Đã gửi chấm CPU, chưa kết luận độ ổn định |
| 15/12/2026 | T5 / M3 và T10.4 | Bổ sung báo cáo trước đánh giá M3 | 420 / 2.940 crop ngoài fold | R1 tìm lại 20,41% nhóm 5% có thiệt hại lớn nhất. M3 sẽ đối chiếu R0, R1 ở số clip M2 giữ và báo reverb riêng | [C3e](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) và [phụ lục](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3_report.json) | Giữ nguyên phép so chính với M2 |
| 15/12/2026 | T5, T10 / kiểm thử thống kê và mốc nối | CPU, tín hiệu tổng hợp | Không có nguồn thật | 11 phép kiểm đạt, khớp 28 SHA | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/followupqa.json) | Chưa chấm M3, C5 hoặc bài dài |
| 15/12/2026 | T3, T5 / bảng so sánh | Kết quả PCM24 đã có | 80 / 560 | M1 nhạy với nguồn 1458848 ở clip. Punch vẫn trượt ở r=0,5 và 0,75 khi bỏ riêng từng nguồn | [So sánh](../../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) và [kiểm biên nhận từ Git](../../v37/REPRODUCE.md) | Giữ toàn bộ nguồn. Chưa có kết quả M3 toàn clip |
| 15/12/2026 | T10.3 / chuẩn bị | 10 bản MAESTRO dài | 10 nguồn | Tách thời gian xử lý và đọc ghi, kiểm riêng lệch mẫu sau xuất và loại bộ nhớ của Base-CTF không sử dụng | [Phụ lục](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_timing.json) | Chạy sau T6. Chưa có số đo |
| 15/12/2026 | T6.1 / chấm 20261202 | CPU, Val PCM24 | 80 / 560 | Đủ ba SHA điểm và embedding, phiên bản khớp A1 | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/seedeval1/receipt.json) | Chưa gộp đa seed |
| 15/12/2026 | T5 / M3 | GPU, R0 và R1 | 80 / 560 | Sai số utility và waveform bằng 0. Giữ 404 clip ở mức M2, 448 clip tại 80% | [Chính sách](../../../artifacts/10_extension/v5/post_c3b/r05/m3route0/policy.json) | Đã gửi PCM16 trước PCM24 |
| 15/12/2026 | T5 / M3 PCM16 | R1 so M2, mỗi bên giữ V5 ở 404 clip | 80 / 560 | ΔMR-STFT +0,00256 [−0,00452, +0,00814], bright +0,06355 | [Kết quả PCM16](../../../artifacts/10_extension/v5/post_c3b/r05/m30/result.json) | Đã gửi PCM24 với cùng quyết định |
| 15/12/2026 | T5 / M3 PCM24 | R1 so M2, mỗi bên giữ V5 ở 404 clip | 80 / 560 | ΔMR-STFT +0,00304 [−0,00380, +0,00924], giảm tương đối −0,29%. Bright +0,06355 | [Kết quả](../../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) và [đối chiếu](../../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) | Không đạt 5%. Không mở R3–R5 hay MLP. Giữ M0-PCM24 |
| 15/12/2026 | T5 / C3d.6 r05 | S và T cùng xuất PCM16 | 80 / 560, A0 tốt hơn X ở 79 / 292 | Khớp A0 từng mẫu. T tăng MR-STFT 22,78% [18,67%, 27,60%] trên Val và 49,99% [42,96%, 57,78%] trên nhóm A0 tốt hơn X | [Parity](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_parity.json) · [BCa](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) | Không thay S. T5 hoàn tất. Giữ M0-PCM24, C4 đóng |
| 15/12/2026 | T6.3, T10.2 / MedleyDB Sample | M0-PCM24 so A0 | 2 / 16 | ΔPQ +0,22658 trên Rainfall và −0,20032 trên Scotch Morris. Gộp +0,01313 | [Theo bài](../../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) · [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/medley/result.json) | Chỉ mô tả. Thiếu ba bản phối. Đã thu hồi 3 quyền Medley |
| 15/12/2026 | T6.2 / suy luận duy nhất | Base-CTF và M0-PCM24 | 60 / 420 mỗi hệ | Đủ 840 SHA. Đã gửi bốn cột chấm riêng gồm cả input và A0 | [Bản kê](../../../artifacts/10_extension/v5/post_c3b/r05/independent/independent_manifest.json) | Chưa kết luận điểm độc lập, không gửi lại |
| 15/12/2026 | T4 / prompt chung | M0-PCM24, κ=0 | 80 / 560 | Khớp 560 ID và mã băm của mốc A0, đủ 560 SHA đầu ra | [Bản kê](../../../artifacts/10_extension/v5/post_c3b/r05/blind0/blind_manifest.json) | Đã gửi CPU chấm. Chưa có điểm ghép |
| 15/12/2026 | T4 / điểm từng clip | Prompt chung, M0-PCM24 | 80 / 560 | Cùng bộ chấm với A0 blind, khớp bản kê render | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/arm-score4/receipt.json) | Đã gửi tổng hợp hai phép so |
| 15/12/2026 | T6.2 / điểm từng clip | Đầu vào, A0, Base-CTF và M0-PCM24 | 60 / 420 mỗi hệ | Bốn biên nhận hợp lệ, dùng chung bản kê và mã | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/independent) | Đã gửi bộ tổng hợp duy nhất |
| 15/12/2026 | T4 / kết quả r05 | Prompt chung trên Val | 80 / 560 | M0 − A0 cùng prompt, ΔPQ −0,06198 [−0,09814, −0,03272], trượt clip và dark. M0 chung − M0 gốc, ΔPQ −0,01819 | [Hai phép so](../../../artifacts/10_extension/v5/post_c3b/r05/blind_result.json) | Báo cảnh báo, giữ ứng viên |
| 15/12/2026 | T6.2, T9 / xác nhận độc lập | M0-PCM24, seed 20261201, MAESTRO | 60 / 420 | ΔPQ −0,19290 [−0,23107, −0,15984], punch +0,19929 [0,09183, 0,33930]. Qua SSIM và KL | [Quyết định](../../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) · [Giới hạn](../../v37/NO_C4_REPORT.md) | Trượt hai điều kiện đầu T9. C4 đóng, thu hồi đủ 5 quyền T6.2 |
| 15/12/2026 | T6.1 / hai seed lặp | Hoàn tất huấn luyện 20261203 | Train 420 / 2.940, Val 80 / 560 | Epoch 20, chỉ khác giá trị SEED trong mã hai lượt. Đã thu hồi quyền crop và kiểm HTTP 403 | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/seed20261203/receipt.json) | Đã gửi xuất PCM24, giữ seed gốc 20261201 |
| 15/12/2026 | T10.3 / kiểm cách gộp bài dài | CPU, dữ liệu giả lập | Không có bản thu thật | Đạt 7 phép kiểm, gồm RTF từ tỷ số tổng và CI ghép theo bài ở hai lưới nối | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/longqa.json) · [Cách gộp](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_report.json) | Chưa chạy trên bài thật |
| 15/12/2026 | T10.4 / bản sao báo cáo | X1–X4, phân rã C3d, M1 và EnvA0 | 80 / 560, guard theo tập con | Bổ sung CI, tách X3 WAV và A1 FLAC, ghi rõ hai mức EnvA0 ngoài miền nội suy | [Markdown](../../v37/drafts/Report-v5.md) · [TeX](../../v37/drafts/SC203_Week05_Music_Restoration.tex) | Giữ nguyên tệp gốc |
| 15/12/2026 | T6.1 / xuất 20261203 | M0 PCM24, γ=1, κ=0 | 80 / 560 | Đủ 560 SHA, render 1.232,58 giây. Cùng thứ tự ID với 20261202 | [Bản kê](../../../artifacts/10_extension/v5/post_c3b/r05/seedeval12/seeds_manifest.json) | Đã gửi chấm CPU. Chưa gộp đa seed |
| 15/12/2026 | T6.1 / chấm 20261203 | CPU, Val PCM24 | 80 / 560 | Đủ hai bộ điểm, khớp phiên bản. Đã thu quyền Val và kiểm HTTP 403 | [Biên nhận](../../../artifacts/10_extension/v5/post_c3b/r05/seedeval2/receipt.json) | Đã chuyển tám tệp và gửi gộp ba seed |
| 15/12/2026 | T6.1 / ba seed | M0-PCM24, γ=1, κ=0 | 80 / 560 mỗi lượt | PQ 7,59914 ± 0,00172 (độ lệch chuẩn mẫu). Cả ba seed đều trượt clip và bright. Seed 20261202 còn trượt airy. | [Ổn định](../../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv) · [CI95](../../../artifacts/10_extension/v5/post_c3b/r05/seeds_contrasts.csv) | Giữ seed 20261201, C4 đóng |
| 15/12/2026 | T10.1 / C5 | M0 so A0, 17 RIR, 17 clipping, 16 EQ | 50 / 50 | ΔPQ −0,26287 [−0,33967, −0,18856], ΔSSIM +0,10190, ΔFAD −0,08996 | [Hiệu và CI](../../../artifacts/10_extension/v5/post_c3b/r05/c5_contrasts.csv) · [Triệt pha và utility](../../../artifacts/10_extension/v5/post_c3b/r05/c5_diagnostics.csv) | C5 chỉ mô tả. Giữ quyết định C4 |
| 15/12/2026 | T10.3 / bài dài | A0 và M0 trên T4, đầu vào lọc 4 kHz | 10 bản đầy đủ | RTF 0,3891 [0,3830, 0,3986], M0 lệch −3 đến −1 mẫu. Tám CI95 về mối nối đều chứa 0 | [Từng bản](../../../artifacts/10_extension/v5/post_c3b/r05/long_timing.csv) · [Mối nối](../../../artifacts/10_extension/v5/post_c3b/r05/long_seams.csv) | Không kết luận tương đương hoặc khả năng nghe thấy |
| 15/12/2026 | V37 / bàn giao | M0-PCM24, γ=1, F111, κ=0, seed 20261201 | Val 80 / 560, MAESTRO 60 / 420 | Cả ba seed trượt clip và bright. Xác nhận độc lập trượt PQ và punch | [Bàn giao](../../v37/HANDOFF_FOR_THAO_ANH_V37.md) · [Báo cáo](../../v37/REPORT_V37.md) | C4 đóng. Thiếu ba bản phối MedleyDB. Gói nghe chưa phân phối |

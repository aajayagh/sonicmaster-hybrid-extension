# Kế hoạch Hybrid-V5 sau phản biện

**Trạng thái ngày 11/12/2026.** Đã hoàn tất A (Locked Confirm 1.960), B1–B5, Oracle E1–E5 và W1–W5. Hai nhánh `bao/v5-blindprompt-ext-valgen` (`aac5149`) và `codex/v5-plan` (`cbc3f56`) lưu các kết quả bổ sung. C1, C2 và C3-data đã hoàn tất, gồm split 420/80 và kiểm tra đọc lại bộ crop trên Kaggle. Hai việc tiếp theo có thể chạy song song là B6 trên Pilot/Dev và C3–C3b trên split sạch. Sau khi khóa cấu hình C3b, thực hiện C4, C5 và D. [Kết quả B2 và Oracle](artifacts/10_extension/v5/oracle_b2_dev280/results_table.md)

| Thứ tự ưu tiên | Việc cần làm | Trạng thái & kết quả chính | Sản phẩm |
|---|---|---|---|
| **P0.1** | Chốt giao thức rồi chạy A, Locked Confirm 1.960 | **Hoàn tất** (`All FAD 0.0502`, `Rev PQ +0.6596` vs `Base-CTF`, `14/15` guards, trượt `clip +0.5551`) | [Summary Confirm](artifacts/10_extension/v5/confirm_1960/summary.json) |
| **P0.2** | B1, kiểm tra radar dự đoán lợi ích của hành động sau render đến đâu | **Hoàn tất** (Pilot Val `Reverb 214`: `Spearman 0.569` mod, `0.404` log-mag) | [Action Audit](artifacts/10_extension/v5/v3_action_audit/extended/action_benefit.json) |
| **P0.3** | B2 + Oracle E1–E5 trên Dev 280 (`0` giờ train) | **Hoàn tất** (`B2_gamma1` `All PQ 7.5982`, `Rev PQ +0.0612`, `0/15` guards; `B2_thr_050_075` tụt `Rev PQ −0.2756`; `E1/E2/E3` không vượt `E0`; `E5` `|u_mix|<0.2` chỉ `0.55%/1.10%`) | [Bảng B2+Oracle](artifacts/10_extension/v5/oracle_b2_dev280/results_table.md) |
| **P0, tiếp theo (0h train)** | **Sửa lỗi kỹ thuật & thống kê (Nhóm A) + đồng bộ bản thảo (Nhóm B)** | **Đã chạy trên `codex/v5-plan` & `v36`:** hoàn tất `W1` (`Base-CTF + RMS` đạt guard `volume`), `W2` (jackknife ΔFAD `−0.0264`, CI `[−0.0312, −0.0216]`), `W5` (6 clip ngoại lai), `W3/W4` (chi phí `A0+V5`, `MedleyDB`) | Bảng đối chứng RMS, CI FAD hợp lệ (`BCa`/jackknife), phụ lục `clip`, và bản thảo cập nhật |
| **P1.1 → P1.4** | **B3 (`Predictive-only`) → B4 (Target) → B5 (Global/Local 92.5k) → Blind-Prompt (`W4`)** | **Đã chạy trên `codex/v5-plan`:** `B3` sụt nặng (`PQ 6.8277`, `0/12` guards); `B4` retrain vượt guard `bright`; `B5 global` thua `v3 local` về `PQ/FAD` | Bảng đối chứng giá trị teacher, target, tính cục bộ và mức phụ thuộc prompt `A0` |
| **P1.5** | **B6 · Trọng số loss cục bộ và định tuyến** | Còn hai lượt train Stage 2 trên Pilot: `V5 + Uniform` và `Base-CTF + LocalUtilityComplexLoss`. | Bảng Dev 280 với hai phép so ghép theo nguồn ở Mục 3 |
| **Trước báo cáo official** | **C, clean retrain (`C3`–`C3b` khóa `gamma`) rồi test `7.000` (`C4`) → D** | **Sẵn sàng chạy train (`C1/C2/C3-data` đã xong):** giao thức A/B xử lý `gamma` trên `Val_V5_Clean` (`80` nguồn / `560` clip) đã khóa tại Mục 4 (`Bước C3b`) trước khi mở `Official Test 7.000` | `locked_c4_selection.json`, bảng official `7.000` clips, dữ liệu người nghe thật và audit bài dài |

P0.1 xác nhận **ứng viên v3 đã chọn**. B1–B6 nghiên cứu **vì sao mô hình hoạt động** trên Pilot/Dev. Mọi thay đổi từ B mang mã biến thể riêng. Locked Confirm chỉ được dùng theo giao thức A đã chốt.

## 0. Nguyên Tắc Bắt Buộc & Khóa An Toàn (`GEMINI.md`)

1. **Khóa nguồn & biến thể (`Provenance & Pinning`):**
   - Backbone SonicMaster giữ nguyên, đóng băng hoàn toàn: commit `ab32b2d456e461b6bbc188d666caf2eabefa2f31`, trọng số `amaai-lab/SonicMaster` revision `93c7fa73c4dd446c9e656af34524b5f6a416afda`, Euler `10` steps, `seed=0`, precision `fp32`.
   - Bộ dữ liệu chính thức: `amaai-lab/SonicMasterDataset` revision `04cc0dd51ff748b41373308d9ee152796c840233`.
2. **Tuyệt đối không rò rỉ nhãn hay điểm chất lượng (`Degradation-Label-Free Supervised Restoration` & `PQ-Free Optimization`):**
   - Toàn bộ nhánh `V5` tuân thủ chuẩn **degradation-label-free supervised restoration** và **perceptual-quality-score-free optimization** (lựa chọn kỷ luật thực nghiệm để tránh *Goodhart's Law* — không dùng `Audiobox PQ` trong loss hay chọn mẫu, không đọc nhãn suy hao ở đầu vào train/infer).
   - Các baseline không định tuyến dùng thuật ngữ **"PQ-free complex TF fusion baseline inspired by Tongyi [arXiv:2601.19113]"**.
   - **Đóng băng phản thực tế không gian lận gradient:** Trong `v5_core.py`, `utility_net` luôn đóng băng (`requires_grad_(False)` + `eval()` + `torch.no_grad()`) và `LocalUtilityComplexLoss` gọi `u_eff_tf.detach()`, đảm bảo gradient tái tạo tuyệt đối không chảy ngược vào radar.
   - **Câu hỏi nghiên cứu.** Điểm radar tính từ `(x,s)` dự đoán được đến đâu lợi ích khi tăng phần teacher trong bản phục hồi? Stage 1 của v3 học lợi ích tương đối theo modulation với paired clean. B1 kiểm tra quan hệ với waveform sau render. Spearman `0.7494` gộp và `0.2917` trong reverb là số của audit **v2** trên Pilot Val. [Kết quả audit](HYBRID_V5_REPORT.md)
   - **Giả thuyết cần kiểm chứng.** Một bản đồ lợi ích ước lượng từ biến thiên năng lượng ở hai thang thời gian có thể vừa phối hợp cách lấy pha, biên độ và residual khi ghép, vừa xác định vùng nên giảm trọng số sai số STFT phức trong huấn luyện. B6 đo riêng tác động của từng lựa chọn. Teacher A0 chính dùng prompt suy hao gốc. Nhánh fusion được huấn luyện bằng bản sạch ghép cặp, dùng validation loss để chọn epoch. C3b dùng thêm PQ và FAD trên validation để chọn cấu hình cuối.
   - **Phạm vi tuyên bố.** Nêu rõ teacher A0 đóng băng, v3 dùng chung utility cho pha, biên độ, residual và loss. Phân biệt tiêu chí chọn epoch bằng validation loss với lựa chọn phiên bản qua Dev. Mô tả từng metric đối với A0 và V4-8 A1. Kết luận nhân quả về việc bỏ PQ supervision cần đối chứng có/không PQ cùng cấu hình.

3. **Bảo vệ tập `Locked Confirm` (`280` nguồn = `1.960` clips) và `Official Test` (`1.000` nguồn = `7.000` clips):**
   - Pilot Train dùng để fit, Pilot Val để chọn epoch/ngưỡng và audit B1, Dev 280 để so sánh các biến thể phát triển. Chỉ đánh giá Locked Confirm một lần theo giao thức A đã chốt. Tách kết quả A khỏi mọi quyết định về ngưỡng, target và kiến trúc.
   - Ở Giai đoạn C, `V5` được train lại hoàn toàn từ đầu trên tập nguồn độc lập tách từ `val_manifest.csv` (`500` nguồn = `3.500` clips), đảm bảo giao với `Official Test (7.000)` bằng rỗng (`Train_V5 ∩ Official_Test = ∅`).
4. **Quy chuẩn đo đạc & báo cáo:**
   - Mọi bảng kết quả phải có báo cáo đối chiếu rõ ràng (`Paper` nếu có / `A0` / `V5` / `Delta`), ghi rõ `N`, số lượng `missing/NaN/silent` (nếu có) và trạng thái `15` Attribute Guards.
   - **Quy tắc vàng `FAD-CLAP`:** Trích xuất embedding một lần, gộp toàn bộ embedding trên cả tập đánh giá (ví dụ toàn bộ `1.960` hoặc toàn bộ `7.000` clips, hoặc toàn bộ subset tương ứng) rồi mới tính Fréchet distance **một lần duy nhất** — tuyệt đối không tính trung bình `FAD` theo từng clip hoặc từng shard.
   - `KL` và `Clip` nhân `1000` khi trình bày bảng; dùng đúng `CLAP` (`630k-audioset-best.pt` + `roberta_config.json`) và `Audiobox Aesthetics` (`audiobox_checkpoint.pt`) đã khóa parity (`EXACT_MATCH_OK`).
   - Không làm giả nghiên cứu nghe (Listening Study): Giai đoạn D phải thu thập đánh giá từ người nghe thật, không thay thế bằng `PQ` hay mô phỏng từ LLM.

### Tham Số Đã Khóa Của `V5-BlindRoute-v3`
- Script train: [v5_kaggle_train_blind_route.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_blind_route.py) · Script infer: [v5_infer_blind_route_dev_gpu.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_infer_blind_route_dev_gpu.py) · Core: [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py)
- Cờ CLI khóa chuẩn:
  ```text
  --out-name v5_blind_route_v3 --gate-bias-init -3.5 --gamma-init-hi 1.2657 --gamma-lr-mult 5.0 --stage2-epoch 6 --lambda-ms 0.75 --lambda-g 0.002 --u-deadzone-lo 0.25 --u-deadzone-hi 0.57 --local-comp-eta 0.8 --epochs 20 --batch-size 12 --lr 5e-4
  ```
- Stage-1 checkpoint hiện tại (`400/80` pilot): `artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/standalone_u.pt` (`374.425` B, SHA-256 `eb02cc4890c6b8b8e1b479f80e4b08b54597014563e1f9ef172bf25ce4bc0702`, `92.473` params).
- Checkpoint `V5-BlindRoute-v3` hiện tại (`400/80` pilot): `artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt` (`8.255.392` B, SHA-256 `af4e8e2f180ecedf156d8e89d3d08fb388012a0c1dd0d5078cae77a7d2c45bde`, `2.045.567` total / `1.953.094` trainable params, `best_ep=20`, `best_score=1.6928`, `parity=0.0`, `nan=0`).

---

## 1. Sửa lỗi kỹ thuật (Nhóm A) & đồng bộ bản thảo (Nhóm B) · P0 · 0 giờ train

- **Nhóm A — Sửa lỗi kỹ thuật & thống kê bắt buộc (`0h` train):**
  1. **`W1` (Bất đối xứng RMS `Base-CTF` vs `v3`):** Chạy đối chứng công bằng `Base-CTF + RMS match` (nhân scalar `rms_s / rms_y` trên output đã lưu của `Dev 280` và `Confirm 1.960`) trước khi so sánh `volume` guard hay số guard fail.
  2. **`W2` (Lỗi bootstrap CI của `FAD-CLAP`):** Trong `confirm_1960/bootstrap_ci.json`, `delta = -0.03525` nằm ngoài CI percentile `[-0.04760, -0.03616]` do độ chệch mẫu hữu hạn của hiệp phương sai 512 chiều khi rút có hoàn lại. Sửa `v5_confirm_score.py` sang **BCa / bias-corrected bootstrap** hoặc **delete-$d$ jackknife / `FAD_∞`** (Gui et al., 2024).
  3. **`W5` (Phân tích 2 nguồn ngoại lai `clip` trên `Confirm 1.960`):** Đo `u_loc / u_eff` của 6 clip thuộc `1134121` và `1484137` (chiếm `100.1%` chênh lệch `mean`, trong khi `v3` có `median = 2.75e-8 < A0 3.48e-8` và thắng `A0` về `PQ` trên `5/6` clip).
- **Nhóm B — Sửa nội dung, tuyên bố & trích dẫn trong bản thảo (`SC203_Week05_Music_Restoration.tex` & `Report-v5.md`):**
  1. **Sửa `W3`:** Xóa tuyên bố "`gamma(f)` hạ xuống `0.19/0.20` để chống chói `bright`" (đã bị `B2_gamma1` phủ nhận: `gamma=1.0` cho `bright = -0.0174` và `All PQ +0.0245`, `Rev PQ +0.0612`, `0/15` guards); hạ tuyên bố H1 (chưa có đối chứng `Base-CTF + PQ`) và H2 theo số `B1` (`Spearman` ô `0.284` trên Reverb, `27.6%` log-mag) và `E1/E2` (oracle modulation không vượt `E0` về `PQ`).
  2. **Sửa `W4`:** Đổi tiêu đề/tuyên bố thành **"Degradation-Label-Free Fusion/Routing over a Frozen Prompt-Conditioned Teacher"**, nói rõ `A0` nhận prompt suy hao ground-truth lúc inference.
  3. **Đồng bộ số liệu & chi phí:** Cập nhật `Iter1`, `Confirm 1.960`, `B1`, `B2 + E1–E5`; điền đủ ô `A0` (`Rev MSD = 0.3853`, `NR PQ = 7.6761`); thêm bảng `Params / Peak VRAM / RTF` tách riêng `A0`, `V5` (`2.05M` additional params), và tổng `A0 + V5`; chú thích thay đổi `A0 FAD` trong Diary; giữ chuẩn `Kates & Arehart, JASA (2015)` (`doi:10.1121/1.4931899`) và mã arXiv SonicMaster `2508.03448`. [Bản thảo Week 05](SC203_Week05_Music_Restoration.tex)

## 2. Giai Đoạn A — `Locked Confirm` (`280` nguồn = `1.960` clips, 0 giờ train mới)

### Mục tiêu
Kiểm chứng **một lần duy nhất (single-shot)** hiệu năng tổng quát của `V5-BlindRoute-v3` (đã chọn từ `Dev 280` và train trên `400/80` nguồn) trên `280` nguồn `locked_confirm_sources` (`1.960` clips) hoàn toàn tách biệt nguồn (`overlap=0` theo [pilot_splits.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v4/pilot_splits.json)).

### Khóa giao thức trước khi mở Confirm

Lưu manifest theo `sample_id/source_id`, kiểm tra giao nguồn với Pilot Train/Val và Dev, ghi SHA-256 checkpoint, inference config, prompt A0, phiên bản scorer, seed bootstrap, tập con và danh sách arm. Bốn arm chính là Input, A0, Base-CTF và v3. Clean là tham chiếu. Thêm V4-8 A1 từ đầu nếu bài đưa ra kết luận đối với mốc có nhãn trên Confirm. Chốt trước so sánh chính: Reverb PQ của v3 so với Base-CTF và bộ chỉ số All (SSIM, KL×1000, FAD, PQ) so với A0.

### Các Nhánh So Sánh (Arms)

| Arm | Nguồn Checkpoint / Dữ Liệu | Ghi chú |
|---|---|---|
| `Input` & `Clean` | `data/manifests/` + `inputs_manifest.csv` | Mốc tham chiếu đầu vào & ground-truth (`N=1.960`). |
| `A0` (SonicMaster) | Output gốc `SonicMaster` (`ab32b2d`) | Baseline chính thức cần vượt hoặc cân bằng. |
| `V5-Base-CTF` | `v5_base_ctf` (`1.953.070` params) | Baseline fusion phức PQ-free không định tuyến (làm đối chứng bắt buộc để chứng minh giá trị của kiến trúc định tuyến). |
| `V5-BlindRoute-v3` *(Chính)* | `v5_blind_route_v3/best.pt` | Ứng viên V5 khóa chuẩn. |
| `V4-8 A1` *(Tùy chọn)* | Đã chạy hoặc tái lập trên cùng `1.960` clips | Mốc tham chiếu dùng nhãn reverb (`reverb-labeled ceiling`). |
| `V5-BlindRoute-Iter1` *(Tùy chọn)* | `v5_blind_route_iter1/best.pt` | Nếu muốn đo thêm biến thể hậu kiểm vòng 2. |

### Quy Trình Chạy & Output
1. Tạo script batch inference (tái sử dụng logic `forward_track` + blind `rms_s / rms_y` match từ [v5_infer_blind_route_dev_gpu.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_infer_blind_route_dev_gpu.py)) đọc đúng `280` nguồn trong `pilot_splits.json -> locked_confirm_sources` (`1.960` clips).
2. Chạy inference cho `V5-Base-CTF` và `V5-BlindRoute-v3` (và arm tùy chọn nếu user chọn); xác minh `1.960/1.960` WAV tồn tại, `nan=0`, parity đầu ra khớp mẫu kiểm tra.
3. Chấm điểm đầy đủ: `SSIM`, `KL×1000`, `FAD-CLAP` (gộp toàn bộ `1.960` embedding tính một lần), `Audiobox PQ`, `Reverb MSD`, toàn bộ `15` Attribute Guards (`clip×1000`, `stereo`, `bright`, `volume`, v.v.), chia nhóm `All (1.960)`, `Reverb`, `Non-Reverb`, `Clip`, `Single`, `Double+Triple`.
4. Tính `Paired Bootstrap 95% CI` theo đơn vị `280` nguồn (`source-clustered bootstrap`, `B=2.000` hoặc `5.000` lần lấy mẫu lại) giữa v3 với A0 và Base-CTF. Mỗi lần lấy mẫu lại giữ các clip cùng nguồn và ghép cùng nguồn giữa các arm. Với FAD, tính lại từ embedding gộp của lần lấy mẫu đó, ghi model, số chiều, số embedding và cách ước lượng covariance.
5. Lưu toàn bộ kết quả vào `artifacts/10_extension/v5/confirm_1960/` (`per_clip.csv`, `summary.json`, `bootstrap_ci.json`, `guard_audit.json`).

### Dự Toán Thời Gian (Giai đoạn A)
- **Inference GPU (Kaggle T4/P100 hoặc local GPU):** `~35 phút/arm` trên Kaggle GPU (`~1.0–1.1s/clip` tương đương tốc độ đã đo trên `Dev 280`, hoặc `~2.5 giờ` nếu chạy tuần tự cả 2–3 arm trên local GPU).
- **Scoring (`SSIM`, `KL`, `CLAP`, `PQ`, `15` Guards):** `~1.5–2.0 giờ/arm` (có thể tái dùng embedding `Clean` và `A0` một lần duy nhất).

### Hoàn tất và diễn giải A

Đối soát đủ 1.960 clip mỗi arm, parity, lỗi đọc/silent/NaN, bảng từng nhóm, 15 guard kèm `n` và CI cho các chênh lệch đã đăng ký. Ghi rõ hướng tác động và khoảng bất định kể cả khi kết quả khác Dev. Một kết quả yếu hoặc âm vẫn hoàn tất phép xác nhận. Chỉ tuyên bố tương đương với mốc có nhãn nếu đã định trước biên tương đương và kiểm định phù hợp.

Kỳ vọng từ pilot để đối chiếu gồm SSIM cao hơn, FAD và KL thấp hơn A0, PQ trên reverb/clipping cao hơn Base-CTF và không có vi phạm ở các guard đủ mẫu. Báo riêng ΔPQ so với A0 cùng CI để lượng hóa đánh đổi.

## 3. Giai đoạn B — Từ checkpoint v3 đến các đối chứng cần train

### B1. Đo lợi ích của hành động trên Pilot Val 560 · P0 · 0 lượt train

1. Truyền rõ `--ckpt` trỏ đến `v5_blind_route_v3/out/v5_blind_route_v3/best.pt` và `--out-dir` mới, ví dụ `artifacts/10_extension/v5/v3_action_audit/`. Script audit hiện mặc định dùng v2. Kiểm tra cấu hình v3 và parity giữa render theo gate gốc với `forward_normalized` trước khi đo. [Script audit](scripts/extension/v5_pilot_val_mismatch_audit.py)
2. Trên cùng crop và cùng cách căn thời gian/chuẩn hóa, render đường predictive trước trộn trực tiếp (`F_w + residual_scale × r_ms`), `keepP` (pha P, biên độ qua gate nền, giữ residual), `routeS` (pha S, tăng biên độ teacher theo γ, tắt residual), teacher và v3 bình thường. Encoder của v3 vẫn thấy teacher ở cả đường predictive. Predictive-only độc lập được train ở B3.
3. Dùng clean để tính `ΔD = D(keepP,c) − D(routeS,c)`. Giá trị dương nghĩa là mở teacher có lợi theo D. Đo với modulation và một thước đo độc lập đã chốt, ví dụ log-magnitude sau render. So radar với ba target lần lượt từ `(x,S)`, `(P,S)` và `(keepP,routeS)`. Báo cáo riêng độ phân giải ô TF và clip. Ghép utility trung bình của clip với metric cấp clip.
4. Xuất CSV có ID clip/nguồn, nhóm, điểm radar, sai số từng hành động, ΔD và dấu thắng. Báo Spearman, CI 95% bootstrap theo nguồn, tỷ lệ routeS thắng theo khoảng điểm radar, trước hết trong reverb, sau đó trong clipping và nhóm còn lại. Phân tầng severity khi có metadata và đủ nguồn. Nhãn chỉ dùng khi phân tích. Dùng các ô gần `u_loc=0.5` để kiểm tra mức lợi ích thực tế sau ánh xạ thành `u_eff≈0.78`.
5. Để ước lượng phần có thể cải thiện bằng đổi target, thay bản đồ dự đoán bằng từng bản đồ oracle trên cùng lưới, giữ nguyên ngưỡng và bộ trộn. Ghi rõ clean chỉ dùng cho phép chẩn đoán. Oracle tối ưu theo modulation vẫn cần chấm độc lập trên waveform.

### B2. Trần biên độ, ngưỡng routing & Oracle E1–E5 trên Dev 280 · P0 · Đã hoàn tất (`0` lượt train)

- **Đã thực thi bằng streaming `PCM_16` tại [v5_oracle_b2_stream.py](scripts/extension/v5_oracle_b2_stream.py) & [v5_oracle_b2_score.py](scripts/extension/v5_oracle_b2_score.py); kết quả lưu tại [results_table.md](artifacts/10_extension/v5/oracle_b2_dev280/results_table.md):**
  - `B2_gamma1` (`gamma=1.0`): `All PQ = 7.5982` (`+0.0245` vs `E0`), `Rev PQ = 7.4664` (`+0.0612`), `Rev FAD = 0.2096` (sát `A0 = 0.2029`), `All FAD = 0.0968`, `0/15` guards, `ΔAll SSIM = −0.0178`.
  - `B2_thr_050_075` (`[0.50, 0.75]`): `Rev u_eff` tụt `0.6071 → 0.2758`, `Rev PQ −0.2756` (`7.1295`), trượt guard `bright` (`+0.0893`).
  - `E1_oracle_xs` (`PQ 7.5604`), `E2_oracle_ps` (`PQ 7.5530`, `Rev u_eff = 0.5074`), `E4_oracle_ps_gamma1` (`PQ 7.5805`, `Rev MSD 0.3982`): Radar học được không kém oracle modulation ở bước trộn hiện tại; chính thước đo modulation co `u_eff` trên Reverb khi thay `x → keepP`.
  - `E3_oracle_indep` (`PQ 7.5180`, `Rev PQ −0.1068`): tách 3 cổng độc lập bằng log-mag làm mất đồng bộ pha–biên độ (`u_A 0.3832`, `u_phi 0.5074`, `u_R 0.7860`) và làm xấu `PQ`/`KL`.
  - `E5_no_align` (`ΔPQ +0.0004`, `Rev FAD 0.2385 vs 0.2355`): `cos(P, S)` giảm `0.7356 → 0.0013 / −0.0004` ở trung–cao tần, nhưng ô gần triệt tiêu `|u_mix| < 0.2` chỉ chiếm `0.55%` toàn tập (`1.10%` khi `gp > 0.05`).

### B3–B6. Đối chứng phương pháp trên Pilot/Dev

Dùng cùng Pilot Train 400 nguồn / Pilot Val 80 nguồn, seed, crop, ngân sách tương ứng từng stage và quy tắc chọn epoch. Chấm cùng 280 clip Dev sau khi khóa cấu hình. Mọi arm báo số tham số, chi phí, metric waveform và guard theo cùng giao thức. Lưu cấu hình, checkpoint, log và bảng chênh lệch theo nguồn.

| Ưu tiên | Thí nghiệm | Thành phần cần train và đối chứng | Đầu ra quyết định |
|---|---|---|---|
| **B3 · P1.1** | Giá trị của teacher | Train predictor gần 1,95M tham số từ đầu, chỉ nhận `x`. Encoder, raw stats, scale, residual và cân RMS cuối bài đều phải chạy được khi chỉ cấp `x`. Kiểm tra cả cấp dữ liệu train và đường infer. | Bảng Input / predictive-only / A0 / Base-CTF / v3. Báo chi phí A0 riêng. |
| **B4 · P1.2** | Giá trị của utility target | Cùng radar 28 cue, fit riêng hard winner `1[dS<dP]`, soft gate từ chênh lệch chưa chuẩn hóa và relative utility từ khoảng cách phổ (log-magnitude hoặc MR-STFT, chọn trước). Dùng radar two-scale hiện có làm mốc nếu giao thức khớp. Cố định cặp tín hiệu tạo target và chỉ thay định nghĩa target. | Chấm cùng ΔD sau render của B1. Gắn từng radar vào Stage 2 v3 đóng băng để sàng lọc, rồi train lại Stage 2 cùng ngân sách cho các arm dùng để kết luận về hệ thống hoàn chỉnh. Báo PQ/SSIM/FAD và guards. |
| **B4 tiếp theo B1** | Lệch giữa target và hành động | Giữ modulation, kiến trúc, ngưỡng và quy tắc γ như nhau. Tạo target train từ `(x,S)`, `(P,S)` hoặc `(keepP,routeS)` với model sinh target đã đóng băng. Train radar trên Pilot Train, chọn epoch trên Pilot Val. Ưu tiên cặp target mà B1 chỉ ra có chênh lệch. | Bảng cô lập việc đổi cặp tín hiệu. Iter1 làm mốc tham khảo vì đã thay đổi đồng thời target, γ và deadzone. Nếu lợi ích gắn với modulation, tiếp tục so fast-only và slow-only. |
| **B5 · P1.3** | Radar global và local cùng dung lượng | Giữ backbone radar 92.473 tham số và dữ liệu. Train bản global với phép gộp đặc trưng tạo một dự đoán/clip, broadcast để chấm trên cùng ô và cùng trọng số target. So bản local có cùng ngân sách, áp dụng cùng quy trình Stage 2 như B4. | Bảng cả sai số radar và chất lượng phục hồi. Giữ global 3.825 tham số làm mốc phụ. Làm phẳng bản đồ local lúc infer chỉ đo độ nhạy của checkpoint. |
| **B6 · P1.5** | Vai trò loss cục bộ vs tách pha (`W3`) | Đóng băng radar gốc, train lại Stage 2: (1) `Uniform` với hằng số bằng trung bình của chính `w(t,f)=1−0.8u_eff(t,f)` trong từng clip; và (2) `Base-CTF + LocalUtilityComplexLoss` (không tách pha). Giữ nguyên phép nén, miền M/S, reduction và hệ số ngoài loss. | Bảng tách rạch ròi tác động của *trọng số cục bộ*, *giảm đều `w_comp`*, và *định tuyến tách pha*. [Mã train](scripts/extension/v5_kaggle_train_blind_route.py) |
| **Blind-Prompt · P1.4** | Mức phụ thuộc prompt của `A0` (`W4`) | `0` giờ train (infer `Dev 280`): chạy `A0` với 1 prompt chung duy nhất (`"Restore and master this music track"`) rồi cho qua `v3` đóng băng. | Đo `AUROC` của Radar, `FAD`, `PQ`, `SSIM` khi không có prompt ground-truth lúc inference. |

**Kết quả B4–B5 đã có.** B4 đã sàng lọc `spectral_relative` (target log-magnitude) trên Stage 2 đóng băng. Hai nhánh được chọn để train lại Stage 2 là `hard` và `predictor_teacher`. Chỉ cần train lại Stage 2 cho `spectral_relative` nếu so sánh hai hệ thống đã tối ưu đầy đủ theo từng target. B5 đã train lại đối chứng global/local cùng 92.473 tham số. Trên Dev, local có PQ cao hơn và FAD thấp hơn, global có SSIM cao hơn. [Báo cáo và bảng ablation](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/cbc3f56909b7090c93766fcc0ba8fdf8a3a88f1f/docs/v5_plan/REPORT.md)

**Cách chạy và đọc kết quả B6.** Dùng cùng split, radar đóng băng, seed, lịch Stage 2 và quy tắc chọn epoch của v3. Chấm trên cùng 280 clip Dev với cùng cách cân RMS. Báo PQ toàn tập và reverb, SSIM, KL×1000, FAD-CLAP gộp, các guard đủ mẫu và CI 95% cho chênh lệch ghép theo nguồn.

- So v3 với `V5 + Uniform` để đo giá trị của **vị trí** giảm trọng số loss. Kiểm tra trọng số trung bình theo từng clip khớp giữa hai nhánh.
- So v3 với `Base-CTF + LocalUtilityComplexLoss` để đo phần thay đổi do **cơ chế ghép của v3** khi hai nhánh cùng dùng loss cục bộ. Phép so này đánh giá cả cơ chế ghép, gồm pha, biên độ và residual.
- Nếu CI chứa 0, báo độ lớn và độ bất định của chênh lệch. Kết luận tương đương cần biên tương đương và kiểm định riêng.

### Quyết định sau B và các thí nghiệm có điều kiện

- Giữ utility cục bộ làm đóng góp chính khi B1 cho thấy điểm radar dự đoán được lợi ích trong cùng loại suy hao, B4 chứng minh giá trị so với target đơn giản và B5 cho thấy lợi ích xuống đầu ra. Nếu hard winner cho kết quả sát nhau, báo chênh lệch và CI. Nếu radar chủ yếu tách nhóm reverb, thu hẹp kết luận và ưu tiên đổi target. Bảng B được coi là hoàn tất khi các đối chứng đã chọn có kết quả, kể cả kết quả âm.
- **Suy luận trên v3 trước.** Đo bất đồng pha có trọng số năng lượng, tỷ lệ bin có norm của hỗn hợp pha dưới 0.2, coherence stereo và STFT inconsistency từ tensor trước iSTFT. Có thể so circular interpolation, giữ pha P, gate cố định hay một lưới nhỏ các tổ hợp pha/biên độ/residual trên cùng ví dụ. Train đầu ra nhiều gate chỉ khi oracle sau render cho thấy lợi ích. Để kiểm tra khả năng định vị, đánh giá trên clip có khoảng clipping đã biết và đo ảnh hưởng ngoài đoạn suy hao.
- **Train theo câu hỏi còn mở.** Đối chứng gate học end-to-end hoặc classifier có nhãn hữu ích khi cần so supervision. Các đối chứng Stage 2 khác gồm γ cố định, bỏ stereo loss, thêm radar vào complex blend, tắt radar trong bộ trộn tách pha và consistency loss. Chỉ làm thí nghiệm direct fusion có/không PQ supervision khi giữ kết luận nhân quả về PQ. Teacher thứ hai thuộc giai đoạn E.

## 4. Giai đoạn C — Clean Retrain Trên Official `val_manifest.csv` (`500` nguồn) & Đánh Giá Full Official Test Set (`7.000` clips)

### Lý Do Thiết Yếu Cho Tính Chặt Chẽ Khoa Học
Hiện tại `pilot` (`400/80`) và `Dev 280` (`40`) được tách từ các nguồn trong `test_manifest.jsonl` (`1.000` nguồn), nên dù `400/80/40/280` không trùng `source_id`, mô hình V5 pilot vẫn đang học từ một phần tập nguồn của `test_manifest.jsonl`. Giai đoạn C **loại bỏ hoàn toàn rào cản này** bằng cách tách `Train_V5 / Val_V5` từ **`val_manifest.csv` (`500` nguồn = `3.500` clips)** — tập hoàn toàn rời rạc với cả `train` gốc (`23.500` nguồn) lẫn `Official Test Set` (`1.000` nguồn = `7.000` clips), đúng theo [manifest_summary_report.md](file:///d:/SonicMaster_Reproducing/data/manifests/manifest_summary_report.md).

### Các bước C1–C5

#### Bước `C1` — Tạo Đầu Ra `A0` (SonicMaster Frozen) Cho Official `val_manifest.csv` (`3.500` clips)
- Kiểm tra `val_manifest.csv` (`3.500` clips / `500` nguồn) đã có đủ audio sạch (`Clean`) & suy hao (`Degraded`) trên Google Drive / local hoặc stage từ `amaai-lab/SonicMasterDataset` revision `04cc0dd51ff748b41373308d9ee152796c840233` với kiểm tra SHA-256.
- Chạy **SonicMaster chính thức** (`ab32b2d`, Euler `10` steps, `seed=0`, `fp32`) trên đủ `3.500` clips theo từng shard `source_id`.
- **Dự toán GPU:** Với tốc độ đã đo của SonicMaster `~8.05s/clip` (trong `PLAN.md` của `14_run7000`), `3.500 × 8.05s ≈ 28.175s ≈ 7.83 GPU-hours`. Chia thành `4–5` shard song song trên Kaggle GPU -> **`~2.0–2.5 giờ` wall-clock**.
- Lưu `a0_val_3500` manifest + WAV hashes + audit log (xác nhận `3.500/3.500`, `0` silent drop).

#### Bước `C2` — Chia Split Sạch & Kiểm Toán Độ Độc Lập (`Disjointness Audit`)
- Chia `500` nguồn của `val_manifest.csv` thành:
  - **`Train_V5_Clean`:** `420` nguồn (`2.940` clips)
  - **`Val_V5_Clean`:** `80` nguồn (`560` clips)
  - Chia theo `source_id`, phân tầng (stratified) theo phân bố single / double+triple / reverb để cân bằng với `test_manifest.jsonl`.
- **Kiểm toán bắt buộc:** Chạy script kiểm tra tập hợp `source_id`:
  - `Train_V5_Clean ∩ Val_V5_Clean == ∅`
  - `(Train_V5_Clean ∪ Val_V5_Clean) ∩ Official_Test_1000 == ∅`
  - `(Train_V5_Clean ∪ Val_V5_Clean) ∩ SM_Train_23500 == ∅`
  - Xuất `artifacts/10_extension/v5/clean_retrain/clean_splits.json`.

#### Bước `C3` — Huấn Luyện Sạch Từ Đầu & Khóa Cấu Hình `gamma` (`C3 → C3b`)
- **Trạng thái chuẩn bị dữ liệu (`C1`, `C2`, `C3-data` trên `codex/v5-plan`):** Đã chuẩn bị xong và đối chiếu SHA-256 cho toàn bộ `3.500` crop 5s stereo `44.1 kHz` (`2.940` train / `560` val) trong `artifacts/10_extension/v5/clean_retrain/clean_splits.json` và `clean_meta.json`.
- **Cơ sở thực nghiệm cho bài toán `gamma` (từ `B2`, `MedleyDB`, `B3–B5`):**
  - Trên `Dev 280`, đặt `gamma = 1.0` lúc suy luận (`B2_gamma1`, `0h` train lại) trên checkpoint `v3` giúp **`All PQ` `7.5737 → 7.5982`** (`+0.0245`, CI95 `[+0.0143, +0.0357]`, kéo `ΔPQ vs A0` từ `-0.0716` lên `-0.0470`), **`Rev PQ` `7.4051 → 7.4664`** (`+0.0612`), **`All FAD` `0.1037 → 0.0968`**, **`Rev FAD` `0.2355 → 0.2096`**, đạt **`0/15` guards** (`bright = -0.0174`), đổi lại `All SSIM` giảm nhẹ `-0.0178` (`0.8089 → 0.7910`, vẫn hơn `A0 = 0.6064` tới `+0.1846`) và `All KL×1000 +0.0286` (CI chứa 0). Trên `MedleyDB OOD (N=16)`, `gamma = 1.0` cũng không sụp (`PQ 7.9326 → 7.9391`, `KL 0.8432 → 0.8280`).
  - Tuy nhiên, **không được cứng hóa thẳng `gamma = 1.0` lúc train rồi đẩy ngay lên `Official Test 7.000` mà chưa kiểm tra trên `Val_V5_Clean`**: `B2_gamma1` mới kiểm chứng ở *inference* trên trọng số train kiểu `v3`, trong khi đối chứng `B4` cho thấy guard `bright` rất nhạy khi đổi động lực huấn luyện Stage 2 (`B4 hard +0.0625`, `B4 predictor_teacher +0.0747` vượt ngưỡng `+0.05`, chỉ `v3` giữ trọn `12/12` guard đủ mẫu).
- **Cấu hình lõi đã chốt cho Clean Retrain (sau `B3–B5`):**
  - **Radar Stage 1:** Giữ `StandaloneBlindUtilityNet` (`local`, `92.473` params, target modulation gốc trên `(x, S)` — vì `B3` sụt nặng, `B4` trượt `bright`, `B5 global` thua `v3 local` về `PQ` và `FAD`).
  - **Lịch & hệ số loss Stage 2 khóa đúng chuẩn `v3`:** `epochs=20`, `stage2_epoch=6`, `batch_size=12`, `lr=5e-4`, `seed=20261201`, `gate_bias_init=-3.5`, `lambda_ms=0.75`, `lambda_g=0.002`, `local_comp_eta=0.8`; chọn epoch bằng công thức validation loss gốc `v3` (`STFT + 0.5*KL + 0.5*Mod + 0.40*EQ + 0.75*MS`, từ epoch `6` trở đi).

1. **Train `V5-Stage1-U (Clean)`** trên `420/80` (`Train_V5_Clean / Val_V5_Clean`), không rò rỉ dữ liệu `test_manifest.jsonl`.
   - Hiệu chỉnh lại deadzone `[u_lo_clean, u_hi_clean] = [p50, p85]` hoàn toàn **không nhãn** trên `Val_V5_Clean` (`560` clip) từ `V5-Stage1-U (Clean)`, rồi khóa cố định giá trị này cho mọi nhánh Stage 2 bên dưới.
2. **Train `V5-Base-CTF (Clean)`** làm mốc đối chứng PQ-free không định tuyến.
3. **Chạy A/B xử lý `gamma` (train 2 biến thể Stage 2 trên `Train_V5_Clean`, tuyệt đối chưa chạm `Official Test 7.000`):**
   - **Ứng viên 1 — `C4_gamma1_fixed` (Kiến trúc tối giản):** Thêm cờ `--fixed-gamma-one` vào `V5BlindRouteNet` ([v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py)) và [v5_kaggle_train_blind_route.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_blind_route.py) — không tạo/không học `gamma_band_logits`, cố định `gamma = 1.0` (`gm_eff = g_ms + u_eff * (1.0 - g_ms)`) trong cả train lẫn infer, bỏ `gamma_init_hi` và `gamma_lr_mult`, ghi `"fixed_gamma_one": true` vào metadata checkpoint (`1.953.070` trainable / `2.045.543` total params).
   - **Ứng viên 2 — `C4_v3_learned` (Đối chứng an toàn theo `v3` gốc):** Giữ `gamma_band = 0.90 * sigmoid(gamma_band_logits)` (`--gamma-init-hi 1.2657 --gamma-lr-mult 5.0`) khi train Stage 2. Khi đánh giá trên `Val_V5_Clean`, suy luận đủ **2 chế độ** từ cùng 1 checkpoint này:
     - `C4_v3_learned (infer=learned)` — giữ nguyên `gamma_band` đã học.
     - `C4_v3_learned (infer=gamma1)` — ghi đè `gamma = 1.0` lúc suy luận (lưu cờ `"infer_gamma_override": 1.0` trong biên nhận).
   - *(Mốc đối chứng cùng split)*: Kèm đối chứng có nhãn (`V4-8 A1` hoặc classifier cùng split C2) để so sánh ngang hàng trên `Official Test 7.000`. Công khai nguồn pilot/Dev đã dùng trong quá trình phát triển khi diễn giải kết quả official.
4. *(Tùy chọn)* Train `V5-Iter1-U` + `V5-BlindRoute-Iter1 (Clean)` nếu cần báo cáo thêm ở Phụ lục.

#### Bước `C3b` — Đánh Giá Trên `Val_V5_Clean` (`560` clip full 30s) & Quy Tắc Chọn Khóa Trước (`Pre-Registered Selection`)
- **Chấm đủ trên `80` nguồn / `560` clip full 30s của `Val_V5_Clean` (đối chiếu với `A0` và `V5-Base-CTF (Clean)` cùng split):** `SSIM`, `KL×1000`, `FAD-CLAP` (pooled `560` clip), `Audiobox PQ` (All & Reverb), `Reverb MSD`, `15` Attribute Guards (`<= +0.05` so với `A0` trên mọi nhãn có `n >= 10`), và `Paired BCa / Jackknife 95% CI` theo `80` nguồn.
- **Tầng 1 — Lọc cứng (`Hard Gate` trên `Val_V5_Clean`):**
  - `0` vi phạm trên tất cả Attribute Guards đủ mẫu (`n >= 10`, đặc biệt soi `bright`, `clip`, `stereo`, `volume`).
  - `All KL×1000 <= 1.05 × A0` và `All SSIM >= A0 + 0.12`.
- **Tầng 2 — Quy tắc chọn đúng 1 cấu hình V5 Clean duy nhất cho `Official Test 7.000`:**
  1. Xét ba cấu hình `C4_gamma1_fixed`, `C4_v3_learned(infer=learned)` và `C4_v3_learned(infer=gamma1)`. Nếu cả ba trượt Tầng 1, dừng trước C4 và kiểm tra nguyên nhân trên validation. Nếu chỉ một cấu hình đạt, chọn cấu hình đó.
  2. Nếu có ít nhất hai cấu hình đạt, ưu tiên `C4_gamma1_fixed` khi cấu hình này đạt Tầng 1 và khi so với `C4_v3_learned(infer=gamma1)`, PQ thấp hơn tối đa 0.01 và FAD-CLAP cao hơn tối đa 0.005. Dùng số chưa làm tròn và giữ nguyên mốc so sánh ở cả hai điều kiện.
  3. Các trường hợp còn lại chọn trong các chế độ của `C4_v3_learned` đạt Tầng 1. Nếu chỉ một chế độ đạt, chọn chế độ đó. Nếu cả hai đạt, chọn `infer=gamma1` khi PQ cao hơn và FAD-CLAP bằng hoặc thấp hơn `infer=learned`. Khi hai chỉ số đánh đổi hoặc PQ bằng nhau, dùng `infer=learned`; chế độ này cũng là mặc định cho mọi trường hợp còn lại.
- **Biên nhận khóa trước (`Single-Shot Lock`):** Ghi kết quả so sánh `Val_V5_Clean`, ứng viên được chọn, SHA-256 checkpoint, `u_deadzone_lo_clean / hi_clean`, và chế độ `gamma` vào `artifacts/10_extension/v5/clean_retrain/locked_c4_selection.json` **trước** khi chạy `C4`. Trên `Official Test 7.000` chỉ chạy **đúng 1 mô hình V5 Clean đã khóa** (tuyệt đối không chạy nhiều biến thể `gamma` trên Test rồi chọn sau).
- **Dự toán thời gian `C3 → C3b`:** `V5-Stage1-U` (`~4 phút`) + `V5-Base-CTF` (`~105 phút`) + `C4_gamma1_fixed` (`~105 phút`) + `C4_v3_learned` (`~105 phút`) = `~5.3 GPU-hours` (chạy song song 2–3 notebook trên Kaggle mất `~1.8–2.0 giờ` wall-clock), cộng `~30–45 phút` render & chấm `Val_V5_Clean (560)`.

#### Bước `C4` — Đánh Giá Trên Toàn Bộ Official Test Set (`7.000` clips / `1.000` nguồn)
1. Chạy suy luận `V5-Base-CTF (Clean)` và `V5-BlindRoute-v3 (Clean)` trên toàn bộ `7.000` clips của `test_manifest.jsonl` (chia shard theo `source_id`, mỗi arm `~2.1 GPU-hours` tổng cộng, chạy 2–3 shard song song mất **`~45–60 phút` wall-clock**).
2. Chấm điểm đầy đủ `Input`, `VAE Roundtrip` (nếu có sẵn trong artifact `14_run7000`/M1, đối chiếu trực tiếp), `A0 (SonicMaster)`, `V5-Base-CTF (Clean)`, `V5-BlindRoute-v3 (Clean)`:
   - **Tách đủ 3 nhóm theo quy chuẩn `GEMINI.md`:** `Single Variant (4.000 clips)`, `Double + Triple Variants (3.000 clips)`, và `All Variants (7.000 clips)`.
   - **Tái lập đầy đủ định dạng Bảng 1 (EQ 8 thuộc tính + Mic + X-band), Bảng 2 (Compression, Punch, Reverb 4 loại, Clip×1000, Volume, Stereo), Bảng 3 (`FAD-CLAP`, `KL×1000`, `SSIM`, `PQ`)**, kèm đối chiếu cột `Paper`, `Measured A0`, `Measured V5`, `Delta`.
   - Kiểm tra đủ `15` Attribute Guards trên `7.000` clips + `Reverb MSD` + `Source-clustered Paired Bootstrap 95% CI` (`1.000` nguồn).
   - Lưu toàn bộ artifact tại `artifacts/10_extension/v5/official_test_7000/`.

#### Bước `C5` — Kiểm Tra Tổng Quát Hóa Trên RIR & Suy Hao Chưa Từng Thấy (`Unseen RIR / Degradation Check`, `0h` train mới)
- Lấy checkpoint **`V5-BlindRoute-v3 (Clean)`** đã đóng băng từ `C3` và `A0` (`SonicMaster`), chạy suy luận trên `50–100` mẫu nhạc sạch được gắn thêm **RIR phòng thu công khai mới** và **đường cong clipping/EQ ngoài dải tham số tạo dữ liệu của `SonicMasterDataset`**.
- Đối chiếu `V5-BlindRoute-v3 (Clean)` vs `V5-Base-CTF (Clean)` vs `A0` về `PQ`, `FAD`, `SSIM`, tỷ lệ hủy pha và khả năng mở cổng `u_eff` trên vang phòng lạ (`< 0.2 GPU-h` inference).

### Tiêu Chí Qua Cổng (`Gate C`)
- `clean_splits.json` chứng minh `0` giao nguồn giữa `Train_V5_Clean / Val_V5_Clean` và `Official Test (1.000 nguồn)`.
- Chấm đủ `7.000/7.000` mẫu (`Single=4.000`, `Double+Triple=3.000`), không silent drop ẩn, `FAD-CLAP` tính một lần duy nhất trên pooled embeddings.
- `V5-BlindRoute-v3 (Clean)` giữ vững `0` vi phạm nghiêm trọng trên `15` Attribute Guards, vượt `A0` và `V5-Base-CTF (Clean)` về cân bằng `FAD / KL×1000 / SSIM / PQ / Stereo / Bright`.

---

## 5. Giai đoạn D — Subjective Blind Listening Study (`M4`) & Full-Song Audit

### 5.1. Thiết Kế Listening Study Độc Lập & Mù Đôi (Double-Blind)
1. **Chọn mẫu phân tầng (Stratified Sampling từ kết quả `Official Test 7.000` của Giai đoạn C):**
   - Chọn **35–40 đoạn (snippets 30s)** phân bố đều qua 4 nhóm:
     - `10` mẫu **Reverb** (Small / Big / Mixed / Real),
     - `10` mẫu **EQ / Spectral** (`bright`, `dark`, `muddy`, `warm`, `vocals`, `X-band`, `Mic`),
     - `10` mẫu **Dynamics / Clipping / Stereo** (`clip`, `compression`, `punch`, `stereo`, `volume`),
     - `5–10` mẫu **Multi-degradation (Double + Triple)**.
   - Mỗi mẫu gồm 5 phiên bản ẩn danh mã hóa bằng hash ngẫu nhiên: `Input`, `A0 (SonicMaster)`, `V5-Base-CTF (Clean)`, `V5-BlindRoute-v3 (Clean)`, và `Clean` (hidden reference để hiệu chỉnh người nghe).
   - *(Nguyên tắc GEMINI.md)*: Không chọn mẫu dựa trên điểm `PQ` cao nhất cho `V5`; lấy mẫu ngẫu nhiên phân tầng cố định bằng `seed` công bố trước. Nếu đồng bộ loudness để trình phát nghe công bằng (`-16 LUFS` hoặc `-14 LUFS`), chỉ áp dụng **trên bản copy dành cho giao diện nghe**, tuyệt đối không ghi đè file WAV đánh giá metric gốc và ghi log offset dB rõ ràng.
2. **Giao diện Web Nghe Mù Cục Bộ (Local Blind AB/MUSHRA-style HTML App):**
   - Xây dựng app tĩnh/nhẹ đọc audio được xuất ra thư mục riêng, tráo thứ tự A/B/C/D/E ngẫu nhiên theo từng câu hỏi & từng người nghe.
   - Chấm **2 trục điểm (thang 1–7, khớp protocol Nghiên cứu 1 trong paper gốc):**
     1. **Perceived Audio Quality (1–7):** Độ sạch sẽ, tự nhiên, không méo/chói/artifact.
     2. **Restoration Fidelity vs Reference (1–7):** Mức độ giữ đúng nhạc tính, stereo và màu âm so với bản Reference (`Clean`).
3. **Phân tích thống kê (trên phiếu người nghe thật):**
   - Lọc kiểm tra độ tin cậy người nghe (hidden reference `Clean` phải cao hơn `Input` rõ ràng).
   - Báo cáo **MOS ± 95% CI**, **Paired t-test / Wilcoxon signed-rank test** với hiệu chỉnh đa kiểm định **Holm–Bonferroni** giữa `V5-BlindRoute-v3` vs `A0` và vs `V5-Base-CTF`.
   - Tuyệt đối không thay thế phiếu người nghe thật bằng điểm `PQ` hay mô phỏng từ AI.

### 5.2. Kiểm Chứng Full-Song (`forward_track` OLA Stitching)
- Chạy `V5-BlindRoute-v3 (Clean)` và `A0` trên tập bài hát đầy đủ (`full-song` nếu có sẵn hoặc các bản nhạc dài 3–4 phút hợp lệ). Dùng cấu hình inference v3 (chunk `8s`, hop `4s`) làm mốc khi kiểm tra Hann overlap-add. Ghi riêng phép thử cửa sổ dài đã đề xuất cho full-song (chunk `30s`, hop `15s`).
- Kiểm toán thực tế:
  - Phát hiện đường nối (`seam artifact` / nhảy biên độ / nhảy pha tại biên cửa sổ) qua chỉ số gián đoạn năng lượng/pha tại ranh giới chunk và kiểm tra nghe trực tiếp.
  - Xác nhận độ ổn định của gate `g(f,t)` giữa các đoạn verse/chorus khác nhau trong cùng một bài dài.

### Tiêu Chí Qua Cổng (`Gate D`)
- Hoàn thành thu thập đánh giá từ hội đồng người nghe thật (khuyến nghị `>= 10–15` người nghe hợp lệ, mỗi người chấm đủ hoặc phân lô cân bằng `35–40` câu), có file CSV ẩn danh, script thống kê và bảng `MOS ± 95% CI + p-value`.
- Xác nhận không có lỗi đường nối OLA nghiêm trọng trên nhạc dài.

---

## 6. Giai đoạn E (Mở Rộng Tùy Chọn — Kịch Bản 3 Sau Khi Qua `Gate C & D`)

> **Mục đích:** Mở rộng tính tổng quát của phương pháp bằng thực nghiệm chuyển đổi hệ sinh–phân biệt (*cross-teacher / cross-pair generalization*). **Không chạy mục này trước khi hoàn tất Giai đoạn A–D.**

- Giữ nguyên nguyên lý 2 giai đoạn của `V5` (`StandaloneBlindUtilityNet` + `Decoupled Routing` + `Counterfactual Utility-Weighted Complex Loss`), **thay thế Teacher `S` (`SonicMaster A0`)** bằng một mô hình tạo sinh / khử vang thứ 2 (hoặc thử thêm một cặp predictor–generator khác trên tập kiểm chứng con tách biệt nguồn).
- Kiểm chứng xem cấu trúc *Counterfactual Utility + Phase-Consistent Fusion* có tiếp tục vượt `Base-CTF` khi nguồn tạo sinh $S$ và kiểu lệch pha thay đổi hay không.

---

## 7. Lập ngân sách theo loại công việc

| Giai đoạn | Chi phí cần tính khi lập lịch |
|---|---|
| A, B1, B2 | 0 lượt train. A dự trù khoảng 35 phút infer mỗi arm trên Kaggle và 1,5–2 giờ chấm mỗi arm theo ước lượng cũ. B1 phải render lại hành động của v3. B2 có hai cấu hình mới trên Dev. Đo thời gian một batch để ước tính render, scoring và bootstrap. |
| B3–B6 | B3–B5 đã chạy. B6 còn hai lượt Stage 2, mỗi lượt khoảng 105 phút theo thời gian pilot, tổng khoảng 3,5 GPU-giờ. Tính riêng chi phí render và chấm trên Dev 280. |
| C | Bốn lượt train clean (`Stage 1`, `Base-CTF`, `C4_gamma1_fixed`, `C4_v3_learned`) khoảng `5,3` GPU-giờ cộng `~30–45` phút chấm `Val_V5_Clean (560)` để khóa `locked_c4_selection.json` trước khi chạy `Official Test 7.000`. Phần `C1` tạo A0 cho `3.500` val đã xong; phần đánh giá `7.000` test khoảng `4,2` GPU-giờ infer cho 2 arm (`Base-CTF` + 1 ứng viên V5 đã khóa) cộng scoring. Ghi riêng các arm bổ sung. |
| D, E | D dùng checkpoint clean, cần thời gian của người nghe. E lập ngân sách riêng theo teacher và tập kiểm chứng được chọn. |

## 8. Thứ tự bàn giao

1. Dùng các kết quả đã lưu của A, B1–B5 và W1–W5 để đồng bộ bảng và diễn giải trên nhánh làm việc. Ghi rõ mốc có RMS match, CI FAD đã sửa, phạm vi prompt và các guard đủ mẫu.
2. Chạy hai nhánh B6 và báo hai chênh lệch đã nêu ở Mục 3. Song song, hiện thực và kiểm tra cờ `--fixed-gamma-one` ở cả đường train và infer, sau đó chạy C3 trên split sạch 420/80.
3. Chấm ba cấu hình trên Val 560, áp dụng C3b và lưu `locked_c4_selection.json` nếu có cấu hình đạt.
4. Dùng cấu hình đã khóa để chấm C4 trên 7.000 clip cùng các mốc đối chứng. Tiếp theo kiểm tra RIR và suy hao mới (C5), thu phiếu nghe thật và kiểm tra biên nối trên bài dài (D).

# Kế Hoạch Thực Thi Toàn Diện — Hybrid-V5 (Locked Confirm -> Ablation -> Clean Retrain & Test 7.000 -> Listening Study)

> **Trạng thái:** `PLAN SAVED — CHỜ LỆNH THỰC THI` (Chưa khởi chạy bất kỳ job training, inference, hay Kaggle push nào).  
> **Ứng viên V5 khóa chuẩn (Locked Candidate):** `V5-BlindRoute-v3` (dựa trên kết quả Dev 280: 0/15 vi phạm thuộc tính, PQ = `7.5737`, FAD = `0.1037`, SSIM = `0.8089`, KL×1000 = `0.9932`).  
> **Tài liệu liên quan:** [HYBRID_V5_REPORT.md](file:///d:/SonicMaster_Reproducing/HYBRID_V5_REPORT.md) · [SONICMASTER_DIARY.md](file:///d:/SonicMaster_Reproducing/SONICMASTER_DIARY.md) · [pilot_splits.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v4/pilot_splits.json) · [val_manifest.csv](file:///d:/SonicMaster_Reproducing/data/manifests/val_manifest.csv) · [manifest_summary_report.md](file:///d:/SonicMaster_Reproducing/data/manifests/manifest_summary_report.md)

---

## 0. Nguyên Tắc Bắt Buộc & Khóa An Toàn (`GEMINI.md`)

1. **Khóa nguồn & biến thể (`Provenance & Pinning`):**
   - Backbone SonicMaster giữ nguyên, đóng băng hoàn toàn: commit `ab32b2d456e461b6bbc188d666caf2eabefa2f31`, trọng số `amaai-lab/SonicMaster` revision `93c7fa73c4dd446c9e656af34524b5f6a416afda`, Euler `10` steps, `seed=0`, precision `fp32`.
   - Bộ dữ liệu chính thức: `amaai-lab/SonicMasterDataset` revision `04cc0dd51ff748b41373308d9ee152796c840233`.
2. **Tuyệt đối không rò rỉ nhãn hay điểm chất lượng (`Degradation-Label-Free Supervised Restoration` & `PQ-Free Optimization`):**
   - Toàn bộ nhánh `V5` tuân thủ chuẩn **degradation-label-free supervised restoration** và **perceptual-quality-score-free optimization** (lựa chọn kỷ luật thực nghiệm để tránh *Goodhart's Law* — không dùng `Audiobox PQ` trong loss hay chọn mẫu, không đọc nhãn suy hao ở đầu vào train/infer).
   - Các baseline không định tuyến dùng thuật ngữ **"PQ-free complex TF fusion baseline inspired by Tongyi [arXiv:2601.19113]"**.
   - **Đóng băng phản thực tế không gian lận gradient:** Trong `v5_core.py`, `utility_net` luôn đóng băng (`requires_grad_(False)` + `eval()` + `torch.no_grad()`) và `LocalUtilityComplexLoss` gọi `u_eff_tf.detach()`, đảm bảo gradient tái tạo tuyệt đối không chảy ngược vào radar.
   - **Khung câu chuyện & tiêu đề paper đề xuất (`Counterfactual Utility-Guided Phase-Consistent Fusion for Generative–Predictive Audio Restoration`):**
     - *Thông điệp cốt lõi:* Dự đoán lợi ích phản thực tế cục bộ (`Restoration utility`) để điều phối ghép lai nhất quán pha giữa nhánh giữ sóng ($P$) và nhánh tạo sinh ($S$) mà không cần nhãn suy hao hay mô hình chất lượng cảm nhận (`PQ/SQA`).
     - *Contribution 1 — Local Counterfactual Utility Estimation:* Dự đoán lợi ích tương đối cục bộ không cần nhãn suy hao, kiểm chứng tương quan cả với hành động đã render sau iSTFT (`Spearman = 0.7494`).
     - *Contribution 2 — Utility-Conditioned Phase-Aware Fusion:* Điều phối riêng biên độ, pha đơn vị và residual bằng cùng bản đồ `u_eff` khi nhánh tạo sinh lệch pha.
     - *Contribution 3 — Quality-Metric-Free Fusion Training:* Vượt `PQ-free complex TF fusion baseline` (cùng `1.95M` params, không chứng minh Tongyi sụp đổ khi bỏ `SQA`), đặt tên loss chuẩn là **`Counterfactual Utility-Weighted Complex Loss`**, mô tả hiệu năng so với mốc có nhãn `V4-8 A1` là **tương đương (`comparable`)**, và đối với `Teacher A0` ($\Delta PQ = -0.0715$ trên `Dev 280`) **chỉ tuyên bố** *"cải thiện độ bền vững, giảm lỗi lệch pha và bảo toàn cấu trúc/stereo vượt trội trong khi duy trì chất lượng cảm nhận cạnh tranh"* (không tuyên bố thắng `A0` trên mọi metric).
3. **Bảo vệ tập `Locked Confirm` (`280` nguồn = `1.960` clips) và `Official Test` (`1.000` nguồn = `7.000` clips):**
   - Tuyệt đối không dùng `Locked Confirm` hay bất kỳ phần nào của `Dev 280` để chọn hyperparameter trong Giai đoạn A/C; mọi khảo sát ablation Giai đoạn B chỉ chạy trên `Dev 280` (`40` nguồn = `280` clips), tuyệt đối giữ sạch `Locked Confirm`.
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
- Checkpoint `V5-BlindRoute-v3` hiện tại (`400/80` pilot): `artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt` (`8.255.392` B, `2.045.567` total / `1.953.094` trainable params, `best_ep=20`, `best_score=1.6928`, `parity=0.0`, `nan=0`).

---

## 1. Tổng Quan Lộ Trình 4 Giai Đoạn

```
[Giai đoạn A: Locked Confirm 1.960] ---> [Giai đoạn B: Ablation Đơn Biến & Tương Tác (Dev 280)]
        (0h train, ~35p infer GPU)                (11 runs mới + 4 mốc có sẵn)
                                                            |
                                                            v
[Giai đoạn D: Listening Study + Full-Song] <--- [Giai đoạn C: Clean Retrain (val 500 nguồn) -> Test 7.000 + Unseen RIR]
        |                                           (~7.8h A0 trên val + ~3.5h train V5 + ~2.5h eval 7.000)
        v
[Giai đoạn E (Tùy chọn Kịch bản 3): Second Predictor–Generator Pair]
```

---

## 2. Giai Đoạn A — `Locked Confirm` (`280` nguồn = `1.960` clips, 0 giờ train mới)

### Mục tiêu
Kiểm chứng **một lần duy nhất (single-shot)** hiệu năng tổng quát của `V5-BlindRoute-v3` (đã chọn từ `Dev 280` và train trên `400/80` nguồn) trên `280` nguồn `locked_confirm_sources` (`1.960` clips) hoàn toàn tách biệt nguồn (`overlap=0` theo [pilot_splits.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v4/pilot_splits.json)).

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
4. Tính `Paired Bootstrap 95% CI` theo đơn vị `280` nguồn (`source-clustered bootstrap`, `B=2.000` hoặc `5.000` lần lấy mẫu lại) giữa `V5-BlindRoute-v3` vs `A0` và vs `V5-Base-CTF`.
5. Lưu toàn bộ kết quả vào `artifacts/10_extension/v5/confirm_1960/` (`per_clip.csv`, `summary.json`, `bootstrap_ci.json`, `guard_audit.json`).

### Dự Toán Thời Gian (Giai đoạn A)
- **Inference GPU (Kaggle T4/P100 hoặc local GPU):** `~35 phút/arm` trên Kaggle GPU (`~1.0–1.1s/clip` tương đương tốc độ đã đo trên `Dev 280`, hoặc `~2.5 giờ` nếu chạy tuần tự cả 2–3 arm trên local GPU).
- **Scoring (`SSIM`, `KL`, `CLAP`, `PQ`, `15` Guards):** `~1.5–2.0 giờ/arm` (có thể tái dùng embedding `Clean` và `A0` một lần duy nhất).

### Tiêu Chí Qua Cổng (`Gate A`)
- Đủ `1.960/1.960` mẫu cho mọi arm, `0` lỗi `NaN/silent drop`.
- `V5-BlindRoute-v3` đạt `0/15` vi phạm Attribute Guards trên `1.960` clips (`violations=[]`).
- Trên `All (1.960)`: `FAD` và `KL×1000` cải thiện rõ rệt so với `A0`, `SSIM` vượt `A0` lớn (`+0.18` đến `+0.20`), và `PQ` giữ sát `A0` (không tụt mạnh kiểu `V5-Base-CTF`, chứng minh vượt trội `V5-Base-CTF` trên `Reverb PQ` và `Clip PQ` với `95% CI` dương).

---

## 3. Giai đoạn B — Bảng Ablation Đơn Biến Đầy Đủ (`Dev 280`, `N=280`)

### Mục tiêu
Vì tiến hóa `v1 -> v2 -> v3` trước đây có nhiều thay đổi gộp cùng lúc, Giai đoạn B thực hiện **ablation đơn biến có kiểm soát (single-factor controlled ablation)** xung quanh mốc tâm `V5-BlindRoute-v3` trên `Dev 280` để cô lập chính xác đóng góp của từng cơ chế trong bài báo.

### Bảng Thiết Kế 15 Dòng Ablation (11 Run Mới + 4 Mốc Đã Có)

| # | Tên Biến Thể Ablation | Yếu Tố Cô Lập (Thay Đổi Duy Nhất So Với `#0`) | Trạng Thái | Cách Thực Thi / Flag CLI |
|---|---|---|---|---|
| **#0** | **`V5-BlindRoute-v3` (Full V5)** | Mốc chuẩn đầy đủ: Decoupled routing + Local U + `local_comp_eta=0.8` + deadzone `[0.25, 0.57]` + learned `γ(f)` + `λ_ms=0.75` | **Đã có** | `matched_dev_v5_blind_route_v3/summary.json` |
| **#1** | **`V5-Base-CTF` (No Routing)** | Bỏ hoàn toàn định tuyến & gate (fusion phức thuần túy) | **Đã có** | `matched_dev_v5_base_ctf/summary.json` |
| **#2** | **`w/o Local Utility (Global-U)`** | Dùng scalar `U_global` cho toàn bộ 257 bin thay cho `U(f,t)` TF cục bộ (`η=0.8` vẫn giữ nhưng map phẳng theo `U_global`) | **Run mới 1** | Thêm flag `--global-u-only` vào `v5_core.py` & `v5_kaggle_train_blind_route.py` |
| **#3** | **`w/o Local Complex Loss`** | Tắt nhân trọng số `1 - η·u_eff` trong loss phức (`η = 0.0`, giữ nguyên kiến trúc mạng `v3`) | **Run mới 2** | Đã có sẵn flag: `--local-comp-eta 0.0` |
| **#4** | **`w/o Unlabeled Deadzone Calib`** | Bỏ hiệu chỉnh quantile `[p50, p85]` không nhãn (`[0.25, 0.57]`), giữ nguyên ngưỡng cứng thô `[0.25, 0.75]` | **Run mới 3** | Đã có sẵn flag: `--u-deadzone-lo 0.25 --u-deadzone-hi 0.75` |
| **#5** | **`w/o Learned γ(f) (Fixed γ=0.50)`** | Đóng băng `γ(f) = 0.50` (logit = `0.0`, không học đường cong theo tần số) | **Run mới 4** | Thêm flag `--freeze-gamma` vào `v5_kaggle_train_blind_route.py` |
| **#6** | **`w/o Stereo M/S Loss`** | Tắt loss khớp Side/Mid stereo (`λ_ms = 0.0`) | **Run mới 5** | Đã có sẵn flag: `--lambda-ms 0.0` |
| **#7** | **`+ Circular Phase Interp`** | Bật nội suy pha đường tròn theo cung ngắn nhất (tránh điểm kỳ dị khi `Δφ=180°, g_p=0.5`, kiểm tra tác động lên `bright`/`stereo`/`PQ`) | **Run mới 6** | Thêm flag `--use-circular-phase` (mặc định `False`) vào `v5_core.py` & script train |
| **#8** | **`Magnitude-only Fusion (Keep P Phase)`** | Trộn biên độ bằng `gm_eff` nhưng khóa cứng `gp = 0` giữ pha của `P` (cô lập giá trị của định tuyến pha) | **Run mới 7** | Thêm flag `--mag-only-keep-p-phase` (mặc định `False`) vào `v5_core.py` & script train |
| **#9** | **`Shuffled / Uniform Utility Complex Loss`** | Trộn hoán vị không gian `u_eff` trong `LocalUtilityComplexLoss` (giữ nguyên độ giảm trung bình, chứng minh lợi ích đến từ đúng vị trí `u_eff(t,f)`) | **Run mới 8** | Thêm flag `--shuffle-local-comp-u` (mặc định `False`) vào `v5_kaggle_train_blind_route.py` |
| **#10** | **`Degradation-Detection Gating Baseline`** | Giữ nguyên kiến trúc Stage-1 (`92.473` params, `28` cues) & toàn bộ Stage-2 `v3`, **chỉ đổi target Stage-1 sang nhãn nhị phân `is_reverb / is_nonlinear`** (chứng minh `Degradation detection ≠ Restoration utility`) | **Run mới 9** | Thêm flag `--stage1-binary-label-target` vào `v5_kaggle_train_stage1_u.py` -> train Stage-2 như `v3` |
| **#11** | **`Radar + Naive Complex Blend (w/o Decoupled)`** | Giữ `u_eff` của Radar & `LocalUtilityComplexLoss`, nhưng trộn số phức thẳng `(1-gm_eff)·F_w + gm_eff·Z_s` (tương tác 2×2: có Radar nhưng không có tách Pha/Biên độ) | **Run mới 10** | Thêm flag `--complex-linear-blend-with-radar` (mặc định `False`) vào `v5_core.py` & script train |
| **#12** | **`Decoupled Routing w/o Radar`** | Giữ bộ trộn tách 3 ngả nhưng tắt Radar (`u_eff = 0`, chỉ dựa vào `g_ms` của Decoder; tương tác 2×2: có tách Pha/Biên độ nhưng không có Radar) | **Run mới 11** | Thêm flag `--no-radar-decoupled` (mặc định `False`) vào `v5_core.py` & script train |
| **#13** | **`+ Iterative Action Utility (Iter1)`** | Dùng thêm `V5IterUtilityNet` vòng 2 (`gamma_cond_scale`) | **Đã có** | `matched_dev_v5_blind_route_iter1/summary.json` |
| **#14** | **`Labeled Reference (V4-8 A1)`** | Đối chứng có dùng nhãn `reverb` ground-truth trong backbone (mốc tham chiếu ngang `comparable` khi có nhãn) | **Đã có** | `matched_dev_v4_8_a1/summary.json` |

### Kiểm Toán Thống Kê & Cơ Chế Pha Bổ Sung (0 Giờ GPU — Khóa Lập Luận Phản Biện)
1. **Within-degradation Spearman + Source-clustered 95% CI (trên [per_clip.csv](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_pilot_val_mismatch_audit/per_clip.csv)):** Tính riêng tương quan Spearman trong từng nhóm suy hao (`Reverb`, `Clip`, `NR-NoClip`, `EQ`, `Stereo`) kèm khoảng tin cậy bootstrap phân cụm theo `source_id` (xử lý tính phụ thuộc giữa các ô T-F cùng clip/bài).
2. **Chỉ số chẩn đoán pha trên `Dev 280` & `Confirm 1.960`:** Đo thêm **energy-weighted phase disagreement $\Delta\phi(P, S)$**, **inter-channel stereo phase coherence** (L/R), và **tỷ lệ bin bị phase cancellation (`|u_mix| < 0.2`)** để so sánh trực tiếp `#0 (v3)` vs `#1 (Base-CTF)` vs `#7 (+ Circular Phase Interp)` vs `#8 (Magnitude-only)`.
3. **Đồ thị Cơ chế Pha (`Phase Disagreement Curve Δφ(P, S) vs Error`):** Phân tầng các clip/ô theo mức độ lệch pha giữa $P$ và $S$ (Thấp / Trung bình / Cao) từ các WAV đã suy luận, vẽ đường cong chứng minh khi $\Delta\phi$ tăng thì `V5-Base-CTF` suy giảm mạnh còn `V5-BlindRoute-v3` giữ ổn định.

### Yêu Cầu Kỹ Thuật Trước Khi Push Kaggle
1. Bổ sung `7` cờ tối thiểu trong Stage 2 + `1` cờ/chế độ binary classifier trong Stage 1 (`#10`), không phá vỡ mặc định của `v3`:
   - Stage 2: `--global-u-only`, `--freeze-gamma`, `--use-circular-phase`, `--mag-only-keep-p-phase`, `--shuffle-local-comp-u`, `--complex-linear-blend-with-radar`, `--no-radar-decoupled` (đều default `False`).
   - Stage 1 (`v5_kaggle_train_stage1_u.py`): `--stage1-binary-label-target` (default `False`, chỉ dùng cho baseline `#10`).
2. Bổ sung unit test cho toàn bộ các cờ vào [test_v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/tests/test_v5_core.py), chạy `pytest` pass `100%` trước khi upload/push.
3. Mỗi run dùng đúng `seed`, `batch-size 12`, `epochs 20`, `stage2-epoch 6`, `lr 5e-4`, và cùng frozen `standalone_u.pt` (riêng `#10` dùng checkpoint Stage-1 phân loại nhị phân cùng dung lượng `92.473` params) để đảm bảo **single-factor & capacity fairness**.

### Dự Toán Tài Nguyên (Giai đoạn B)
- **11 runs Kaggle train** × `~105 phút/run` (`~6.400s` như đã đo ở `v2`/`v3`/`Iter1`; `#10` thêm ~4 phút Stage-1) = `~19.3 GPU-hours` tổng cộng, chia song song trên 2–3 tài khoản Kaggle mất **`~6.5–7.0 giờ` wall-clock**.
- **11 runs Dev 280 infer + scoring** × (`~22 phút infer` + `~18 phút score`) = `~7.3 giờ` (có thể chạy song song trên nhiều GPU/CPU) + `0h GPU` cho đồ thị $\Delta\phi$ và within-degradation CI.

### Tiêu Chí Qua Cổng (`Gate B`)
- Đủ toàn bộ `15/15` dòng bảng ablation (`N=280`, `nan=0`), ghi rõ giá trị từng chỉ số (`All SSIM/KL/FAD/PQ`, `Rev PQ/FAD/MSD`, `NonRev SSIM/PQ`, `Clip PQ/KL`, `Bright`, `Stereo`, `|u_mix|<0.2`, Stereo Phase Coherence, số Guard violations), kèm báo cáo `within-degradation Spearman + source-clustered 95% CI` và đồ thị cơ chế `Δφ(P, S) vs Error`.
- Kiểm chứng định lượng được: (1) Định tuyến + Radar tương tác 2×2 (`#0` vs `#1`, `#11`, `#12`, `#2`); (2) `Restoration Utility ≠ Degradation Detection` (`#0` vs `#10`); (3) Định tuyến pha (`#0` vs `#8` vs `#7`); (4) `LocalUtilityComplexLoss` (`#0` vs `#3` vs `#9`); (5) Deadzone `[0.25, 0.57]`; (6) Learned `γ(f)`; và (7) Stereo M/S Loss.

---

## 4. Giai đoạn C — Clean Retrain Trên Official `val_manifest.csv` (`500` nguồn) & Đánh Giá Full Official Test Set (`7.000` clips)

### Lý Do Thiết Yếu Cho Tính Chặt Chẽ Khoa Học
Hiện tại `pilot` (`400/80`) và `Dev 280` (`40`) được tách từ các nguồn trong `test_manifest.jsonl` (`1.000` nguồn), nên dù `400/80/40/280` không trùng `source_id`, mô hình V5 pilot vẫn đang học từ một phần tập nguồn của `test_manifest.jsonl`. Giai đoạn C **loại bỏ hoàn toàn rào cản này** bằng cách tách `Train_V5 / Val_V5` từ **`val_manifest.csv` (`500` nguồn = `3.500` clips)** — tập hoàn toàn rời rạc với cả `train` gốc (`23.500` nguồn) lẫn `Official Test Set` (`1.000` nguồn = `7.000` clips), đúng theo [manifest_summary_report.md](file:///d:/SonicMaster_Reproducing/data/manifests/manifest_summary_report.md).

### Các Bước Thực Hiện Chi Tiết (`C1` -> `C4`)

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

#### Bước `C3` — Huấn Luyện Sạch Từ Đầu (Clean Retrain From Scratch)
1. **Train `V5-Stage1-U (Clean)`** trên `420/80` (`Train_V5_Clean / Val_V5_Clean`), không rò rỉ dữ liệu `test_manifest.jsonl`.
   - Hiệu chỉnh lại deadzone `[u_lo, u_hi] = [p50, p85]` hoàn toàn **không nhãn** trên tập `Val_V5_Clean` (hoặc `Train_V5_Clean`), khóa lại thành `u_deadzone_lo_clean`, `u_deadzone_hi_clean`.
2. **Train `V5-Base-CTF (Clean)`** làm mốc đối chứng PQ-free không định tuyến.
3. **Train `V5-BlindRoute-v3 (Clean)`** (cùng cấu hình khóa hoặc bản tinh chỉnh nếu `Gate B` chứng minh cải thiện rõ ràng từ một thành phần đơn biến như Circular Phase — chỉ áp dụng nếu đã chốt trước khi chạm test!).
4. *(Tùy chọn)* Train `V5-Iter1-U` + `V5-BlindRoute-Iter1 (Clean)` nếu cần báo cáo thêm ở Phụ lục.
- **Dự toán thời gian `C3`:** `V5-Stage1-U` (`~4 phút`) + `V5-Base-CTF` (`~105 phút`) + `V5-BlindRoute-v3` (`~105 phút`) = `~3.5 GPU-hours` (chạy song song 2 notebook mất `~1.8 giờ` wall-clock).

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
- Chạy `V5-BlindRoute-v3 (Clean)` và `A0` trên tập bài hát đầy đủ (`full-song` nếu có sẵn hoặc các bản nhạc dài 3–4 phút hợp lệ) bằng cơ chế cửa sổ trượt Hann overlap-add (`forward_track`, chunk `30s`, hop `15s`).
- Kiểm toán thực tế:
  - Phát hiện đường nối (`seam artifact` / nhảy biên độ / nhảy pha tại biên `15s`) qua chỉ số gián đoạn năng lượng/pha tại ranh giới chunk và kiểm tra nghe trực tiếp.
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

## 7. Tổng Hợp Dự Toán Tài Nguyên Toàn Dự Án (Giai Đoạn A–D Chính Thức)

| Giai Đoạn | Số Lần Train Mới | Inference Clips | Scoring Clips | Ước Lượng GPU-Hours | Wall-Clock Dự Kiến (Chạy Song Song Kaggle) |
|---|---|---|---|---|---|
| **A. Locked Confirm** | `0` | `1.960 × 2–3 arms` | `1.960 × 2–3 arms` | `~1.8 GPU-h` infer + scoring | `~2.5–3.5 giờ` |
| **B. Ablation (`Dev 280`)** | `11 runs` (`V5` + `Stage1-Cls` cho `#10`) | `280 × 11` | `280 × 11` | `~23.0 GPU-h` | `~7.5–9.0 giờ` (trên 2–3 TK Kaggle) |
| **C. Clean Retrain, Test `7.000` & Unseen RIR** | `3 runs` (`Stage1-U`, `Base-CTF`, `v3`) | `3.500` (`A0` trên `val`) + `7.000 × 2` + `~100` Unseen | `7.000 × 2–3` + `~100` | `~15.7 GPU-h` | `~6.0–7.5 giờ` (chia shard) |
| **D. Listening & Full-Song** | `0` | `~5–10` bài dài | Thống kê người nghe | `< 0.5 GPU-h` | Tùy tiến độ tuyển người nghe |
| **Tổng cộng A–D** | **14 runs chính thức** | **~24.500 clips** | **~22.500–28.500 clips** | **`~41–43 GPU-hours`** | **~16–20 giờ máy (chưa tính tuyển người nghe)** |

---

## 8. Checklist Quyết Định Chờ Người Dùng Chốt Trước Khi Bấm Chạy

Trước khi phát lệnh chạy Giai đoạn A / B / C, người dùng chỉ cần xác nhận 3 điểm sau:

1. **Phạm vi Arm cho Giai đoạn A (`Locked Confirm 1.960`):**
   - *Mặc định đề xuất:* Chạy `Input`, `A0`, `V5-Base-CTF`, và `V5-BlindRoute-v3` (`4` nhánh chính); thêm `V4-8 A1` (mốc đối chứng có nhãn) và `V5-BlindRoute-Iter1` nếu muốn đủ 6 nhánh ngay ở Confirm.
2. **Chiến lược thứ tự Giai đoạn A và B:**
   - *Đề xuất:* Chạy **Giai đoạn A trước** (`~3 giờ`, không tốn giờ train mới) để chốt sớm kết quả `V5-BlindRoute-v3` trên `1.960` clips, hoặc chạy song song A + B cùng lúc nếu muốn tiết kiệm tổng thời gian chờ.
3. **Danh sách 11 run Ablation ở Giai đoạn B + Kiểm toán 0h GPU:**
   - Xác nhận giữ đủ **15 dòng** (`11` run mới: `#2 Global-U`, `#3 w/o Local Complex Loss`, `#4 w/o Deadzone Calib`, `#5 Fixed γ=0.50`, `#6 w/o Stereo M/S`, `#7 + Circular Phase Interp`, `#8 Magnitude-only Keep P Phase`, `#9 Shuffled Utility Complex Loss`, `#10 Degradation-Detection Gating`, `#11 Radar + Complex Blend`, `#12 Decoupled w/o Radar` cùng `4` mốc có sẵn `#0, #1, #13, #14`), kèm kiểm toán 0h GPU (`within-degradation Spearman + source-clustered 95% CI` & `Đồ thị Δφ(P,S) vs Error`), và xác nhận thời điểm bắt đầu Giai đoạn A/B.

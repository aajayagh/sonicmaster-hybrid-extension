# Báo Cáo Nghiên Cứu & Thực Nghiệm Hybrid-V5 (`V5-Stage1-U` → `V5-BlindRoute-v3` & `Iter1`)

**Dự án:** Tái lập & Mở rộng *SonicMaster* (*Degradation-Label-Free & PQ-Free Hybrid Music Restoration*)  
**Ngày khóa báo cáo (Dev 280 & Pilot Val 560):** `2026-12-03`  
**Phạm vi:** Toàn bộ quá trình thiết kế giả thuyết, kiến trúc hai giai đoạn, kiểm chứng phân giải Nyquist & tính nhất quán STFT, chuỗi ablation trên `Dev 280` (`V5-Base-CTF`, `V5-BlindRoute v1 → v3`, `V5-BlindRoute Iter1`), kiểm toán đối chứng trên `Pilot Val 560`, cùng kết luận & giới hạn trung thực trước Phase 3.

> [!NOTE]
> **Minh bạch giao thức & phạm vi tuyên bố:**
> 1. **Thuật ngữ chuẩn xác:** Toàn bộ nhánh `V5` thực hiện **degradation-label-free training** (tuyệt đối không dùng nhãn loại suy hao như `reverb`, `clip`, `bright` ở đầu vào hay hàm mất mát) và **perceptual-quality-score-free optimization** (không dùng `Audiobox PQ` trong huấn luyện hay suy luận). Vì vẫn sử dụng bản sạch tham chiếu `c` khi huấn luyện, đây là *supervised restoration* không phụ thuộc nhãn suy hao (không phải unsupervised). Riêng teacher SonicMaster (`A0`) được chạy từ trước theo prompt chuẩn của tập test.
> 2. **Tách dữ liệu (`artifacts/10_extension/v4/pilot_splits.json`, `seed=20261122`, source-disjoint 100%):** Toàn bộ `800` nguồn hợp lệ trong [inputs_manifest.csv](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/inputs_manifest.csv) được chia từ `1,000` nguồn của `test_manifest.jsonl` (nơi SonicMaster `A0` đều là held-out vì `A0` chỉ train trên `23,500` nguồn `Train` gốc): `Pilot Train = 400` nguồn (`2,800` clips `5.0s`), `Pilot Val = 80` nguồn (`560` clips), `Dev 280 = 40` nguồn (`280` clips `30s`), và `Locked Confirm = 280` nguồn (`1,960` clips). **`Locked Confirm` vẫn khóa nguyên 100% chưa chạm tới.**

---

## Phần 1 — Bài Toán, 4 Giả Thuyết Khoa Học & Kiến Trúc Cốt Lõi

### 1.1. Bối cảnh & 4 Giả thuyết Khoa học (`H1`–`H4`)

Trong phục hồi và mastering nhạc đa suy hao trên sóng stereo `44.1 kHz`:
- **Nhánh discriminative ($P$)** hoạt động trực tiếp trên STFT tuyến tính giữ sóng và cấu trúc phổ rất tốt (`SSIM ~ 0.83`), qua tốt các lỗi EQ/dynamics/stereo, nhưng bất lực trước suy hao phi tuyến/mất thông tin như vang dài (`reverb`) và vỡ đỉnh nặng (`clipping`).
- **Nhánh generative teacher ($S$, checkpoint SonicMaster `A0`)** tái tạo chi tiết ngữ nghĩa và cảm nhận tốt (`PQ = 7.645` trên `Dev 280`), nhưng do đi qua latent diffusion + VAE nên pha bị trôi và cấu trúc sóng gốc suy giảm mạnh (`SSIM = 0.6064`, `FAD = 0.1674`), đồng thời có thể làm biến dạng không cần thiết ở vùng nhạc vốn sạch hoặc chỉ lỗi tuyến tính nhẹ.

`Hybrid-V5` đặt ra và kiểm chứng **4 giả thuyết khoa học**:

1. **H1 (Phase-Penalty Collapse trong Complex TF Fusion trực tiếp):** Khi ghép $P$ và $S$ bằng mạng Complex TF Fusion chuẩn (kiểu *PQ-free complex TF fusion baseline inspired by Tongyi* [[arXiv:2601.19113](https://arxiv.org/abs/2601.19113)] nhưng **không có** loss $L_{\text{SQA}}$), các hàm mất mát tái tạo nhạy pha (`Wav L1`, `Compressed Complex STFT L1`) sẽ phạt sai lệch pha tự nhiên của teacher $S$, đẩy gate trộn sụp đổ về $P$ ngay cả trên `reverb` nặng (`V5-Base-CTF`).
2. **H2 (Two-Scale Counterfactual Modulation Utility không nhãn & không PQ):** Có thể loại bỏ hoàn toàn nhãn degradation (như `BlindReverbHead` dùng nhãn reverb trong `V4-7c`/`V4-8 A1`) và không dùng `Audiobox PQ` bằng cách học một bộ định vị mù gọn nhẹ (`StandaloneBlindUtilityNet`, `92,473` params, không dùng hidden state $h$ của backbone) từ **lợi ích phản thực tế trên phổ điều chế hai thang thời gian**: `high_mod` (`10–80 Hz` trên cửa sổ `0.5s`) và `low_mod_2s` (`0.5–10 Hz` trên ngữ cảnh `2.0s`), chỉ trích từ `28` đặc trưng mù của cặp $(x, s)$.
3. **H3 (Decoupled Routing + Local Phase-Loss Relaxation + Deadzone Hiệu Chỉnh Theo Phân Vị Không Nhãn):** Phối hợp định tuyến tách **Pha – Biên độ – Residual** theo $u_{\text{eff}}(t,f)$ cùng hàm mất mát phức có trọng số cục bộ $w(t,f) = \operatorname{clip}(1 - \eta u_{\text{eff}}(t,f), 0, 1)$ (không chuẩn hóa mẫu số theo clip để không triệt tiêu trên clip full-reverb) sẽ đồng thời giải phóng hoàn toàn vùng suy hao phi tuyến cục bộ (`reverb`, `clipping`) và giữ độ sạch nguyên bản ở các bài tuyến tính (`bright`, `stereo`, `volume`), đạt `0/15` vi phạm guard.
4. **H4 (Iterative Rendered-Action Counterfactual Utility & Input-Conditioned $\gamma$):** Chuyển mục tiêu phản thực tế của Stage 1 từ so sánh rời rạc $(x, S)$ sang chấm trực tiếp **các hành động hoàn chỉnh sau iSTFT** (`A1 keepP`, `A3 routeS`, `A4 fullS`) kèm trần biên độ phụ thuộc đầu vào $\gamma(w, b, x, s)$ sẽ giảm lệch target sau khi Stage 2 thay đổi nhánh $P$ và cải thiện cân bằng độ trung thực phổ (`KL / SSIM`).

---

### 1.2. Kiến trúc 2 giai đoạn của `V5-BlindRoute` ([v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py))

1. **Tiền xử lý & Chuẩn hóa:** Cặp stereo `44.1 kHz` $(x, s)$ (đã căn lag `align_teacher_to_input`) đi qua `compute_track_norm(x, s)` theo $\text{scale} = \operatorname{RMS}(s)$ kèm `raw_stats = [log_rms_x, log_rms_s, gain_norm]`.
2. **Giai đoạn 1 — `StandaloneBlindUtilityNet` (`92,473` params, đóng băng sau khi train):**
   - **Kiểm chứng Nyquist cho target điều chế hai thang thời gian:**
     - `high_mod` (`10–80 Hz`, `0.5s`): trích qua path riêng `STFT(n_fft=256, hop=64)` tại [v4_8_phase_utility.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_8_phase_utility.py#L62-L83) $\Rightarrow f_{\text{env}} = 44100/64 = 689.06\text{ Hz}$, **Nyquist $= 344.53\text{ Hz} \gg 80\text{ Hz}$** (36 bin thật, $\Delta f \approx 2\text{ Hz}$).
     - `low_mod_2s` (`0.5–10 Hz`, cửa sổ ngữ cảnh `2.0s`): trích qua `STFT(n_fft=1024, hop=512)` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L86-L139) $\Rightarrow f_{\text{env}} = 44100/512 = 86.13\text{ Hz}$, **Nyquist $= 43.07\text{ Hz} \gg 10\text{ Hz}$** (20 bin thật, $\Delta f \approx 0.5\text{ Hz}$).
   - **Target phản thực tế không nhãn & không PQ:** Gộp $d_P = d_{\text{hm},P} + 0.5\,d_{\text{lm},P}$ và $d_S = d_{\text{hm},S} + 0.5\,d_{\text{lm},S}$ (ở Stage 1 gốc dùng $P = x$ nhằm loại hoàn toàn nguy cơ kế thừa nhãn từ V4):
     $$s_{\text{rel}}(w,b) = \frac{d_P - d_S}{d_P + d_S + 10^{-8}}, \qquad u^*(w,b) = \sigma\!\left(\frac{s_{\text{rel}}(w,b)}{0.08}\right)$$
   - **28 đặc trưng mù từ $(x, s)$ (không dùng backbone $h$):** 10 cue vật lý (`high_mod_xs`, `low_mod_2s_xs`, `crest_diff_xs`, `log_e_ratio_xs`, `phase_decorr_xs`, `flat2_cue`, `spec_flatness_diff_xs`, `flux_diff_xs`, `ms_ratio_diff_xs`, `log_rms_x_b`) + 18 thống kê phổ từ 24 dải tâm âm học gộp về 3 sub-band/macro-band (`log_mag_x`, `log_mag_s`, `log_diff`, `std_x`, `std_s`, `phase_cos`).
   - **Mạng:** `LayerNorm(28) -> Linear(28, 64) -> 2× Dilated Conv1d(d=1, 2) -> Band-Mix Linear -> Linear(64, 1)` dự đoán $u_{\text{loc}}(w,b)$, nội suy lên lưới STFT `(B, 1, 1025, T)`.
3. **Giai đoạn 2 — `V5BlindRouteNet` (`2,045,567` params = `1,953,094` trainable + `92,473` frozen):**
   - **Nhánh discriminative $P$:** `PsychoacousticBandEncoder` (`553,824` params) $\to$ `4× DualAxisBlock` (`433,152` params) $\to$ `Decoder` (`966,094` params) tạo bộ lọc phức `2×2` M/S (`dw0`), 6 tap đa khung (`dwk`), gate nền `g_ms`, và residual phức `r_ms` (scale `0.5`).
   - **Định tuyến tách pha/biên độ/residual:** Qua vùng chết $u_{\text{eff}}(t,f) = \operatorname{clip}\!\big((u_{\text{loc}} - u_{\text{lo}}) / (u_{\text{hi}} - u_{\text{lo}}), 0, 1\big)$:
     - *Pha:* $g_{\text{ph}} = u_{\text{eff}}$, $u_{\text{mix}} = (1 - g_{\text{ph}}) u_P + g_{\text{ph}} u_S$, chuẩn hóa đơn vị bằng $\sqrt{|u_{\text{mix}}|^2 + 10^{-6}}$.
     - *Biên độ:* $g_{m,\text{eff}} = g_{\text{ms}} + u_{\text{eff}}\,\gamma(f)\,(1 - g_{\text{ms}})$ với $\gamma(f) = 0.90\,\sigma(\text{gamma\_band\_logits}) \in (0, 0.9)$ học riêng 24 dải; $|Z|_{\text{fused}} = (1 - g_{m,\text{eff}})|F_w| + g_{m,\text{eff}}|Z_S|$.
     - *Residual & iSTFT:* $r_g = 1 - u_{\text{eff}}$, $\hat{Z} = |Z|_{\text{fused}} \frac{u_{\text{mix}}}{\sqrt{|u_{\text{mix}}|^2 + 10^{-6}}} + 0.5\,r_g\,r_{\text{ms}}$.
   - **Hàm mất mát huấn luyện (100% không nhãn & không PQ):**
     - `MultiResSTFTLoss` (`1.0`), `MelKLLoss` (`0.25`), `ModSpecLoss` (`0.25`), `MultiBandSpectralRatioLoss` (`0.40`, đối xứng 6 dải tần), Stage 2 `l_ms` (tỷ số RMS Side/Mid giữ stereo) + regularization `lambda_g`, `lambda_w = 0.005`.
     - Trong `v1/v2`: giảm `Wav L1 (0.5)` và `CompComplex L1 (0.5)` theo scalar clip $k_{\text{phase}} = 1 - \bar{u}_{\text{eff,clip}}$.
     - Trong `v3` & `Iter1`: thay bằng **`LocalUtilityComplexLoss`** ($\eta = 0.8$): $\mathcal{L}_{\text{comp}}^{\text{local}} = \operatorname{mean}\!\big((1 - 0.8\,u_{\text{eff}}(t,f))\,|\mathcal{C}(\hat{Z}) - \mathcal{C}(Z_c)|\big)$ kết hợp $u_{\text{deadzone}}$ hiệu chỉnh theo đúng phân vị không nhãn `[p50, p85]` trên `Pilot Val`.
   - **Suy luận toàn bài (`forward_track`):** Chunk `8.0s` overlap `50%` (Hann OLA) + cân bằng âm lượng mù theo teacher (`rms_s / rms_y`). Mọi checkpoint đều kiểm tra parity `forward_normalized` vs `forward_track` đạt `max_abs_diff = 0.0`.

---

## Phần 2 — Thực Nghiệm Đã Hoàn Tất & Số Liệu Kiểm Chứng

### 2.1. Kết quả Stage 1 — `V5-Stage1-U` (`tietietie/sonicmaster-v5-stage1-u-pilot`, `254.4s`)

| Mô hình | Params | Val wBCE ↓ | Val wMAE ↓ | Cell Spearman ↑ | AUROC Reverb ↑ | AUROC Miss ↑ | AUROC SevClip ↑ | FPR NR-Lin / Comp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `v5_global_u` (Global scalar) | `3,825` | `0.4964` | `0.2251` | `0.6153` | `0.9463` | `0.9019` | `0.9335` | `1.01% / 1.37%` |
| **`v5_standalone_u` (Local TF)** | **`92,473`** | **`0.4261`** | **`0.1732`** | **`0.7808`** | **`0.9788`** | **`0.9274`** | **`0.9368`** | **`0.0% / 0.0%`** |

- Đạt trọn vẹn **Gate 1a** tại `best_ep = 35/40`, `nan_count = 0` ([summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/summary.json)), không dùng backbone $h$, không dùng nhãn, không dùng PQ.
- Phân vị không nhãn trên `val_all` ([val_per_clip.csv](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/val_per_clip.csv)): `p50 = 0.2404`, `p85 = 0.5656`, `p90 = 0.6158`, `p95 = 0.7003`.

---

### 2.2. Chuỗi Ablation Đầy Đủ Trên `Dev 280` (`40` nguồn held-out, `280` clips `30s`)

Tất cả phiên bản đều chạy parity `0.000e+00`, `nan_count = 0`, chấm theo cùng giao thức `matched_dev_recheck` (`15` guards):

#### A. Bảng tổng hợp toàn tập (`All N=280`), `Single (N=160)` & `Multiple (N=120)`

| Hệ thống | Label / PQ | All SSIM ↑ | All KL×1000 ↓ | All PQ ↑ | All FAD ↓ | Single PQ ↑ | Mult PQ ↑ | Guard Violations (`15`) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `A0` (SonicMaster) | Teacher | `0.6064` | `1.1064` | `7.6452` | `0.1674` | `7.6906` | `7.5847` | — |
| `v3_blind` | 0 label, 0 PQ | `0.7277` | `1.0599` | `7.5568` | `0.1159` | `7.6364` | `7.4508` | — |
| `v4_4` | 0 label, 0 PQ | `0.8260` | `1.0475` | `7.3339` | `0.1304` | `7.5686` | `7.0208` | — |
| `V4-7c` *(mốc có nhãn)* | Reverb label | `0.8216` | `0.9045` | `7.5525` | `0.1061` | `7.6837` | `7.3776` | `[]` |
| `V4-8 A1` *(mốc có nhãn)* | Reverb label | `0.8220` | `0.9041` | `7.5820` | `0.1040` | `7.6969` | `7.4288` | `[]` |
| `V5-Base-CTF` *(no SQA)* | **0 label, 0 PQ** | `0.8304` | `1.0802` | `7.2657` | `0.1502` | `7.5144` | `6.9340` | `['bright', 'stereo', 'volume']` |
| `V5-BlindRoute v1` | **0 label, 0 PQ** | `0.8247` | `0.9666` | `7.5020` | `0.1118` | `7.6329` | `7.3274` | `['stereo']` (`0.12490`) |
| `V5-BlindRoute v2` | **0 label, 0 PQ** | `0.8224` | `0.9856` | `7.5067` | `0.1088` | `7.6347` | `7.3360` | `['bright']` (`0.00692`) |
| **`V5-BlindRoute v3`** *(Chốt)* | **0 label, 0 PQ** | `0.8089` | `0.9932` | **`7.5737`** | **`0.1037`** | **`7.6695`** | **`7.4460`** | **`[]` (15/15 PASS)** |
| **`V5-BlindRoute Iter1`** | **0 label, 0 PQ** | **`0.8174`** | **`0.9520`** | `7.5372` | `0.1056` | `7.6522` | `7.3838` | **`[]` (15/15 PASS)** |

#### B. Phân rã `Reverb (N=106)`, `Non-Reverb (N=174)` & `Clip (N=48)`

| Hệ thống | Rev SSIM ↑ | Rev KL ↓ | Rev PQ ↑ | Rev FAD ↓ | Rev MSD ↓ | NonRev SSIM ↑ | NonRev KL ↓ | NonRev PQ ↑ | Clip KL ↓ | Clip PQ ↑ | Clip FAD ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A0` | `0.5678` | `1.4762` | `7.5946` | `0.2029` | — | — | — | — | `0.8700` | `7.5831` | `0.2017` |
| `V4-7c` *(labeled)* | `0.6472` | `1.3363` | `7.4044` | `0.2540` | `0.3808` | `0.9279` | `0.6414` | `7.6427` | `0.8421` | `7.3436` | `0.1319` |
| `V4-8 A1` *(labeled)* | `0.6567` | `1.3431` | `7.4006` | `0.2548` | `0.3805` | `0.9227` | `0.6367` | `7.6925` | `0.7911` | `7.4941` | `0.1187` |
| `V5-Base-CTF` | `0.6845` | `1.5767` | `6.7586` | `0.3481` | `0.4004` | `0.9192` | `0.7778` | `7.5746` | `0.9850` | `7.0941` | `0.1577` |
| `V5-BlindRoute v1` | `0.6750` | `1.4252` | `7.2528` | `0.2649` | `0.3831` | `0.9159` | `0.6872` | `7.6537` | `0.8456` | `7.3716` | `0.1249` |
| `V5-BlindRoute v2` | `0.6689` | `1.4142` | `7.2746` | `0.2550` | `0.3848` | `0.9159` | `0.7246` | `7.6481` | `0.8508` | `7.3717` | `0.1221` |
| **`V5-BlindRoute v3`** | `0.6514` | `1.4075` | **`7.4051`** | **`0.2355`** | **`0.3791`** | `0.9048` | `0.7408` | **`7.6764`** | **`0.8037`** | **`7.4856`** | `0.1225` |
| **`V5-BlindRoute Iter1`** | **`0.6589`** | **`1.3776`** | `7.3213` | `0.2458` | `0.3829` | **`0.9140`** | **`0.6928`** | `7.6686` | `0.8309` | `7.4569` | **`0.1185`** |

#### C. Chẩn đoán Routing, Paired Bootstrap 95% CI & Guard chi tiết

- **Paired deltas (`All 280`, 95% CI):**
  - `V5-BlindRoute v3`: vs `A0` (`SSIM +0.2025 [+0.1840, +0.2218]`, `KL -0.1133 [-0.1786, -0.0472]`, `PQ -0.0716 [-0.1182, -0.0307]`); vs `v4_4` (`PQ +0.2398 [+0.1806, +0.3028]`, `KL -0.0544`).
  - `V5-BlindRoute Iter1`: vs `A0` (`SSIM +0.2110 [+0.1922, +0.2305]`, `KL -0.1544 [-0.2397, -0.0757]`, `PQ -0.1081 [-0.1638, -0.0591]`); vs `v4_4` (`PQ +0.2033 [+0.1516, +0.2566]`, `KL -0.0955 [-0.1419, -0.0500]`).
- **Sụp đổ của `V5-Base-CTF` (chứng minh H1):** Trên `Reverb (106)`, `V5-Base-CTF` chỉ mở `g_M = 0.0697`, `g_S = 0.0676` (`Reverb PQ = 6.7586`, `MSD = 0.4004`).
- **Tiến hóa Routing V5 trên `Dev 280` (`Reverb 106` vs `NR-NoClip 138` vs `Stereo NR 30`):**
  - `v1` (`dz=[0.25,0.75]`, `lambda_ms=0.45`, `s2=11`, `bias=-3.5`, `lambda_g=0.002`): `Rev gm_eff=0.3452`, `Stereo g_M/g_S=0.1175/0.1098` $\to$ `stereo = 0.12490` (FAIL).
  - `v2` (`dz=[0.25,0.75]`, `lambda_ms=0.75`, `s2=6`, `bias=-5.0`, `lambda_g=0.005`, `gamma_hi=1.2657`, `lr×5`): `stereo` tụt về `0.08793` (PASS), `All FAD=0.1088`, nhưng `lambda_g=0.005 + bias=-5.0` bóp luôn `g_M` trên `bright` (`0.1425 -> 0.0886`) làm `bright = 0.00692` (`norm=+0.0629` FAIL).
  - **`v3`** (`dz=[0.25,0.57]`, `local_comp_eta=0.8`, trả `bias=-3.5, lambda_g=0.002`, giữ `lambda_ms=0.75, s2=6, gamma_hi=1.2657, lr×5`): **`Rev u_eff=0.6071, gm_eff=0.4704`**, `bright g_M=0.1299` $\to$ **`bright = 0.00609 (norm=-0.0029)`**, **`stereo = 0.08454 (norm=+0.0273)`**, **`volume = 0.04663`**, **`dark = 0.00844`**, **`mic = 0.01228`**, **`15/15` guard PASS**. Learned `gamma_band` đạt `0.65–0.83` ở dải trung–cao (`8..21`) và tự hạ về `0.191 / 0.205` ở hai dải cận Nyquist (`22..23`).
  - **`Iter1`** (`dz=[0.25,0.47]`, `V5-Iter1-U`, `gamma_cond_scale=0.8054`): giảm `u_eff` trên `NR-NoClip` (`0.0700 -> 0.0645`) và `Stereo NR` (`0.0463 -> 0.0379`), giữ **`15/15` guard PASS** (`bright=+0.0449`, `stereo=+0.0463`, `xband=0.07005`, `boom=0.05659`).

---

### 2.3. Kiểm toán Mismatch & Rendered Actions trên `Pilot Val 560` & `V5-Iter1-U`

1. **Bước A Audit (`V5-BlindRoute-v2`, `560` clips, `22,400` ô T-F, `759.0s`, [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_pilot_val_mismatch_audit/summary.json)):**
   - **Tương quan `u_wb` khi đổi target từ `(x, S)` sang `(P_v2, S)` và `(A1 keepP, A3 routeS)`:**

     | Target đối chiếu (`u_wb` vs ...) | Spearman `All` (`22,400`) | Spearman `Reverb` (`8,560`) | Spearman `Clip` (`3,640`) | Spearman `NR-NoClip` (`11,880`) |
     |---|---:|---:|---:|---:|
     | `t_x_s` ($x$ vs $S$, Stage 1 gốc) | `0.7839` | `0.4052` | `0.6297` | `0.6686` |
     | `t_pv2_s` ($P_{v2}$ vs $S$) | `0.7662` | `0.3175` | `0.6087` | `0.6511` |
     | `t_a1_a3` (`A1 keepP` vs `A3 routeS`) | `0.7494` | **`0.2917`** | `0.5914` | `0.6287` |
     | `t_a1_a2` (`A1 keepP` vs `A2 Sph+Pmag`) | `0.7375` | **`0.2208`** | `0.5663` | `0.6167` |

   - **Chấm 5 complete rendered actions (`A0..A4`) bằng thước đo không nhãn/không PQ $D_{\text{comb}}$:**
     - `A2_SphPmag` (pha $S$ + biên độ $P$) cho **`mean_D` tệ nhất trên `Reverb` (`1.1246`)** — tệ hơn cả `A1_keepP` (`1.0864`), `A3_V2routeS` (`1.0225`), và `A4_fullS` (`1.0347`) — đi kèm **STFT inconsistency cao nhất (`0.3169` trên `Reverb`, `0.2598` trên `All`)** so với `0.1032 / 0.0858` của `A3`. Chứng minh pha–biên độ bắt buộc phải định tuyến đồng bộ.
     - `A0_v2` đạt `mean_D` tốt nhất ở cả 4 nhóm (`All 0.6970`, `Reverb 1.0167`, `Clip 0.8003`, `NR-NoClip 0.4991`).
2. **Stage 1b — `V5-Iter1-U` (`nthkhanh/sonicmaster-v5-iter1-u-pilot`, `249.7s`, [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_iter1_u/out/v5_iter1_u/summary.json)):**
   - Học từ rendered actions `A1, A3, A4` của `V5-BlindRoute-v3` trên `2,800` clips `Pilot Train` (`92,538` params): **không bị lạc quan giả trên train** (`train rev_u=0.4473` vs `val rev_u=0.4617`; `train all_u=0.2497` vs `val all_u=0.2630`).
   - Trên `Pilot Val (560)`: `AUROC Reverb = 0.9730`, `AUROC Miss = 0.9240`, `AUROC SevClip = 0.9082`, `FPR NR-Lin / Comp = 0.0%`, `val_wmae_u = 0.1574`, `global_spearman_g = 0.3700`. Tuy nhiên `reverb_spearman_u = 0.2853` (`reverb_spearman_g = 0.1415`), cho thấy khi chỉ nhìn 28 đặc trưng từ `(x, s)`, phân biệt mịn bên trong nhóm `Reverb` đã tiệm cận trần thông tin.

---

## Phần 3 — Kết Luận, Giới Hạn Trung Thực, Tính Mới & Tài Liệu Tham Khảo

### 3.1. Kết luận tổng hợp
1. **H1 được khẳng định dứt điểm:** Complex TF Fusion trực tiếp không có SQA (`V5-Base-CTF`) bị sụp đổ về nhánh $P$, tụt `Reverb PQ` còn `6.7586` và hỏng 3 guard (`bright, stereo, volume`).
2. **H2 + H3 tạo bước nhảy vượt trội (`V5-BlindRoute-v3` là bản chốt cho Phase 3):** Dù `0` nhãn degradation và `0` PQ, `V5-BlindRoute-v3` vượt `V5-Base-CTF` **`+0.3080` All PQ**, **`+0.6465` Reverb PQ**, giảm `FAD` `-31%` (`0.1502 -> 0.1037`), qua **`15/15` guards (`[]`)**, và **vượt hoặc ngang ngửa cả mốc có nhãn `V4-7c` & `V4-8 A1`** trên `All FAD (0.1037)`, `Reverb PQ (7.4051)`, `Reverb FAD (0.2355)`, `Reverb MSD (0.3791)`. So với teacher `SonicMaster A0`, `v3` tăng **`+0.2025` SSIM**, giảm **`-38%` FAD**, giảm **`-0.1133` KL×1000**, và giữ `All PQ = 7.5737`.
3. **H4 (`V5-BlindRoute-Iter1`) thiết lập điểm Pareto trung thực phổ:** đạt `All KL = 0.9520` (tốt nhất V5), `All SSIM = 0.8174`, `Non-Reverb KL = 0.6928`, `Clip FAD = 0.1185` (tốt nhất toàn bảng) và `15/15` guard PASS; được giữ làm biến thể ablation song hành cùng `v3`.

### 3.2. Giới hạn trung thực & việc cần lập kế hoạch tiếp theo
- **Chưa chạy kiểm chứng cuối trên `Locked Confirm` (`280` nguồn = `1,960` clips):** Mọi số liệu `V5` hiện tại mới trên `Dev 280` (`40` nguồn).
- **Nguồn gốc tập train (`400/80` cắt từ Test split gốc của `test_manifest.jsonl`):** An toàn tuyệt đối về *source-disjoint* và *held-out* đối với `SonicMaster A0`, nhưng nếu cần báo cáo trực tiếp trên *full official SonicMaster Test Set*, cần quy trình bổ sung train từ Official `val_manifest.csv` (`500` nguồn).
- **Chưa thực hiện kiểm chứng nghe chủ quan (Listening Study)** và **chưa kiểm chứng bài dài (full-song)** cho `V5`.

### 3.3. Tóm tắt Tính Mới & Tài liệu Tham khảo
- **3 đóng góp khoa học chính:** (1) Chẩn đoán & khắc phục hiện tượng *Phase-Penalty Collapse* trong hybrid restoration không dùng SQA/PQ loss; (2) Cơ chế *Two-Scale Counterfactual Modulation Utility* 100% không nhãn degradation & Nyquist-safe; (3) Kiến trúc `Decoupled Routing + Local Utility-Weighted Complex Loss` (`2.05M` params) mở rộng Pareto giữa trung thực sóng (`SSIM/KL/15 guards`) và chất lượng tạo sinh (`PQ/FAD`), kèm phân tích *Iterative Rendered-Action Counterfactuals*.
- **Tài liệu tham chiếu chính:**
  - *SonicMaster* (Melechovsky et al., ICML 2026, [arXiv:2508.03448](https://arxiv.org/abs/2508.03448))
  - *Tongyi Universal Speech Enhancement* (ICASSP 2026 URGENT, [arXiv:2601.19113](https://arxiv.org/abs/2601.19113))
  - *Comparing the Information Conveyed by Envelope Modulation for Speech Intelligibility, Speech Quality, and Music Quality* (2015, [PMC4627935](https://pmc.ncbi.nlm.nih.gov/articles/PMC4627935/))
  - *On the Compensation Between Magnitude and Phase in Speech Separation* (MERL / 2021, [arXiv:2108.05470](https://arxiv.org/abs/2108.05470))
  - *MP-SENet* (Neural Networks 2025, [arXiv:2308.08926](https://arxiv.org/abs/2308.08926)) & *An Explicit Consistency-Preserving Loss Function* (2024, [arXiv:2409.16282](https://arxiv.org/abs/2409.16282))

---

## Phần 4 — Chỉ Mục Mã Nguồn & Bằng Chứng Kiểm Toán

- **Mã nguồn lõi & script huấn luyện / kiểm toán:**
  - [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py), [test_v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/tests/test_v5_core.py) (`7/7 PASSED`)
  - [v5_kaggle_train_stage1_u.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_stage1_u.py), [v5_kaggle_train_ctf.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_ctf.py), [v5_kaggle_train_blind_route.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_blind_route.py), [v5_kaggle_train_iter1_u.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_iter1_u.py)
  - [v5_infer_ctf_dev_gpu.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_infer_ctf_dev_gpu.py), [v5_infer_blind_route_dev_gpu.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_infer_blind_route_dev_gpu.py), [v5_pilot_val_mismatch_audit.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_pilot_val_mismatch_audit.py)
- **Checkpoints & Dev 280 summaries:**
  - `V5-Stage1-U`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/summary.json)
  - `V5-Base-CTF`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_base_ctf/summary.json)
  - `V5-BlindRoute v1`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route/summary.json)
  - `V5-BlindRoute v2`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route_v2/summary.json)
  - **`V5-BlindRoute v3`:** [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/summary.json), [infer_meta.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/infer_meta.json), [best.pt](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt)
  - `Pilot Val 560 Audit`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_pilot_val_mismatch_audit/summary.json)
  - `V5-Iter1-U`: [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_iter1_u/out/v5_iter1_u/summary.json)
  - **`V5-BlindRoute Iter1`:** [summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route_iter1/summary.json), [infer_meta.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/matched_dev_v5_blind_route_iter1/infer_meta.json), [best.pt](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_blind_route_iter1/out/v5_blind_route_iter1/best.pt)

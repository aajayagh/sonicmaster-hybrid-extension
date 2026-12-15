# Báo Cáo Tiến Độ & Kỹ Thuật Hybrid-V5

**Đề tài** — Degradation-Label-Free Fusion/Routing over a Frozen Prompt-Conditioned Teacher. Nhánh V5 học từ các cặp audio suy giảm và sạch. SonicMaster (A0) đóng băng và nhận prompt suy hao gốc khi sinh tín hiệu teacher ở phép so chuẩn.

---

## 1. Bài Báo Nền ICASSP 2026 (Tongyi AI Lab) & Bài Học Rút Ra

Công trình gần nhất với hướng đi hiện tại của nhóm là bài báo của **Tongyi AI Lab (Alibaba Group)** tại **ICASSP 2026 URGENT Challenge** (*A Hybrid Discriminative and Generative System for Universal Speech Enhancement*, [arXiv:2601.19113](https://arxiv.org/abs/2601.19113)).

- **Tongyi đã làm gì?**
  Họ chạy song song hai nhánh trên giọng nói suy hao: một nhánh lọc phân biệt (`TF-GridNet`, giữ độ trung thực sóng) và một nhánh tạo sinh (tái tạo chi tiết bị mất), sau đó dùng một mạng nhẹ trên miền Thời gian–Tần số để học mặt nạ trộn trực tiếp $M_{\mathrm{fuse}}$:
  $$\hat{Y} = M_{\mathrm{fuse}} \odot Y_{\mathrm{disc}} + (1 - M_{\mathrm{fuse}}) \odot Y_{\mathrm{gen}}, \qquad L_{\mathrm{fusion}} = L_{\mathrm{MRSTFT}} + 0.5\,L_{\mathrm{L1}} + L_{\mathrm{SQA}}$$
  Trong đó, $L_{\mathrm{SQA}}$ sử dụng tới **5 mô hình đánh giá chất lượng giọng nói** (MOS, DNSMOS, ScoreQ, UTMOS, NISQA) để giám sát mặt nạ trộn.

- **Nhóm đã học được gì và phải thay đổi gì khi áp dụng sang Music Restoration?**
  1. **Điểm kế thừa:** Cách tiếp cận dùng một mạng gọn nhẹ trên miền Thời gian–Tần số nhìn cả hai đầu ra để quyết định tỷ lệ trộn cục bộ theo từng vùng tần số và thời điểm.
  2. **Rào cản khi đưa vào bài toán của nhóm:** Trong benchmark *SonicMaster*, điểm cảm nhận **Audiobox PQ** chính là thước đo chấm thi ở tập Test. Để giữ chuẩn khoa học và tránh hiện tượng học tủ theo metric (*Goodhart's Law* — tối ưu metric khiến điểm số cao giả tạo nhưng tai nghe thực tế lại kém), nhóm **tuyệt đối không đưa `PQ` hay bất kỳ mô hình thẩm mỹ (`SQA`) nào vào hàm mất mát khi train**.
  3. **Đối chứng trên nhạc.** Với loss tái tạo của Base-CTF, cổng biên độ trung bình trên reverb là 0,0697. B1 và các phép oracle đo ảnh hưởng của quyết định định tuyến sau khi render.

---

## 2. Bối Cảnh Bài Toán & 3 Giả Thuyết Khoa Học (`H1`–`H3`)

### 2.1. Hai chuyên gia đối lập nhau trong phục hồi nhạc (`44.1 kHz` Stereo)

![Bức tranh tổng thể Hybrid-V5](../../../docs/v5_book/figures/fig01_big_picture.svg)

1. **Nhánh lọc phân biệt $P$ (Discriminative STFT Filter):**
   Xử lý trực tiếp trên lưới tần số–thời gian tuyến tính (`1,95M` tham số), bảo toàn pha và cấu trúc sóng gốc (`SSIM ~ 0.82–0.83`), khắc phục chính xác các suy hao tuyến tính (EQ sáng/tối/ù, âm lượng, độ rộng stereo). Tuy nhiên, đối với các suy hao phi tuyến gây mất thông tin như **vang phòng dài (`reverb`)** hoặc **vỡ đỉnh nặng (`clipping`)**, $P$ không thể tự tái tạo lại phần tín hiệu đã mất.
2. **Mô hình tạo sinh $S$ (*SonicMaster* — Flow Matching + VAE):**
   Sử dụng mạng *Flow Matching* chạy trong không gian ẩn của VAE (`stable-audio-open-1.0`) để tổng hợp lại tín hiệu sạch, khử vang hiệu quả và đạt chất lượng cảm nhận cao (`All PQ = 7.6452`). Tuy nhiên, do đi qua nút thắt nén mất thông tin của VAE (`Input SSIM 0.777` $\rightarrow$ riêng `VAE Roundtrip` đã tụt xuống `0.546`, *SonicMaster* hồi lại lên `~0.609`), cấu trúc phổ bị suy giảm và **bị trôi pha vi mô**, đồng thời có thể làm sai lệch màu âm (`bright`) hoặc độ rộng stereo nếu áp dụng lên vùng nhạc vốn sạch.

### 2.2. Ba giả thuyết dẫn đường (`H1`–`H3`)

- **H1.** Đo cổng và chất lượng của Base-CTF trên reverb dưới cấu hình loss đã chọn. Tác động riêng của việc bổ sung giám sát PQ cần một đối chứng cùng kiến trúc.
- **H2.** Kiểm tra mức độ điểm radar từ input và A0 dự báo được lợi ích của việc tăng teacher sau khi render. B1 đo lợi ích theo modulation và log-magnitude.
- **H3 (Định tuyến tách 3 ngả + Vùng chết + Nới lỏng mất mát cục bộ):** Dùng bản đồ lợi ích từ Stage 1 (sau khi cắt qua vùng chết hiệu chỉnh theo phân vị không nhãn) để điều khiển tách riêng Biên độ, Pha đơn vị và Residual, đồng thời giảm phạt phức cục bộ tại đúng nơi $S$ hữu ích, sẽ giúp khử vang/vỡ đỉnh mạnh mẽ mà vẫn giữ nguyên `0/15` vi phạm an toàn ở các bài tuyến tính.

---

## 3. Kiến Trúc `Hybrid-V5` (`V5-BlindRoute-v3`)

### 3.1. Tiền xử lý tín hiệu: Chuyển đổi sang miền Thời gian–Tần số `Z`

![4 bước biến âm thanh thành ma trận số phức](../../../docs/v5_book/figures/fig02_dsp_basics.svg)

1. **Đổi sang Mid / Side:** Tách kênh Trái/Phải thành kênh Giữa $M = (L+R)/\sqrt{2}$ (năng lượng trung tâm: giọng hát, bass) và kênh Hai bên $S_{\mathrm{side}} = (L-R)/\sqrt{2}$ (độ rộng stereo, thành phần vang không gian).
2. **Biến đổi STFT (`n_fft=2048, hop=512`) thành tensor phức `Z` (`(B, 2, 1025, T)`):**
   Biểu diễn tín hiệu trên lưới 2 chiều gồm `1.025` vạch tần số (*bins*, độ phân giải `~21,5 Hz`/bin từ `0` đến `22.050 Hz`) và `T` khung thời gian (bước trượt `11,6 ms`/khung).
3. **Tách Biên độ và Pha trong từng ô `(f, t)`:** Mỗi phần tử là một số phức $Z = a + bi$: **Biên độ $|Z|$** biểu diễn cường độ năng lượng ($\ge 0$), còn **vector Pha đơn vị $u = Z/|Z|$** biểu diễn hướng pha trên vòng tròn đơn vị, quyết định tính đồng bộ vi mô của dạng sóng.
   - *Lưu ý kỹ thuật:* Khác với `VAE Encoder ↔ Decoder` (nén mất thông tin), **`STFT ↔ iSTFT` trong nhánh $P$ là phép biến đổi tuyến tính khả nghịch không mất thông tin** (`SSIM ≈ 1.0`).

### 3.2. Giai đoạn 1 — Radar Mù `StandaloneBlindUtilityNet` (`92.473` tham số)

![Chiếc Radar Mù Stage 1](../../../docs/v5_book/figures/fig04_stage1_radar.svg)

Thay vì đọc trạng thái ẩn `h` của mạng chính $P$ hay học phân loại nhãn `"reverb"`, Stage 1 hoạt động độc lập hoàn toàn (`Standalone`) và mù nhãn (`Blind`):

- **Ý nghĩa "Đích học Phản thực tế" (chỉ dùng lúc train Stage 1):**
  Ta đo độ sai lệch đường bao độ to–nhỏ (envelope) tới bản sạch $c$ ở 2 thang thời gian đều thỏa chuẩn Nyquist: `high_mod` (`10–80 Hz` trên `0,5s` — nhạy với tiếng gõ & vỡ đỉnh) và `low_mod_2s` (`0,5–10 Hz` trên `2,0s` — nhạy với đuôi vang dài). Gọi khoảng cách tới bản sạch của đầu vào $x$ là $d_P$ và của *SonicMaster* là $d_S$:
  $$s_{\mathrm{rel}} = \frac{d_P - d_S}{d_P + d_S + 10^{-8}} \in [-1, +1], \qquad u^* = \sigma\!\left(\frac{s_{\mathrm{rel}}}{0.08}\right) \in (0, 1)$$
  Chia `0.08` giúp phóng đại độ nhạy để Radar quyết đoán về `1` khi $S$ tốt hơn $P$ (như Reverb), và về `0` khi $P$ tốt hơn $S$ (như EQ nhẹ).
- **28 đặc trưng mù đầu vào:** Khi không có bản sạch $c$, Radar chỉ nhìn cặp `(x, s)` qua `28` chỉ số âm học kinh điển (phổ điều chế 2 thang, crest factor, chỉ báo cắt đỉnh phẳng `flat2_cue`, độ lệch pha, độ phẳng phổ, spectral flux, tỷ số Mid/Side, và thống kê 24 dải).
- **Mạng 4 trạm gọn nhẹ:** `LayerNorm(28) → Linear(28→64) → 2× Dilated Conv1d (d=1, d=2)` (mở tầm nhìn `t-3..t+3` = `3,5 giây` theo hình chuông gối đầu) `→ Band-Mix Linear(256→256)` (cho 4 dải trao đổi chéo) `→ Linear(64→1) → Sigmoid` xuất bản đồ `u_wb`, sau đó **đóng băng vĩnh viễn**.

### 3.3. Giai đoạn 2 — Nhánh $P$, Vùng Chết `[0.25, 0.57]` & Định Tuyến Tách 3 Ngả

![Kiến trúc toàn bộ V5BlindRouteNet](../../../docs/v5_book/figures/fig05_v5_architecture.svg)

1. **Luồng trên (Nhánh $P$, `1.953.094` tham số trainable):**
   - `PsychoacousticBandEncoder`: Nhận STFT đã nén lũy thừa `|Z|^0.3` (để nhìn rõ chi tiết nhỏ) và `raw_stats` (giữ lại thông tin độ to gốc), chia `1.025` bin thành **`24` dải tâm âm học**.
   - `4 × DualAxisBlock`: Mỗi block giữ nguyên kích thước `(B, T, 24, 64)` và xoay qua 2 trục: **Cross-Band Self-Attention (4 heads)** (24 dải tự tính trọng số chú ý $Q \cdot K^T$ tùy theo từng bài) và **Temporal BiGRU** (đọc 2 chiều xuôi–ngược dọc thời gian), kèm `FFN + Residual`.
   - `MF7 Decoder`: Tạo bộ lọc phức `2×2` đa khung (`F_w`), cổng nền nhỏ `g_ms`, và phần bù cộng thêm `r_ms` (giúp vá những khe hở chi tiết mà bộ lọc nhân `F_w` không tự sinh ra được).
2. **Luồng dưới (Vùng chết Deadzone hiệu chỉnh không nhãn):**
   Đầu ra Radar `u_wb` được làm mượt lên lưới STFT thành `u_loc`, rồi đi qua vùng chết:
   $$u_{\mathrm{eff}}(t, f) = \operatorname{clip}\!\left(\frac{u_{\mathrm{loc}}(t, f) - 0.25}{0.57 - 0.25},\; 0.0,\; 1.0\right)$$
   Công thức này mô tả bản Pilot với hai ngưỡng gần các phân vị đo trên Pilot Val. Với [checkpoint clean dùng cho V37](../../../artifacts/10_extension/v5/post_c3b/r05/candidate.json), hai ngưỡng là 0,255760 và 0,564628 khi làm tròn đến sáu chữ số thập phân. M0 dùng đúng giá trị lưu trong checkpoint và đặt γ=1 khi suy luận.
3. **Định tuyến Tách 3 Ngả (`Decoupled Routing`) & Trần Biên Độ `γ(f)`:**

   ![Định tuyến tách 3 ngả](../../../docs/v5_book/figures/fig08_decoupled_routing.svg)

   - **Ngả 1 — Biên độ:** $g_{m,\mathrm{eff}} = g_{\mathrm{ms}} + u_{\mathrm{eff}} \cdot \gamma(f) \cdot (1 - g_{\mathrm{ms}})$ và $|Z|_{\mathrm{fused}} = (1 - g_{m,\mathrm{eff}})|F_w| + g_{m,\mathrm{eff}}|Z_S|$. Vì biên độ luôn dương nên **không bao giờ triệt tiêu**. Trần $\gamma(f)$ học được bằng 0,191 và 0,205 ở hai dải cao nhất. Khi đặt $\gamma=1$ trên Dev 280, guard bright vẫn đạt (−0,0174).
   - **Ngả 2 — Pha đơn vị:** Trộn vector hướng $u_{\mathrm{mix}} = (1 - u_{\mathrm{eff}}) u_P + u_{\mathrm{eff}} u_S$ rồi kéo dài lại đúng bán kính `1.0` ($\hat{u} = u_{\mathrm{mix}} / \sqrt{|u_{\mathrm{mix}}|^2 + 10^{-6}}$).
   - **Ngả 3 — Thu hồi Residual:** $\hat{Z} = |Z|_{\mathrm{fused}} \cdot \hat{u} + 0.5\,(1 - u_{\mathrm{eff}})\,r_{\mathrm{ms}}$. Khi $S$ chiếm ưu thế ($u_{\mathrm{eff}} \to 1$), `r_ms` được tắt dần (`1 - u_eff → 0`) để không cộng ngược sai lệch pha từ $Z_x$ lên vùng tín hiệu đã được $S$ khôi phục. Cuối cùng `iSTFT` + `ms_to_lr` + cân bằng RMS mù `rms_s / rms_y` tái tạo lại sóng `44.1 kHz`.
4. **Hàm mất mát Stage 2 (0 nhãn, 0 PQ):**
   Giữ `100%` các loss biên độ không nhạy pha (`MultiResSTFT 1.0`, `MelKL 0.25`, `ModSpec 0.25`, `MultiBandSpectralRatio 0.40`, `Stereo M/S 0.75` từ epoch 6), kết hợp **`LocalUtilityComplexLoss` ($\eta = 0.8$)**:
   $$\mathcal{L}_{\mathrm{comp}}^{\mathrm{local}} = \operatorname{mean}\!\Big(\operatorname{clip}(1.0 - 0.8\,u_{\mathrm{eff}}(t,f),\,0,\,1)\cdot|\mathcal{C}(\hat{Z}) - \mathcal{C}(Z_c)|\Big)$$
   Tại ô vang ($u_{\mathrm{eff}}=1$), phạt phức giảm $80\%$ còn $0.2$ để $S$ tự do sửa vang; đồng thời `u_eff` được `detach` hoàn toàn khỏi gradient để không thể gian lận.

---

## 4. Kết Quả Thực Nghiệm & Kiểm Chứng

### 4.1. Kết quả Stage 1 (`Pilot Val`, `560` clips từ `80` nguồn)

| Mô hình Radar | Params | Val wBCE $\downarrow$ | Val wMAE $\downarrow$ | Cell Spearman $\uparrow$ | AUROC Reverb $\uparrow$ | AUROC Miss $\uparrow$ | AUROC SevClip $\uparrow$ | FPR Tuyến tính / Nén $\downarrow$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `v5_global_u` (1 số cả clip) | `3.825` | `0.4964` | `0.2251` | `0.6153` | `0.9463` | `0.9019` | `0.9335` | `1.01% / 1.37%` |
| **`v5_standalone_u` (Cục bộ T-F)** | **`92.473`** | **`0.4261`** | **`0.1732`** | **`0.7808`** | **`0.9788`** | **`0.9274`** | **`0.9368`** | **`0.0% / 0.0%`** |

- Dù **0 nhãn suy hao và 0 PQ**, `v5_standalone_u` đạt `AUROC Reverb = 0.9788`, tương quan xếp hạng `0.7808` với oracle phản thực tế và **`0.0%` báo nhầm** trên các bài tuyến tính.

### 4.2. So sánh tổng thể & phân rã trên `Dev 280` (`40` nguồn held-out, `280` clips `30s`)

![Tiến hóa và đường biên Pareto trên Dev 280](../../../docs/v5_book/figures/fig11_evolution_dev280.svg)

| Hệ thống | Nhãn / PQ | All SSIM $\uparrow$ | All KL$\times 1000$ $\downarrow$ | All PQ $\uparrow$ | All FAD $\downarrow$ | Single PQ $\uparrow$ | Mult PQ $\uparrow$ | Vi phạm Guard (`15`) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| *SonicMaster* (Teacher) | Teacher | `0.6064` | `1.1064` | **`7.6452`** | `0.1674` | `7.6906` | **`7.5847`** | — |
| `V4-8 A1` *(mốc tham chiếu)* | Reverb label | `0.8220` | **`0.9041`** | `7.5820` | `0.1040` | **`7.6969`** | `7.4288` | `0/15` (`[]`) |
| `V5-Base-CTF` (kiểu Tongyi PQ-free) | 0 label, 0 PQ | **`0.8304`** | `1.0802` | `7.2657` | `0.1502` | `7.5144` | `6.9340` | `3/15` (`bright, stereo, volume`) |
| `V5-BlindRoute v1` | 0 label, 0 PQ | `0.8247` | `0.9666` | `7.5020` | `0.1118` | `7.6329` | `7.3274` | `1/15` (`stereo = 0.1249`) |
| `V5-BlindRoute v2` | 0 label, 0 PQ | `0.8224` | `0.9856` | `7.5067` | `0.1088` | `7.6347` | `7.3360` | `1/15` (`bright = 0.0069`) |
| **`V5-BlindRoute-v3` (Chốt)** | **0 label, 0 PQ** | `0.8089` | `0.9932` | **`7.5737`** | **`0.1037`** | **`7.6695`** | **`7.4460`** | **`0/15` (PASS 100%)** |

**Bảng phân rã chi tiết theo nhóm `Reverb (N=106)`, `Non-Reverb (N=174)` và `Clip (N=48)`:**

| Hệ thống | Rev SSIM $\uparrow$ | Rev KL $\downarrow$ | Rev PQ $\uparrow$ | Rev FAD $\downarrow$ | Rev MSD $\downarrow$ | NR SSIM $\uparrow$ | NR KL $\downarrow$ | NR PQ $\uparrow$ | Clip KL $\downarrow$ | Clip PQ $\uparrow$ | Clip FAD $\downarrow$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *SonicMaster* | `0.5678` | `1.4762` | **`7.5946`** | **`0.2029`** | `0.3853` | `0.6299` | `0.8812` | `7.6761` | `0.8700` | **`7.5831`** | `0.2017` |
| `V4-8 A1` *(có nhãn)* | `0.6567` | **`1.3431`** | `7.4006` | `0.2548` | `0.3805` | **`0.9227`** | **`0.6367`** | **`7.6925`** | **`0.7911`** | `7.4941` | **`0.1187`** |
| `V5-Base-CTF` | **`0.6845`** | `1.5767` | `6.7586` | `0.3481` | `0.4004` | `0.9192` | `0.7778` | `7.5746` | `0.9850` | `7.0941` | `0.1577` |
| `V5-BlindRoute v1` | `0.6750` | `1.4252` | `7.2528` | `0.2649` | `0.3831` | `0.9159` | `0.6872` | `7.6537` | `0.8456` | `7.3716` | `0.1249` |
| `V5-BlindRoute v2` | `0.6689` | `1.4142` | `7.2746` | `0.2550` | `0.3848` | `0.9159` | `0.7246` | `7.6481` | `0.8508` | `7.3717` | `0.1221` |
| **`V5-BlindRoute-v3`** | `0.6514` | `1.4075` | **`7.4051`** | **`0.2355`** | **`0.3791`** | `0.9048` | `0.7408` | **`7.6764`** | `0.8037` | `7.4856` | `0.1225` |

### 4.3. Kiểm chứng trực quan bản đồ điều phối trên 2 mẫu thực tế từ `Dev 280`

![Bản đồ u_eff và gm_eff của V5-BlindRoute-v3 trên 2 đoạn nhạc thật](../../../docs/v5_book/figures/fig10_real_clips_v3.svg)

Khi chạy trực tiếp checkpoint `v5_blind_route_v3/best.pt` trên **cùng 1 đoạn nhạc gốc `1144328` (giây `10.0–18.0`)** ở 2 dạng suy hao khác nhau:
- **`1144328_deg4` (*Reverb thật `real`*):** `u_eff_mean = 0.4473`, `gm_eff_mean = 0.4569` — Radar mở đường mạnh ở vùng trầm–trung để khử vang, trong khi 2 dải trên cùng tự hạ trần `0.191 / 0.205` trong checkpoint đã khóa. B2 kiểm tra tác động của trần trên Dev 280.
- **`1144328_deg1` (*EQ `boom`*):** `u_eff_mean = 0.0076` (thấp hơn **~58 lần**), `gm_eff_mean = 0.0304` — Radar đóng chặt cổng, giữ trọn tay nghề của $P$ để sửa EQ tuyến tính sạch sẽ.

---

## 5. Kết quả trước C3b trên Pilot và Dev

Trên 22 clip Dev mang nhãn volume, W1 đưa chênh lệch chuẩn hóa của Base-CTF từ +0,1544 xuống +0,0042 sau cân RMS (ngưỡng +0,05). [Đối chứng W1](../../../artifacts/10_extension/v5/plan_followup/w1_dev.json)

Trên Dev 280, Base-CTF đạt Reverb PQ 6,7586 và v3 đạt 7,4051. Cả hai cùng dùng loss tái tạo. Để xác định tác động riêng của giám sát PQ cần thêm đối chứng giữ cùng kiến trúc. Trong B1, trên 214 clip Pilot Val có reverb, tương quan Spearman của radar với lợi ích sau render là 0,569 theo modulation và 0,404 theo log-magnitude. Ở cấp ô, tương quan modulation là 0,284. Hành động tăng teacher thắng theo log-magnitude trên 27,6% clip. [B1](../../../artifacts/10_extension/v5/v3_action_audit/extended/action_benefit.json)

Trên Dev, Iter1 đạt SSIM 0,8174, KL×1000 0,9520, FAD 0,1056 và PQ 7,5372. Trong B2, γ=1 tăng Reverb PQ thêm 0,0612 và giữ 15/15 guard. Hai oracle modulation E1/E2 và cách tách ba cổng E3 đều có All PQ thấp hơn E0. E4 kết hợp oracle với γ=1. Ở E5, chỉ 0,55% ô có độ lớn hỗn hợp pha dưới 0,2. [Bảng B2 và E1–E5](../../../artifacts/10_extension/v5/oracle_b2_dev280/results_table.md)

Theo báo cáo cũ trên Locked Confirm (280 nguồn, 1.960 clip), v3 đã khóa đạt SSIM 0,8133, KL×1000 0,8075, FAD-CLAP 0,0502 và Audiobox PQ 7,6434. Có 14/15 guard đạt. Guard clip vượt ngưỡng. Trong W4 trên Dev, khi cả A0 và V5 dùng một prompt chung, ΔPQ của v3 so với A0 là −0,09457, CI 95% [−0,14375, −0,05029], với hai guard dark và vocal vượt ngưỡng. [Confirm](../../../artifacts/10_extension/v5/confirm_1960/summary.json) · [W4](../../../docs/v36/HANDOFF_FOR_THAO_ANH.md)

Trên 117 clip Confirm mang nhãn volume, W1 đưa chênh lệch chuẩn hóa của Base-CTF từ +0,07425 xuống −0,00113. Trong W2, Δ FAD v3 − A0 tính trực tiếp là −0,03525. Ước lượng jackknife đã hiệu chỉnh độ chệch là −0,02637 với CI 95% [−0,03116, −0,02158]. [Đối chứng RMS và bất định của FAD](../../../docs/v5_plan/REPORT.md)

### Chi phí suy luận

Trên Tesla T4, nhóm chạy một clip làm nóng rồi đo riêng mỗi hệ thống trên cùng ba clip Dev dài 29,95 giây, batch size 1. RTF bằng thời gian thực thi chia cho thời lượng audio. VRAM là đỉnh cấp phát của PyTorch trong ba lượt đo. V5 chạy riêng nhận A0 đã lưu. Phép đo A0+V5 bao gồm cả hai bước và chuyển đổi PCM giữa chúng.

| Hệ thống | Số tham số | VRAM cấp phát cực đại (GiB) | RTF | Giây/clip |
|---|---:|---:|---:|---:|
| A0 | 1,019,099,842 | 7.628 | 0.1733 | 5.191 |
| V5 | 2,045,567 | 0.694 | 0.0676 | 2.023 |
| A0+V5 | 1,021,145,409 | 7.604 | 0.2565 | 7.682 |

[Số đo từng clip](../../../artifacts/10_extension/v5/plan_followup/cost.json)

Các đối chứng B3, B4 và B5 dùng Pilot/Dev. Kết quả train sạch và các điều kiện mở test được cập nhật dưới đây. [Báo cáo W1, W2, W5 và chi phí](../../../docs/v5_plan/REPORT.md)

## 6. C3b và các đối chứng bổ sung

Vòng V37 dùng Val để phát triển phương pháp. Nhóm giữ [M0-PCM24](../../../artifacts/10_extension/v5/post_c3b/r05/candidate.json) làm ứng viên nghiên cứu và [đóng C4](../NO_C4_REPORT.md) vì Val trượt clip và bright, còn tập độc lập trượt PQ và punch. Các kết quả Locked Confirm phía trên thuộc v3 trước C3b. V37 không mở lại tập đó. [Điểm C3b](../../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json) trên 80 nguồn và 560 clip dùng A0 PCM16 đã phát hành.

| Cấu hình | PQ | SSIM | KL×1000 | FAD | Kiểm tra trượt |
|---|---:|---:|---:|---:|---|
| A0 | 7,64685 | 0,59811 | 0,84368 | 0,13276 | Mốc |
| Base-CTF | 7,19768 | 0,81972 | 0,88567 | 0,13213 | Mốc |
| Fixed | 7,59148 | 0,78875 | 0,76853 | 0,07950 | clip |
| Learned | 7,55945 | 0,80700 | 0,76759 | 0,09392 | clip và bright |
| Learned với γ=1 (M0) | 7,60109 | 0,78908 | 0,75480 | 0,07913 | clip và bright |

[ΔPQ tính lại](../../../artifacts/10_extension/v5/post_c3b/r05/baseline.json) của M0 so A0 là −0,04576, CI95 [−0,08143, −0,01633]. Ước lượng điểm đạt biên −0,05. Khoảng tin cậy vẫn bao gồm mức giảm vượt biên. Giữ tất cả nguồn trong phân tích chính.

| Phép thử | Quan sát | Kết luận giới hạn |
|---|---|---|
| [C3c.3](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json) | Độ sâu bit ảnh hưởng mạnh đến chỉ số clip. | Hai guard của PCM24 vẫn vượt 0,05. |
| [C3d.3](../../../artifacts/10_extension/v5/post_c3b/r04/c3d/decision.json) | O1 giảm 0,70%, O2 thêm 0,48% MR-STFT | Cả hai dưới ngưỡng sàng lọc 5%. |
| [C3d.4](../../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json) | Dịch gate làm giảm PQ, thay bằng trung bình giảm cả MR-STFT và PQ. | Chỉ kết luận cho gate đã can thiệp. |
| [B6, Dev 40 nguồn/280 clip](../../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json) | ΔPQ v3 − Uniform +0,00393 [−0,00029, 0,00933]. v3 − CTF Local +0,35285 [0,29131, 0,43957]. | Chưa xác định ưu thế vị trí loss qua PQ. Cơ chế ghép có đánh đổi SSIM. |

### Tái lập PCM16 trước khi đánh giá PCM24

Trên 80 nguồn và 560 clip, cả bốn cấu hình đều tái lập đúng PQ từng clip. Sai lệch tuyệt đối lớn nhất trong 60 guard là 4,44 × 10⁻¹⁶. Kiểm tra này xác nhận đường suy luận và bộ chấm PCM16. Quyết định lựa chọn cần điểm PCM24 riêng. [Learned và M0](../../../artifacts/10_extension/v5/post_c3b/r05/parity0.json) · [Base-CTF và fixed](../../../artifacts/10_extension/v5/post_c3b/r05/parity1.json)

### Dự báo rủi ro trên 5 fold theo nguồn

Trên 2.940 đoạn 5 giây từ 420 nguồn, R1 dùng 28 đặc trưng radar cho loss thấp hơn R0 khi cả hai giữ V5 trên 80% số đoạn. Chênh lệch chưa đạt ngưỡng cải thiện 5%. Nhóm kiểm lại các quyết định trên toàn đoạn Val trong phép so M3.

| Tín hiệu | AUROC | AUPRC | MR-STFT | Chênh lệch với R0 và CI95 |
|---|---:|---:|---:|---|
| R0, utility | 0,8224 | 0,4765 | 1,04592 | Mốc |
| R1, đặc trưng radar | 0,9058 | 0,5770 | 1,03853 | −0,00739 [−0,01345, −0,00329] |
| R2, chênh lệch P và S | 0,6687 | 0,2136 | 1,06833 | +0,02241 [0,01792, 0,02731] |

[Phân loại](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) · [MR-STFT theo tỷ lệ giữ V5](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv)

[R1 tìm lại 20,41%](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) số crop thuộc nhóm 5% có thiệt hại lớn nhất khi xét cùng số dự báo rủi ro cao. R0 tìm lại 6,12% và R2 tìm lại 21,09%. [Tại mức giữ V5 trên 80% số crop](../../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk_coverage.csv), R2 làm tăng MR-STFT so với R0. Nhóm dùng mức chênh lệch loss tại cùng tỷ lệ giữ để quyết định bước tiếp theo.

### Định tuyến trên toàn đoạn Val

**M3 giảm thiệt hại ở các ca xấu, nhưng chưa cải thiện MR-STFT trung bình so với M2.** [M3](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_M3.json) dùng R1 để giữ V5 ở 404 clip có rủi ro dự báo thấp nhất trong 560 clip. M2 cũng giữ 404 clip theo ngưỡng utility. Xếp hạng trên toàn tập chỉ dùng cho chẩn đoán. Dùng [cùng quyết định](../../../artifacts/10_extension/v5/post_c3b/r05/m3route0/policy.json) cho hai định dạng, 80 nguồn, mỗi khoảng tin cậy ghép theo nguồn.

| M3 − M2 | ΔMR-STFT [CI95] | ΔPQ [CI95] | ΔFAD [CI95] |
|---|---|---|---|
| [PCM16](../../../artifacts/10_extension/v5/post_c3b/r05/m30/result.json) | +0,00256 [−0,00452, +0,00814] | +0,00677 [−0,00243, +0,01669] | +0,00320 [−0,00030, +0,01281] |
| [PCM24](../../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) | +0,00304 [−0,00380, +0,00924] | +0,00678 [−0,00242, +0,01669] | +0,00316 [−0,00035, +0,01281] |

Trên [PCM24](../../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json), M3 loại 95,88% tổng thiệt hại trên nhóm M0 thua A0 và giữ 94,80% lợi ích trên nhóm M0 thắng. Ở M2, hai tỷ lệ lần lượt là 54,41% và 96,37%. Mức giảm loss tương đối của M3 so M2 là −0,29% [−0,89%, +0,36%]. Guard clip đạt ở −0,00383, bright trượt ở +0,06355. So với A0, ΔPQ là −0,02565 [−0,05801, +0,00045]. [Quyết định](../../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json) giữ M0-PCM24. Lợi ích của R1 so R0 ở mức giữ 80% trên crop chưa lặp lại ổn định khi dùng toàn đoạn.

### Đối chứng codec

**Trừ sai khác của codec khỏi đầu ra A0 làm tăng MR-STFT trên Val.** Gọi X là tín hiệu suy hao, N là X sau mã hóa rồi giải mã không phục hồi và S là đầu ra A0 trước khi kẹp biên. Nhóm tính T = X + (S − N) trong miền float rồi so T và S sau cùng phép xuất PCM16. [Tám ca thử](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_parity.json) và [560 đoạn](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec.csv) đều tái lập A0 đến từng mẫu.

| Nhóm | Nguồn / clip | MR-STFT của A0 | MR-STFT của T | Tăng tương đối [CI95] |
|---|---:|---:|---:|---|
| Toàn Val | 80 / 560 | 1,37478 | 1,68791 | 22,78% [18,67%, 27,60%] |
| A0 có loss thấp hơn X | 79 / 292 | 1,39355 | 2,09012 | 49,99% [42,96%, 57,78%] |

[CI95 BCa theo nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) dùng 10.000 lượt ghép, seed 42. Bảng đổi dấu từ mức giảm trong tệp và đảo thứ tự hai đầu khoảng. Mọi lần bỏ riêng một nguồn đều giữ nguyên chiều tăng loss trên toàn Val. Trước xuất, 462 đoạn của T và 403 đoạn của S có đỉnh tuyệt đối vượt 1. Không thể tách tác động của kẹp biên khỏi tương tác với bộ giải mã bằng phép thử này. [Quyết định](../../../artifacts/10_extension/v5/post_c3b/r05/decision_v37.json) giữ nguyên A0 vì tiêu chí giảm MR-STFT 5% không đạt. Chưa đo PQ hoặc FAD cho T.

### Xác nhận độc lập trên MAESTRO

Tập xác nhận có 60 bản piano MAESTRO với 420 biến thể. Không có trường hợp vocal, trong khi Val có 39. Trung vị biến đổi mức RMS là +0,40 dB trên tập mới và −2,53 dB trên Val. Đáp ứng phòng thực lấy từ Detmold do không xác minh được danh sách OpenAIR gốc. Các khác biệt này giới hạn khả năng khái quát sang nhạc có giọng hát. [Phân bố suy hao](../../../artifacts/10_extension/v5/post_c3b/r05/external/source_stats.json) · [Nguồn IR](../../../artifacts/10_extension/v5/post_c3b/r05/external/ir_receipt.json) · [Kiểm tra trùng đoạn](../../../artifacts/10_extension/v5/post_c3b/r05/external/overlap.json)

**Ứng viên không đạt tiêu chí xác nhận.** [Trên 60 nguồn và 420 clip](../../../artifacts/10_extension/v5/post_c3b/r05/independent_systems.csv), mức giảm PQ vượt biên 0,05. M0 cải thiện SSIM và FAD so với A0 nhưng không qua guard punch.

| Hệ | PQ | SSIM | KL×1000 | FAD |
|---|---:|---:|---:|---:|
| Đầu vào | 6,90296 | 0,82743 | 2,07978 | 0,09035 |
| A0 | 7,52852 | 0,73741 | 1,04740 | 0,20283 |
| Base-CTF | 7,18237 | 0,86586 | 1,12664 | 0,09540 |
| M0-PCM24 | 7,33562 | 0,86605 | 0,99614 | 0,08265 |

[Hiệu M0 − A0 và CI95](../../../artifacts/10_extension/v5/post_c3b/r05/independent_contrasts.csv) là −0,19290 [−0,23107, −0,15984] cho PQ, +0,12864 [0,12002, 0,13781] cho SSIM và −0,12018 [−0,13521, −0,10116] cho FAD. ΔPQ là −0,27792 trên 174 clip có reverb và −0,13277 trên 246 clip còn lại. Mỗi lượt ghép cặp giữ nguyên các biến thể của từng nguồn và tính lại FAD từ embedding gộp.

Trong [14 guard đủ mẫu](../../../artifacts/10_extension/v5/post_c3b/r05/independent_guards.csv), M0 chỉ trượt punch. Trên 27 clip của 24 nguồn, punch là +0,19929 [0,09183, 0,33930]. [Bỏ từng nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json) không đưa punch xuống dưới 0,05. Các kết quả này và thất bại trước đó trên Val khiến [C4 tiếp tục đóng](../../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json). Nhóm giữ nguyên cấu hình cho các phép đo độ ổn định.

### Tác động của cách xuất lên hai guard

| C3c.3 | Clip [CI95] | Bright [CI95] |
|---|---:|---:|
| X1, sau cân RMS | 0,08373 [−0,07811, 0,09686] | 0,06357 [−0,02634, 0,16540] |
| X2, sau kẹp biên | 0,08409 [−0,07429, 0,09697] | 0,06282 [−0,02656, 0,16375] |
| X3, PCM24 | 0,08305 [−0,07429, 0,09582] | 0,06282 [−0,02656, 0,16375] |
| X4, PCM16 | 0,33070 [−0,07426, 0,37114] | 0,06282 [−0,02656, 0,16375] |

[Phép thử r04](../../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json) gồm 96 clip từ 63 nguồn ở guard clip và 30 clip từ 28 nguồn ở bright. Mốc X3 đi qua WAV. [Lần tái lập A1](../../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv) ghi FLAC PCM24 và cho clip +0,08409. Chưa tách riêng nguyên nhân chênh lệch nhỏ giữa hai lượt. Cả hai đều vượt ngưỡng 0,05.

### Phân rã đóng góp trên PCM16

[Phân rã Shapley trên 80 nguồn, 560 clip](../../../artifacts/10_extension/v5/post_c3b/r04/c3d/interaction_ci.json) dùng F000 làm mốc. Biên độ đóng góp nhiều nhất vào mức giảm MR-STFT. Pha cũng giảm MR-STFT nhưng làm tăng −PQ, tức PQ giảm. CI của residual chứa 0 ở cả hai thước đo. Nhóm giữ nguyên cách chọn đã đăng ký.

| Thành phần | MR-STFT [CI95] | −PQ [CI95] |
|---|---:|---:|
| Biên độ | −0,24535 [−0,26915, −0,21950] | −0,00183 [−0,01979, 0,01555] |
| Pha | −0,11387 [−0,12231, −0,10557] | 0,04823 [0,02989, 0,06848] |
| Residual | −0,00097 [−0,00362, 0,00259] | 0,00007 [−0,00011, 0,00031] |

### Thử chọn cục bộ bằng bản sạch

Trên [16 nguồn, 112 clip](../../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json), O3 giảm MR-STFT 0,03782% so với O2 [0,01290%, 0,10422%]. Chỉ [6 clip](../../../artifacts/10_extension/v5/post_c3b/r05/oracle0/region.csv) được giữ thay đổi. Lợi ích của cách tìm kiếm này chưa đạt ngưỡng sàng lọc 5%. Chênh lệch PQ và FAD đều có CI chứa 0. Không dùng bản sạch khi suy luận ứng viên.

### Phép so sánh tại cùng mức PQ

Để kiểm tra chuyển đường bao phổ, nhóm so sánh EnvA0 với M1 tăng mức dùng A0 bằng hệ số hằng. Nội suy SSIM chỉ trong khoảng PQ được đường Pareto của M1 bao phủ. Ở mỗi lượt lấy mẫu lại theo nguồn, nhóm dựng lại đường Pareto. Chỉ ghi nhận EnvA0 tốt hơn khi điểm quan sát nằm trong miền so sánh, có ít nhất 9.500 trong 10.000 lượt hợp lệ và cận dưới CI95 của hiệu SSIM lớn hơn 0. [Tiêu chí và tham số](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json)

Đối chứng M2 chuyển 156 trong 560 clip về A0 theo ngưỡng utility trung bình 0,5. Trên [80 nguồn, 560 clip](../../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json), M2 giữ 96,37% tổng lợi ích ở nhóm M0 thắng và loại 54,41% tổng thiệt hại ở nhóm M0 thua. MR-STFT trung bình vẫn tăng 0,00956 [0,00474, 0,01329] so M0. Cải thiện ở các ca xấu chưa đủ bù chi phí trên toàn tập. [Biên nhận từng quyết định](../../../artifacts/10_extension/v5/post_c3b/r05/export3/receipt.json)

[Đăng ký A1](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_A1.json), [EnvA0, M1 và blind](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json), [đa seed và xác nhận độc lập](../../../artifacts/10_extension/v5/post_c3b/r05/confirm_protocol.json). Các phép kiểm tiếp theo giữ nguyên ứng viên đã chọn trên Val.

### Kết quả A1 và quyết định xác nhận

**M0-PCM24 là ứng viên nghiên cứu duy nhất, chưa đủ điều kiện chạy C4.** Trên Val phát triển, cả ba cấu hình C3b đều trượt ít nhất một guard khi dùng PCM24. M0 có ΔPQ so A0 −0,04576 [−0,08143, −0,01634] và ΔSSIM +0,19097 [0,17747, 0,20438]. Mức giảm PQ trên riêng nhóm reverb là 0,11263 [0,07997, 0,15374]. [Bảng A1](../../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) · [Hiệu ghép cặp](../../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv)

| Hệ, 80 nguồn / 560 clip | PQ | SSIM | FAD | Clip | Bright |
|---|---:|---:|---:|---:|---:|
| A0 phát hành | 7,64685 | 0,59811 | 0,13276 | Mốc | Mốc |
| M0 PCM16 | 7,60109 | 0,78908 | 0,07913 | +0,33071 | +0,06282 |
| M0 PCM24 | 7,60109 | 0,78908 | 0,07887 | +0,08409 | +0,06282 |
| EnvA0 κ=0,5 | 7,60080 | 0,79044 | 0,07808 | +0,08203 | +0,03450 |
| EnvA0 κ=1 | 7,59701 | 0,79024 | 0,07837 | +0,07988 | +0,00684 |
| M1 r=0,25 | 7,61487 | 0,77253 | 0,09201 | 1,39123 | 0,01362 |
| M1 r=0,5 | 7,62415 | 0,70972 | 0,12474 | 1,00623 | 0,00607 |
| M1 r=0,75 | 7,64361 | 0,64597 | 0,14080 | 0,32543 | −0,01719 |
| M1 r=1 | 7,64758 | 0,59784 | 0,13274 | 0,00000 | 0,00000 |

[Bảng điểm](../../../artifacts/10_extension/v5/post_c3b/r05/val_systems.csv) · [Guard và độ nhạy](../../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv). Cả hai mức EnvA0 dương đưa bright xuống dưới 0,05 nhưng clip vẫn vượt. Cả hai nằm ngoài khoảng PQ của M1, chỉ 3.755 và 151 trong 10.000 lượt có thể nội suy theo thứ tự κ tăng dần. Không kết luận EnvA0 tốt hơn M1 tại cùng PQ. [Kết quả EnvA0 và M1](../../../artifacts/10_extension/v5/post_c3b/r05/env_result.json)

M0 PCM24 là mốc r=0 của M1. [Bảng so từng mức](../../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) cho thấy tăng r đưa PQ gần A0 hơn nhưng làm giảm SSIM. Tại r=0,5 và 0,75, punch cũng vượt ngưỡng. Tại r=1, các guard đều đạt, song SSIM không tăng đủ 0,12 so với A0.

![Đường M1 và các điểm EnvA0](../../../artifacts/10_extension/v5/post_c3b/r05/plot/pareto_detail.png)

Theo [quy tắc dự phòng](../CONFIG_CANDIDATE.md), dùng γ=1 ở suy luận, F111, κ=0 và seed 20261201. Phân tích bỏ từng nguồn chỉ đánh giá độ nhạy. [Báo cáo không mở C4](../NO_C4_REPORT.md) giữ đầy đủ mọi nguồn ở điểm chính.

### Ảnh hưởng của reverb đến PQ

Trên [214 clip có reverb từ 79 nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/val_contrasts.csv), M0 có ΔPQ so với A0 là −0,11263 [−0,15374, −0,07997]. Trên 346 clip còn lại từ 80 nguồn, ΔPQ là −0,00441 [−0,05296, +0,03390]. Một nguồn có thể xuất hiện ở cả hai nhóm.

| ΔPQ so M0 [CI95] | Có reverb | Không có reverb |
|---|---|---|
| EnvA0 κ=0,5 | +0,00501 [+0,00203, +0,00892] | −0,00358 [−0,00627, −0,00097] |
| EnvA0 κ=1 | +0,00705 [+0,00123, +0,01407] | −0,01096 [−0,01691, −0,00550] |

[So sánh ghép theo nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) cho thấy hai thay đổi trái dấu ở từng mức κ. Khoảng tin cậy của mỗi nhóm mô tả hiệu trong nhóm. Chưa kiểm định tương tác giữa nhóm và phương pháp. Nhãn reverb chỉ được dùng khi đánh giá.

### Mức dùng A0 và tổn thất phổ

Trên [80 nguồn, 560 clip](../../../artifacts/10_extension/v5/post_c3b/r05/m1tail0/m1_tail.json), cả bốn mức tăng đồng loạt vai trò A0 đều làm tăng MR-STFT so với M0. Với r=0,25, mức tăng là 8,21% [7,17%, 9,18%]. Phần lợi ích của M0 giữ lại trên nhóm thắng là 76,34% [75,33%, 77,28%]. Ở r=1, tín hiệu đầu ra khớp với A0 sau căn chỉnh đến sai số cực đại 7,75 × 10⁻⁷. Cần giữ A0 phát hành làm mốc riêng do khác căn chỉnh theo thời gian.

### Kiểm tra prompt chung và độ ổn định

[Phép kiểm prompt chung](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json) dùng câu “Restore and master this music track”. Khi cả hai hệ dùng prompt này, M0 thấp hơn A0 0,06198 PQ, vượt biên giảm 0,05 và có cận trên CI95 dưới 0. Khi chỉ đổi prompt cho M0, mức giảm là 0,01819.

| [Val 80 nguồn, 560 clip](../../../artifacts/10_extension/v5/post_c3b/r05/blind_contrasts.csv) | ΔPQ [CI95] | ΔSSIM [CI95] | Cảnh báo |
|---|---|---|---|
| M0 chung − A0 chung | −0,06198 [−0,09814, −0,03272] | +0,19259 [0,17895, 0,20602] | PQ và số guard trượt |
| M0 chung − M0 gốc | −0,01819 [−0,02859, −0,00889] | −0,00067 [−0,00272, 0,00107] | Không chạm ngưỡng |

Mỗi bộ [guard](../../../artifacts/10_extension/v5/post_c3b/r05/blind_guards.csv) dùng A0 với prompt tương ứng làm mốc. A0 so với chính nó không có vi phạm. M0 với prompt chung trượt clip (+0,25697) và dark (+0,05513). M0 với prompt gốc trượt clip và bright. Số vi phạm giữa hai phiên bản M0 bằng nhau. [Nhóm reverb](../../../artifacts/10_extension/v5/post_c3b/r05/blind_result.json) có ΔPQ M0 chung − A0 chung −0,12385 trên 214 clip, nhóm còn lại −0,02371 trên 346 clip. Không tinh chỉnh mô hình theo phép đo này.

### Độ ổn định qua ba seed

**Cả ba seed đều trượt clip và bright. Seed 20261202 còn trượt airy.** Cả ba lượt M0 dùng cùng 560 clip từ 80 nguồn Val, cùng radar, γ=1, F111, κ=0 và PCM24. Nhóm giữ seed gốc 20261201 theo [quy tắc đã đăng ký](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_seed_execution.json).

| 80 nguồn, 560 clip | PQ | SSIM | KL×1000 | FAD |
| --- | ---: | ---: | ---: | ---: |
| A0 | 7,64685 | 0,59811 | 0,84368 | 0,13276 |
| 20261201 | 7,60109 | 0,78908 | 0,75479 | 0,07887 |
| 20261202 | 7,59850 | 0,78989 | 0,75759 | 0,07832 |
| 20261203 | 7,59783 | 0,78856 | 0,76221 | 0,07897 |
| Trung bình ba seed | 7,59914 | 0,78918 | 0,75820 | 0,07872 |
| Độ lệch chuẩn mẫu | 0,00172 | 0,00067 | 0,00375 | 0,00035 |

[Trung bình và độ lệch chuẩn mẫu của ba lượt](../../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv). A0 chỉ là mốc. Mỗi FAD được tính trên embedding gộp của một lượt.

| Seed | ΔPQ so A0 [CI95] | Biên −0,05 | Guard trượt | Hard gate |
| --- | ---: | ---: | ---: | ---: |
| 20261201 | −0,04576 [−0,08143, −0,01634] | Đạt | bright, clip | Trượt |
| 20261202 | −0,04835 [−0,08394, −0,01874] | Đạt | airy, bright, clip | Trượt |
| 20261203 | −0,04902 [−0,08481, −0,01976] | Đạt | bright, clip | Trượt |

[Hiệu ghép, CI95 theo 80 nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/seeds_contrasts.csv) · [Guard theo từng thuộc tính](../../../artifacts/10_extension/v5/post_c3b/r05/seeds_guards.csv). PQ trung bình ít thay đổi giữa các lần huấn luyện. Mức vượt ngưỡng của clip dao động mạnh, từ +0,08409 đến +0,58826. Ở cả ba lượt, chỉ khi bỏ riêng 1458848 thì kết luận về clip mới đổi. Giữ nguyên nguồn này trong điểm chính. [Đối chiếu từng nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/seedeval3/result.json).

### MedleyDB Sample

**Hiệu PQ của M0 so A0 đổi dấu giữa hai bài.** Mỗi bài có [tám biến thể của một đoạn nhạc](../../../artifacts/v36/medley/sample_manifest.json). Ước lượng điểm gộp +0,01313 che khuất mức tăng trên Rainfall và mức giảm trên Scotch Morris.

| Bài | Clip | PQ đầu vào | PQ A0 | PQ Base-CTF | PQ M0 | M0 − A0 |
|---|---:|---:|---:|---:|---:|---:|
| [Liz Nelson, Rainfall](../../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) | 8 | 8,26627 | 8,00699 | 8,24047 | 8,23358 | +0,22658 |
| [Phoenix, Scotch Morris](../../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) | 8 | 7,46795 | 8,00824 | 7,70102 | 7,80792 | −0,20032 |
| [Gộp hai nguồn](../../../artifacts/10_extension/v5/post_c3b/r05/medley/result.json) | 16 | 7,86711 | 8,00762 | 7,97074 | 8,02075 | +0,01313 |

[Trên cả hai bài](../../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json), M0 có SSIM cao hơn và FAD thấp hơn A0, nhưng kém Base-CTF về cả hai chỉ số. [Khoảng mô tả 95%](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_medley_report.json) của ΔPQ so A0 là [−0,20032, +0,22658]. Dù lấy lại mẫu 10.000 lần, hai nguồn chỉ có ba cách phân bổ trọng số. Ba bản phối còn thiếu. Nhóm không dùng mẫu này để chọn cấu hình hay kết luận về khả năng tổng quát hóa.

### C5 trên 50 bản piano riêng

[C5](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_C5_report.json) có 50 bản piano khác tập xác nhận. Nhóm dùng [17 đáp ứng phòng Detmold riêng](../../../artifacts/10_extension/v5/post_c3b/r05/external/ir_receipt.json) cho 17 bản. Với 17 bản khác, nhóm [chuẩn hóa đỉnh, nhân 7 rồi kẹp biên](../../../scripts/v37/degrade.py). Với 16 bản còn lại, nhóm giảm 18 dB bằng bộ lọc high shelf ở 6 kHz. Mỗi bản chỉ có một loại suy hao. Các nhóm dùng các bản nhạc khác nhau nên không thể quy toàn bộ chênh lệch giữa nhóm cho loại suy hao.

| 50 nguồn, 50 clip | PQ | SSIM | KL×1000 | FAD |
| --- | ---: | ---: | ---: | ---: |
| Đầu vào | 6,49658 | 0,76181 | 1,06472 | 0,14031 |
| A0 | 7,45861 | 0,72360 | 1,02942 | 0,23102 |
| Base-CTF | 6,89381 | 0,82064 | 1,48766 | 0,15934 |
| M0 | 7,19574 | 0,82550 | 1,14302 | 0,14106 |

[Bảng điểm theo hệ và nhóm](../../../artifacts/10_extension/v5/post_c3b/r05/c5_systems.csv). M0 tăng SSIM và giảm FAD so A0, nhưng PQ thấp hơn A0. So với Base-CTF, M0 tăng PQ +0,30193 [0,20466, 0,43613].

| M0 − A0 | Nguồn/clip | ΔPQ [CI95] | ΔSSIM [CI95] | ΔFAD [CI95] |
| --- | ---: | ---: | ---: | ---: |
| Tất cả | 50 | −0,26287 [−0,33967, −0,18856] | +0,10190 [0,08496, 0,12114] | −0,08996 [−0,12093, −0,05221] |
| Đáp ứng phòng | 17 | −0,22307 [−0,32841, −0,11951] | +0,06511 [0,05305, 0,07810] | −0,12388 [−0,15988, −0,06996] |
| Clipping | 17 | −0,45257 [−0,58730, −0,37549] | +0,06295 [0,04518, 0,09008] | +0,03167 [−0,02785, 0,09716] |
| EQ dải cao | 16 | −0,10359 [−0,22600, 0,01978] | +0,18238 [0,16887, 0,20004] | −0,16686 [−0,19573, −0,13970] |

[Hiệu và CI95](../../../artifacts/10_extension/v5/post_c3b/r05/c5_contrasts.csv). Cả ba nhóm có ước lượng điểm ΔPQ âm. Khoảng tin cậy ở nhóm EQ dải cao còn chứa 0. Đánh giá này không thay đổi quyết định C4.

[Trên M0](../../../artifacts/10_extension/v5/post_c3b/r05/c5_diagnostics.csv), u_eff trung bình là 0,4059 [0,3477, 0,4670]. Các phân vị 10, 50 và 90 giữa các bản là 0,1359, 0,4003 và 0,7118. Tỷ lệ ô có độ lớn vector trộn pha dưới 0,2 là 0,01154 [0,00977, 0,01351]. Mỗi bản có cùng trọng số, bao gồm cả phần đệm và vùng chồng lấn.

### Kiểm tra bài dài

[Kiểm tra bài dài](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_long.json) dùng 10 bản đầy đủ thuộc 60 nguồn xác nhận. Khi đo [độ gián đoạn](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_report.json), mỗi bản có trọng số bằng nhau. RTF dùng tổng thời gian xử lý chia cho tổng thời lượng nhạc. [Độ lệch tín hiệu](../../../artifacts/10_extension/v5/post_c3b/r05/protocol_long_timing.json) được đo sau khi dừng đồng hồ. Mỗi bài qua bộ lọc thông thấp 4 kHz, A0 dùng prompt chung.

**Trên 10 bản piano đầy đủ, A0 và M0 mất trung bình 0,3891 giây xử lý cho một giây nhạc trên Tesla T4.** RTF của cả quy trình là 0,3891 [0,3830, 0,3986]. Riêng phần V5 kèm đọc và ghi là 0,0707 [0,0697, 0,0734]. Tính lại tỷ số tổng thời gian trên tổng thời lượng trong từng lượt lấy mẫu theo bài. Con số này mô tả xử lý cả bài, không cho biết độ trễ phát trực tiếp.

[Đo từng bài](../../../artifacts/10_extension/v5/post_c3b/r05/long_timing.csv). Thời gian trên gồm đọc ghi, không tính lúc nạp mô hình và phân tích sau xuất. Đỉnh cấp phát CUDA cao nhất là 8.211.667.456 byte. M0 lệch từ −3 đến −1 mẫu so với đầu vào và không chạm biên tìm kiếm. [Trung bình u_eff theo bài](../../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) là 0,03462 [0,01908, 0,05784].

| Lưới | Chỉ số | Phân vị | Đầu vào | A0 | M0 | M0 − A0 [CI95] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4s | Năng lượng (dB) | P50 | +0,00933 | −0,07781 | −0,01192 | +0,06589 [−0,00100, 0,16861] |
| 4s | Năng lượng (dB) | P95 | +0,76973 | +0,47679 | +0,71818 | +0,24139 [−0,03559, 0,54166] |
| 4s | Khoảng cách pha | P50 | +0,00223 | −0,01071 | +0,01023 | +0,02094 [−0,00009, 0,05473] |
| 4s | Khoảng cách pha | P95 | −0,01089 | +0,00445 | −0,00054 | −0,00500 [−0,02747, 0,02658] |
| 20s | Năng lượng (dB) | P50 | −0,09185 | −0,07282 | −0,09302 | −0,02020 [−0,14161, 0,08550] |
| 20s | Năng lượng (dB) | P95 | +0,60856 | +0,48289 | +0,82187 | +0,33898 [−0,06435, 0,83489] |
| 20s | Khoảng cách pha | P50 | −0,02930 | −0,03397 | −0,01343 | +0,02054 [−0,04506, 0,10478] |
| 20s | Khoảng cách pha | P95 | −0,16603 | −0,19460 | −0,14381 | +0,05078 [−0,05802, 0,14971] |

[Hiệu theo từng bản](../../../artifacts/10_extension/v5/post_c3b/r05/long_seams.csv). Mỗi cột tín hiệu dùng phân vị ở mối nối trừ cùng phân vị tại các cửa sổ cách 250 ms, sau đó lấy trung bình theo bài. Cả tám CI95 của hiệu M0 trừ A0 chứa 0. Chưa thể kết luận tương đương hoặc không có lỗi nghe được.

### Chuẩn bị đánh giá nghe

[Gói thử nghiệm nội bộ](../../../artifacts/10_extension/v5/post_c3b/r05/listening-job0/receipt.json) gồm 40 câu lấy từ 40 nguồn Val, chia đều giữa reverb, EQ, dynamics và đa suy hao. Mỗi câu có một tham chiếu hiện và năm bản ẩn danh đã cân âm lượng, gồm một bản sạch ẩn. Trong 40 câu, nhóm chọn 12 ca tăng SSIM và 6 ca giảm SSIM so với A0, 22 ca còn lại được lấy ngẫu nhiên. Chưa thu phiếu và chưa thể kết luận về sở thích người nghe.

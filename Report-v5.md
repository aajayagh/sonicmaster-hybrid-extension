# Báo Cáo Tiến Độ & Kỹ Thuật Hybrid-V5

**Đề tài:** Phục hồi & Mastering Âm nhạc Đa Suy Hao Không Nhãn Suy Hao và Không Giám Sát Bằng Điểm Cảm Nhận (`Degradation-Label-Free & PQ-Free Hybrid Music Restoration`)  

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
  3. **Vấn đề nảy sinh khi bỏ `SQA/PQ`:** Khi nhóm thử cài đặt đúng kiểu ghép phức trực tiếp tương tự Tongyi nhưng không có `SQA/PQ` (gọi là baseline **`V5-Base-CTF`**), đầu ra bị sập cổng thê thảm trên các bài có vang dài (`reverb`). Lý do nằm ở sự **lệch pha** giữa sóng gốc và mô hình tạo sinh — đây chính là xuất phát điểm cho toàn bộ kiến trúc `Hybrid-V5`.

---

## 2. Bối Cảnh Bài Toán & 3 Giả Thuyết Khoa Học (`H1`–`H3`)

### 2.1. Hai chuyên gia đối lập nhau trong phục hồi nhạc (`44.1 kHz` Stereo)

![Bức tranh tổng thể Hybrid-V5](docs/v5_book/figures/fig01_big_picture.svg)

1. **Nhánh lọc phân biệt $P$ (Discriminative STFT Filter):**  
   Xử lý trực tiếp trên lưới tần số–thời gian tuyến tính (`1,95M` tham số), bảo toàn pha và cấu trúc sóng gốc (`SSIM ~ 0.82–0.83`), khắc phục chính xác các suy hao tuyến tính (EQ sáng/tối/ù, âm lượng, độ rộng stereo). Tuy nhiên, đối với các suy hao phi tuyến gây mất thông tin như **vang phòng dài (`reverb`)** hoặc **vỡ đỉnh nặng (`clipping`)**, $P$ không thể tự tái tạo lại phần tín hiệu đã mất.
2. **Mô hình tạo sinh $S$ (*SonicMaster* — Flow Matching + VAE):**  
   Sử dụng mạng *Flow Matching* chạy trong không gian ẩn của VAE (`stable-audio-open-1.0`) để tổng hợp lại tín hiệu sạch, khử vang hiệu quả và đạt chất lượng cảm nhận cao (`All PQ = 7.6452`). Tuy nhiên, do đi qua nút thắt nén mất thông tin của VAE (`Input SSIM 0.777` $\rightarrow$ riêng `VAE Roundtrip` đã tụt xuống `0.546`, *SonicMaster* hồi lại lên `~0.609`), cấu trúc phổ bị suy giảm và **bị trôi pha vi mô**, đồng thời có thể làm sai lệch màu âm (`bright`) hoặc độ rộng stereo nếu áp dụng lên vùng nhạc vốn sạch.

### 2.2. Ba giả thuyết dẫn đường (`H1`–`H3`)

- **H1 (Sụp đổ ghép phức khi thiếu SQA/PQ):** Khi cộng thẳng hai số phức từ $P$ và $S$ mà không có giám sát `SQA/PQ`, sự lệch pha lớn giữa $P$ và $S$ ở vùng vang gây triệt tiêu biên độ và bị các hàm loss tái tạo nhạy pha phạt nặng, đẩy cổng trộn sụp về `0` (bỏ rơi $S$).
- **H2 (Radar mù phản thực tế hai thang thời gian):** Có thể thay thế hoàn toàn nhãn loại suy hao (như nhãn `reverb`) và điểm `PQ` bằng một mạng đứng độc lập (`StandaloneBlindUtilityNet`), học dự đoán **lợi ích tương đối** giữa $P$ và $S$ qua khoảng cách phổ điều chế ở hai thang thời gian (`10–80 Hz` và `0.5–10 Hz`).
- **H3 (Định tuyến tách 3 ngả + Vùng chết + Nới lỏng mất mát cục bộ):** Dùng bản đồ lợi ích từ Stage 1 (sau khi cắt qua vùng chết hiệu chỉnh theo phân vị không nhãn) để điều khiển tách riêng Biên độ, Pha đơn vị và Residual, đồng thời giảm phạt phức cục bộ tại đúng nơi $S$ hữu ích, sẽ giúp khử vang/vỡ đỉnh mạnh mẽ mà vẫn giữ nguyên `0/15` vi phạm an toàn ở các bài tuyến tính.

---

## 3. Kiến Trúc `Hybrid-V5` (`V5-BlindRoute-v3`)

### 3.1. Tiền xử lý tín hiệu: Chuyển đổi sang miền Thời gian–Tần số `Z`

![4 bước biến âm thanh thành ma trận số phức](docs/v5_book/figures/fig02_dsp_basics.svg)

1. **Đổi sang Mid / Side:** Tách kênh Trái/Phải thành kênh Giữa $M = (L+R)/\sqrt{2}$ (năng lượng trung tâm: giọng hát, bass) và kênh Hai bên $S_{\mathrm{side}} = (L-R)/\sqrt{2}$ (độ rộng stereo, thành phần vang không gian).
2. **Biến đổi STFT (`n_fft=2048, hop=512`) thành tensor phức `Z` (`(B, 2, 1025, T)`):**  
   Biểu diễn tín hiệu trên lưới 2 chiều gồm `1.025` vạch tần số (*bins*, độ phân giải `~21,5 Hz`/bin từ `0` đến `22.050 Hz`) và `T` khung thời gian (bước trượt `11,6 ms`/khung).
3. **Tách Biên độ và Pha trong từng ô `(f, t)`:** Mỗi phần tử là một số phức $Z = a + bi$: **Biên độ $|Z|$** biểu diễn cường độ năng lượng ($\ge 0$), còn **vector Pha đơn vị $u = Z/|Z|$** biểu diễn hướng pha trên vòng tròn đơn vị, quyết định tính đồng bộ vi mô của dạng sóng.
   - *Lưu ý kỹ thuật:* Khác với `VAE Encoder ↔ Decoder` (nén mất thông tin), **`STFT ↔ iSTFT` trong nhánh $P$ là phép biến đổi tuyến tính khả nghịch không mất thông tin** (`SSIM ≈ 1.0`).

### 3.2. Giai đoạn 1 — Radar Mù `StandaloneBlindUtilityNet` (`92.473` tham số)

![Chiếc Radar Mù Stage 1](docs/v5_book/figures/fig04_stage1_radar.svg)

Thay vì đọc trạng thái ẩn `h` của mạng chính $P$ hay học phân loại nhãn `"reverb"`, Stage 1 hoạt động độc lập hoàn toàn (`Standalone`) và mù nhãn (`Blind`):

- **Ý nghĩa "Đích học Phản thực tế" (chỉ dùng lúc train Stage 1):**  
  Ta đo độ sai lệch đường bao độ to–nhỏ (envelope) tới bản sạch $c$ ở 2 thang thời gian đều thỏa chuẩn Nyquist: `high_mod` (`10–80 Hz` trên `0,5s` — nhạy với tiếng gõ & vỡ đỉnh) và `low_mod_2s` (`0,5–10 Hz` trên `2,0s` — nhạy với đuôi vang dài). Gọi khoảng cách tới bản sạch của đầu vào $x$ là $d_P$ và của *SonicMaster* là $d_S$:
  $$s_{\mathrm{rel}} = \frac{d_P - d_S}{d_P + d_S + 10^{-8}} \in [-1, +1], \qquad u^* = \sigma\!\left(\frac{s_{\mathrm{rel}}}{0.08}\right) \in (0, 1)$$
  Chia `0.08` giúp phóng đại độ nhạy để Radar quyết đoán về `1` khi $S$ tốt hơn $P$ (như Reverb), và về `0` khi $P$ tốt hơn $S$ (như EQ nhẹ).
- **28 đặc trưng mù đầu vào:** Khi không có bản sạch $c$, Radar chỉ nhìn cặp `(x, s)` qua `28` chỉ số âm học kinh điển (phổ điều chế 2 thang, crest factor, chỉ báo cắt đỉnh phẳng `flat2_cue`, độ lệch pha, độ phẳng phổ, spectral flux, tỷ số Mid/Side, và thống kê 24 dải).
- **Mạng 4 trạm gọn nhẹ:** `LayerNorm(28) → Linear(28→64) → 2× Dilated Conv1d (d=1, d=2)` (mở tầm nhìn `t-3..t+3` = `3,5 giây` theo hình chuông gối đầu) `→ Band-Mix Linear(256→256)` (cho 4 dải trao đổi chéo) `→ Linear(64→1) → Sigmoid` xuất bản đồ `u_wb`, sau đó **đóng băng vĩnh viễn**.

### 3.3. Giai đoạn 2 — Nhánh $P$, Vùng Chết `[0.25, 0.57]` & Định Tuyến Tách 3 Ngả

![Kiến trúc toàn bộ V5BlindRouteNet](docs/v5_book/figures/fig05_v5_architecture.svg)

1. **Luồng trên (Nhánh $P$, `1.953.094` tham số trainable):**
   - `PsychoacousticBandEncoder`: Nhận STFT đã nén lũy thừa `|Z|^0.3` (để nhìn rõ chi tiết nhỏ) và `raw_stats` (giữ lại thông tin độ to gốc), chia `1.025` bin thành **`24` dải tâm âm học**.
   - `4 × DualAxisBlock`: Mỗi block giữ nguyên kích thước `(B, T, 24, 64)` và xoay qua 2 trục: **Cross-Band Self-Attention (4 heads)** (24 dải tự tính trọng số chú ý $Q \cdot K^T$ tùy theo từng bài) và **Temporal BiGRU** (đọc 2 chiều xuôi–ngược dọc thời gian), kèm `FFN + Residual`.
   - `MF7 Decoder`: Tạo bộ lọc phức `2×2` đa khung (`F_w`), cổng nền nhỏ `g_ms`, và phần bù cộng thêm `r_ms` (giúp vá những khe hở chi tiết mà bộ lọc nhân `F_w` không tự sinh ra được).
2. **Luồng dưới (Vùng chết Deadzone hiệu chỉnh không nhãn):**  
   Đầu ra Radar `u_wb` được làm mượt lên lưới STFT thành `u_loc`, rồi đi qua vùng chết:
   $$u_{\mathrm{eff}}(t, f) = \operatorname{clip}\!\left(\frac{u_{\mathrm{loc}}(t, f) - 0.25}{0.57 - 0.25},\; 0.0,\; 1.0\right)$$
   Hai ngưỡng `[0.25, 0.57]` khớp đúng phân vị `[p50 = 0.2404, p85 = 0.5656]` đo hoàn toàn không nhãn trên `Pilot Val`: dưới `0.25` bị ép về `0.0` tuyệt đối (bảo vệ 100% bài sạch/tuyến tính), trên `0.57` mở tối đa `1.0`.
3. **Định tuyến Tách 3 Ngả (`Decoupled Routing`) & Trần Biên Độ `γ(f)`:**

   ![Định tuyến tách 3 ngả](docs/v5_book/figures/fig08_decoupled_routing.svg)

   - **Ngả 1 — Biên độ:** $g_{m,\mathrm{eff}} = g_{\mathrm{ms}} + u_{\mathrm{eff}} \cdot \gamma(f) \cdot (1 - g_{\mathrm{ms}})$ và $|Z|_{\mathrm{fused}} = (1 - g_{m,\mathrm{eff}})|F_w| + g_{m,\mathrm{eff}}|Z_S|$. Vì biên độ luôn dương nên **không bao giờ triệt tiêu**. Riêng 24 tham số $\gamma(f) \in (0, 0.90)$ là tỷ lệ trần tối đa của $S$ ở từng dải: mạng tự học mở mạnh `0.62–0.83` ở dải trung–cao và **tự hạ về `0.191 / 0.205` ở 2 dải siêu cao cận Nyquist** để chặn sạn/chói `bright`!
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

![Tiến hóa và đường biên Pareto trên Dev 280](docs/v5_book/figures/fig11_evolution_dev280.svg)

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
| *SonicMaster* | `0.5678` | `1.4762` | **`7.5946`** | **`0.2029`** | — | — | — | — | `0.8700` | **`7.5831`** | `0.2017` |
| `V4-8 A1` *(có nhãn)* | `0.6567` | **`1.3431`** | `7.4006` | `0.2548` | `0.3805` | **`0.9227`** | **`0.6367`** | **`7.6925`** | **`0.7911`** | `7.4941` | **`0.1187`** |
| `V5-Base-CTF` | **`0.6845`** | `1.5767` | `6.7586` | `0.3481` | `0.4004` | `0.9192` | `0.7778` | `7.5746` | `0.9850` | `7.0941` | `0.1577` |
| `V5-BlindRoute v1` | `0.6750` | `1.4252` | `7.2528` | `0.2649` | `0.3831` | `0.9159` | `0.6872` | `7.6537` | `0.8456` | `7.3716` | `0.1249` |
| `V5-BlindRoute v2` | `0.6689` | `1.4142` | `7.2746` | `0.2550` | `0.3848` | `0.9159` | `0.7246` | `7.6481` | `0.8508` | `7.3717` | `0.1221` |
| **`V5-BlindRoute-v3`** | `0.6514` | `1.4075` | **`7.4051`** | **`0.2355`** | **`0.3791`** | `0.9048` | `0.7408` | **`7.6764`** | `0.8037` | `7.4856` | `0.1225` |

### 4.3. Kiểm chứng trực quan bản đồ điều phối trên 2 mẫu thực tế từ `Dev 280`

![Bản đồ u_eff và gm_eff của V5-BlindRoute-v3 trên 2 đoạn nhạc thật](docs/v5_book/figures/fig10_real_clips_v3.svg)

Khi chạy trực tiếp checkpoint `v5_blind_route_v3/best.pt` trên **cùng 1 đoạn nhạc gốc `1144328` (giây `10.0–18.0`)** ở 2 dạng suy hao khác nhau:
- **`1144328_deg4` (*Reverb thật `real`*):** `u_eff_mean = 0.4473`, `gm_eff_mean = 0.4569` — Radar mở đường mạnh ở vùng trầm–trung để khử vang, trong khi 2 dải trên cùng tự hạ trần `0.191 / 0.205` để chống chói.
- **`1144328_deg1` (*EQ `boom`*):** `u_eff_mean = 0.0076` (thấp hơn **~58 lần**), `gm_eff_mean = 0.0304` — Radar đóng chặt cổng, giữ trọn tay nghề của $P$ để sửa EQ tuyến tính sạch sẽ.

---

## 5. Kết Luận, Giới Hạn Trung Thực & Kế Hoạch Tiếp Theo

1. **Tổng kết theo 3 giả thuyết:**
   - **H1 khẳng định:** Không dùng `SQA/PQ`, ghép phức trực tiếp (`V5-Base-CTF`) đóng cổng trên Reverb (`g_M = 0.0697`, `Reverb PQ = 6.7586`) và hỏng `3/15` guards.
   - **H2 & H3 khẳng định:** `V5-BlindRoute-v3` khôi phục hoàn toàn thất bại đó (`+0.6465 Reverb PQ`, `-31% FAD`, `0/15` guards), giữ `All SSIM = 0.8089` (`+0.2025` so với *SonicMaster*), và đạt hiệu năng tương đương (`comparable`) với mốc có nhãn `V4-8 A1` mà không dùng nhãn suy hao hay `PQ`.
2. **Giới hạn trung thực:**
   - `All PQ` của `v3` vẫn thấp hơn *SonicMaster* một chút (`7.5737` vs `7.6452`, $\Delta PQ = -0.0715$).
   - Các kết quả hiện tại mới nằm trên `Dev 280`; chưa chạy đánh giá trên `Locked Confirm (1.960)`, chưa có bảng ablation cô lập từng thành phần, chưa retrain sạch trên nguồn rời rạc và chưa có Listening Study.
3. **Kế hoạch**
   - **Giai đoạn A (`Locked Confirm 1.960`, 0h train):** Chạy kiểm chứng một lần duy nhất trên `280` nguồn giữ sạch kèm Bootstrap `95% CI`.
   - **Giai đoạn B (`Ablation Dev 280`):** Cô lập từng thành phần (`11` runs mới + phân tích đường cong lệch pha $\Delta\phi$ & `within-degradation Spearman`).
   - **Giai đoạn C (`Clean Retrain` trên `val_manifest.csv` `500` nguồn & `Official Test 7.000`):** Train lại từ đầu trên tập nguồn độc lập hoàn toàn với `Official Test`, chấm đủ `7.000` clips theo Bảng 1–3 + kiểm tra RIR chưa từng thấy.
   - **Giai đoạn D (`Listening Study`):** Đánh giá nghe mù đôi với người nghe thật trên `35–40` mẫu phân tầng và kiểm tra nhạc dài (`full-song`).

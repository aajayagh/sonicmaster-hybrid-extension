# Sổ Tay Minh Họa Toàn Tập: Hiểu Từ Gốc Đến Ngọn `Hybrid-V5`

> **Dành cho bạn:** Nếu bạn mở thư mục code `V5` ra và thấy hàng loạt ký hiệu như `STFT`, `Mid/Side`, `u_eff`, `gamma_band_logits`, `LocalUtilityComplexLoss`, `Deadzone [0.25, 0.57]` mà chưa hiểu chúng nối với nhau như thế nào — cuốn sách này được viết riêng cho bạn.  
> Chúng ta sẽ đi từ **một mẫu sóng âm thanh nhỏ nhất** cho đến **bức ảnh chụp thật bên trong bộ não `V5-BlindRoute-v3`** khi nó tự phân biệt nhạc bị vang (`reverb`) và nhạc bị lệch âm sắc (`boom` EQ) mà **không cần bất kỳ nhãn suy hao nào**.  
> **Phiên bản đọc tương tác:** Sau khi đọc bản Markdown này, bạn có thể mở trực tiếp [HYBRID_V5_BOOK.html](file:///d:/SonicMaster_Reproducing/docs/v5_book/HYBRID_V5_BOOK.html) trên trình duyệt (100% offline) để kéo thanh trượt thử nghiệm ngay trong **2 Phòng Thí Nghiệm Tương Tác**.

---

## Mục Lục Nhanh

1. [Chương 1 — Bức Tranh Lớn: Tại Sao SonicMaster Cần Một Người Đồng Hành?](#chuong-1)
2. [Chương 2 — Nhập Môn Tín Hiệu Âm Thanh Từ Con Số 0 (`L/R → M/S → STFT → Số Phức`)](#chuong-2)
3. [Chương 3 — Cú Ngã `V5-Base-CTF` & Bí Mật "Phase-Penalty Collapse" (H1)](#chuong-3)
4. [Chương 4 — Chiếc Radar Mù Stage 1 (`StandaloneBlindUtilityNet` — 92.473 Params)](#chuong-4)
5. [Chương 5 — Giải Phẫu Toàn Bộ Mạng `V5BlindRouteNet` (2.045.567 Params)](#chuong-5)
6. [Chương 6 — Định Tuyến Tách 3 Ngả, Vùng Chết `[0.25, 0.57]` & Trần Biên Độ `γ(f)`](#chuong-6)
7. [Chương 7 — Nghệ Thuật Dạy Mạng: Hàm Mất Mát & Tiến Hóa `v1 → v2 → v3 → Iter1`](#chuong-7)
8. [Chương 8 — Chụp X-Quang Bộ Não `V5-BlindRoute-v3` Trên 2 Bài Nhạc Thật & Bản Đồ Code](#chuong-8)
9. [Phụ Lục — Từ Điển Ký Hiệu & Thuật Ngữ A–Z](#phu-luc)

---

<a id="chuong-1"></a>
## Chương 1 — Bức Tranh Lớn: Tại Sao SonicMaster Cần Một Người Đồng Hành?

### 1.1. Trực giác đời thường: "Thợ sửa đồng hồ" và "Họa sĩ vẽ lại"

Hãy tưởng tượng một bức ảnh cổ điển hoặc một bản thu âm quý bị hai nhóm hư hỏng khác nhau:

- **Nhóm 1 — Hư hỏng Tuyến tính (Linear):** Bản nhạc chỉ bị tối màu (`dark`), chói gắt (`bright`), thừa tiếng ù trầm (`boom`), hơi nhỏ (`volume`), hoặc bị bóp hẹp không gian hai loa (`stereo`). Toàn bộ nốt nhạc, nhịp trống và chi tiết vẫn **còn nằm nguyên bên trong tệp âm thanh**, chỉ bị sai cân bằng âm lượng hoặc tần số.
- **Nhóm 2 — Hư hỏng Phi tuyến / Mất thông tin (Non-linear):** Bản nhạc bị thu trong nhà thờ vang dài (`reverb`: `small`, `big`, `mix`, `real`), hoặc bị tăng âm lượng quá đà làm cắt cụt đỉnh sóng (`severe clipping`). Ở đây, nhiều thông tin gốc đã bị **nhòe chồng lên nhau hoặc mất hẳn**.

![Bức tranh tổng thể Hybrid-V5](figures/fig01_big_picture.svg)

Lúc này ta có hai chuyên gia tính cách trái ngược nhau:

1. **Nhánh $P$ (Discriminative Filter — "Thợ sửa đồng hồ tỉ mỉ"):** Làm việc trực tiếp trên lưới tần số–thời gian STFT, dùng bộ lọc nhỏ nhẹ (`1,95M` tham số) lau chùi đúng chỗ cần lau.
   - **Điểm mạnh:** Giữ cấu trúc sóng và pha gốc cực kỳ trung thực (`SSIM ~ 0.82–0.83`), sửa EQ, volume và stereo chính xác gần như tuyệt đối.
   - **Điểm yếu:** Nếu thông tin đã mất hoặc bị vang dài kéo nhòe hàng trăm mili-giây, một bộ lọc bảo thủ không thể "bịa lại" chi tiết đã mất (`Reverb` vẫn vang ù).
2. **Nhánh $S$ (Teacher SonicMaster `A0` — "Họa sĩ vẽ lại bằng Flow Matching"):** Đưa âm thanh vào không gian ẩn (VAE của `stable-audio-open-1.0`), dùng mạng **Flow Matching (`FluxTransformer2DModel`, 10 bước Euler)** vẽ lại đoạn nhạc sạch dựa trên câu lệnh văn bản (`prompt`), rồi dùng VAE Decoder giải mã ra sóng âm.
   - **Điểm mạnh:** Khử vang dài rất ấn tượng, tái tạo âm thanh nghe mượt tai và tự nhiên (`All PQ = 7.645` trên `Dev 280`).
   - **Điểm yếu:** Vì phải đi qua nút thắt nén mất mát của VAE + tạo sinh Flow Matching, cấu trúc chi tiết phổ Mel bị nhòe (`SSIM` tụt còn `0.6064`, `FAD = 0.1674`) và sóng đầu ra còn bị **trôi pha vi mô**, thậm chí thỉnh thoảng "vẽ thừa" làm sai màu chói (`bright`) hoặc độ rộng stereo trên những bài vốn sạch!

> **Góc hiểu đúng về `Mel-SSIM` và Lệch pha của SonicMaster:** Nhiều bạn dễ tưởng `Mel-SSIM` của SonicMaster thấp là do bị lệch pha, nhưng thực chất cần tách làm **2 chuyện riêng**:
> 1. **`Mel-SSIM` thấp là do nén mất thông tin của VAE (`VAE bottleneck`):** Công thức `Mel-SSIM` chỉ chụp phổ biên độ Log-Mel nên đã bỏ hoàn toàn pha. Chỉ cần nén rồi giải mã thử qua riêng VAE (`degraded -> VAE encode -> VAE decode`, chưa hề chạy Flow Matching), `SSIM` của paper đã rớt ngay từ `0.777` (Input) xuống `0.546` (và SonicMaster hồi lại lên `0.609`). Nhờ đi đường tắt qua nhánh $P$ (không qua VAE) ở các vùng sạch/lỗi tuyến tính, `V5-BlindRoute-v3` mới kéo `SSIM` vọt lên `0.8089`!
> 2. **Lệch pha STFT là thứ gây hại khi trộn trực tiếp:** Ngoài việc làm thấp `Mel-SSIM`, VAE + Flow Matching còn làm trôi pha từng khung STFT, khiến phép cộng số phức ngây thơ giữa $P$ và $S$ bị triệt tiêu lẫn nhau (xem Chương 3).

### 1.2. Ý tưởng cốt lõi của `Hybrid-V5`

Câu hỏi đặt ra rất tự nhiên: **Tại sao bắt người nghe chọn 1 trong 2, trong khi ta có thể đặt một "Người Điều Phối" ngồi giữa $P$ và $S$?**

- Chỗ nào bản nhạc sạch hoặc chỉ bị lỗi tuyến tính nhẹ -> **giữ nguyên tay nghề của $P$**.
- Chỗ nào xuất hiện vang nặng (`reverb`) hoặc vỡ đỉnh (`clipping`) mà $P$ bó tay -> **mở cổng mời $S$ vào giải cứu đúng ở vùng tần số & thời điểm đó**.

`Hybrid-V5` tuân thủ kỷ luật thực nghiệm chặt chẽ (`Degradation-Label-Free Supervised Restoration`):

1. **0 nhãn suy hao (`Degradation-Label-Free`):** Lúc train lẫn lúc chạy thật, mạng `V5` tuyệt đối **không được phép** nhìn thấy nhãn kiểu `"clip"`, `"reverb"`, `"bright"` trong metadata (tức không phụ thuộc vào bộ nhãn thủ công, chỉ cần cặp `degraded–clean`).
2. **0 điểm PQ khi huấn luyện (`PQ-Free Optimization`):** Không đưa mô hình chấm điểm thẩm mỹ `Audiobox PQ` vào hàm mất mát hay chọn mẫu lúc train — đây là lựa chọn kỷ luật thực nghiệm nhằm tránh *Goodhart's Law* (*The PESQetarian*, Interspeech 2024: khi tối ưu trực tiếp metric test, điểm metric có thể cao giả tạo trong khi tai nghe lại tệ đi).
3. **Đóng băng Teacher $S$ (`SonicMaster A0`):** Chỉ chạy suy luận $S$ một lần với cấu hình khóa chuẩn (`commit ab32b2d`, Euler `10` steps, `seed=0`, `fp32`), không fine-tune lại $S$.

---

<a id="chuong-2"></a>
## Chương 2 — Nhập Môn Tín Hiệu Âm Thanh Từ Con Số 0 (`L/R → M/S → STFT → Số Phức`)

Nếu bạn chưa quen xử lý tín hiệu số (DSP), chỉ cần nắm đúng **4 bước biến đổi** dưới đây là bạn đã hiểu được 80% code tiền xử lý của toàn bộ dự án.

![Từ sóng âm thanh đến ma trận số phức STFT](figures/fig02_dsp_basics.svg)

### 2.1. Bước 1: Sóng Stereo L / R (`44.1 kHz`)

Một bài nhạc stereo gồm 2 dãy số song song: kênh loa Trái ($L$) và kênh loa Phải ($R$). Với tần số lấy mẫu chuẩn CD là `SR = 44.100 Hz`, mỗi giây âm thanh chứa `44.100` con số biên độ dao động từ `-1.0` đến `+1.0`.  
Do đó một clip dài `30 giây` trong `Dev 280` có kích thước `(2, 1.320.960)` mẫu (sau căn chuẩn VAE frame).

### 2.2. Bước 2: Đổi sang Mid / Side (`lr_to_ms` & `ms_to_lr`)

Thay vì xử lý riêng loa Trái và loa Phải, kỹ sư âm thanh (và `Hybrid-V5`) đổi sang hệ tọa độ **Giữa – Bên (Mid / Side)**:

$$M = \frac{L + R}{\sqrt{2}}, \qquad S_{\text{side}} = \frac{L - R}{\sqrt{2}}$$

- **Kênh Mid ($M$):** Chứa mọi âm thanh nằm chính giữa sân khấu (giọng hát chính, trống bass, snare).
- **Kênh Side ($S_{\text{side}}$):** Chứa sự khác biệt giữa hai tai (độ rộng không gian stereo, tiếng đàn tách 2 bên, và phần lớn cảm giác vang rộng).
- **Vì sao chia cho $\sqrt{2}$?** Nhờ hệ số `1 / sqrt(2)`, tổng năng lượng $M^2 + S_{\text{side}}^2 = L^2 + R^2$ được bảo toàn tuyệt đối! Khi muốn phục hồi stereo, chỉ cần tách riêng việc xử lý độ rộng $S_{\text{side}}$ mà không làm méo giọng hát ở $M$.

### 2.3. Bước 3: Biến đổi STFT (`n_fft=2048, hop=512`) & Căn chuẩn năng lượng

Sóng âm theo thời gian trộn lẫn bass, mid và treble vào một đường duy nhất — giống như một ly sinh tố đã xay nhuyễn, bạn không thể biết trong đó có bao nhiêu tiếng bass hay tiếng hát ở từng giây. **STFT (Short-Time Fourier Transform)** làm nhiệm vụ "tách ly sinh tố đó ra" bằng cách cắt sóng thành từng cửa sổ ngắn rộng `2048` mẫu (`~46.4 ms`), trượt mỗi bước `hop = 512` mẫu (`~11.6 ms`), rồi tách mỗi cửa sổ thành **`1.025` dải tần số** từ `0 Hz` đến `22.050 Hz` (tần số Nyquist $= 44100/2$).

Kết quả thu được là **ma trận phức $Z$** — bạn hãy hình dung nó như **một bảng tính Excel 2 chiều (Tần số × Thời gian)** có shape `(B, 2, 1025, T)`:
- **`1025` hàng (trục dọc — `1025` *bins* tần số):** Mỗi **1 `bin`** chính là **1 hàng đơn lẻ (1 vạch tần số rộng `~21,5 Hz`**, vì `22.050 Hz / 1.024 ≈ 21,53 Hz`). Hàng dưới cùng (`bin 0`, `~0 Hz`) là tiếng bass trầm nhất, hàng giữa là giọng hát/guitar, hàng trên cùng (`bin 1024`, `22.050 Hz`) là tiếng xì/treble.
- **`T` cột (trục ngang — Thời gian):** Mỗi cột là một lát cắt `~11.6 ms` nối tiếp nhau (1 đoạn `8 giây` có khoảng `T ≈ 690` cột).
- **`2` lớp (chiều sâu):** Tấm bảng thứ nhất (`Z[:, 0]`) là kênh **Mid**, tấm bảng thứ hai (`Z[:, 1]`) là kênh **Side** (còn `B` là số bài chạy song song trong 1 batch).

Nhờ biến sóng `x(t)` thành tấm bản đồ `Z` này, mạng neural mới nhìn rõ được: *"tại giây thứ 3, dải tần số 2.000 Hz đang to bao nhiêu và pha đang chỉ hướng nào"*, từ đó sửa đúng ô bị lỗi mà không đụng vào các ô sạch khác!

Trước khi đưa vào mạng, `compute_track_norm(x, s)` làm 2 việc rất thông minh:
1. Dùng độ to RMS của teacher $s$ làm thước chuẩn (`scale = RMS(s)`), kéo tạm đầu vào $x$ lại gần $s$ tối đa trong biên độ $\pm 24\text{ dB}$ (`g_align = clip(rms_s / rms_x, 0.1, 16.0)`) để mạng nhìn rõ chi tiết kể cả khi đầu vào bị vặn nhỏ quá mức.
2. Lưu `raw_stats = [log(rms_x), log(rms_s), gain_db_norm]` để mạng vẫn biết bài gốc to hay nhỏ bao nhiêu.

### 2.4. Bước 4: Mỗi ô của bảng `Z` chứa một Số Phức — Biên Độ & Pha

Trong bảng Excel bình thường, mỗi ô chứa **1 con số**. Nhưng trong ma trận `Z`, tại mỗi ô `(hàng f, cột t)`, giá trị STFT là **1 cặp số** viết gọn thành **số phức** $Z = a + bi$. Bạn hãy tưởng tượng một nốt nhạc ở tần số $f$ giống như **một chiếc xích đu đang đung đưa**, hoặc **một mũi tên xuất phát từ gốc tọa độ**:

1. **Biên độ $|Z| = \sqrt{a^2 + b^2}$ (độ dài mũi tên / độ cao xích đu):** Cho biết tần số $f$ tại lúc $t$ đang **to hay nhỏ**. Toàn bộ màu sắc âm thanh (sáng/tối, dày/mỏng, bass mạnh/yếu) nằm ở đây — và luôn là **số dương ($\ge 0$)**.
2. **Vector Pha đơn vị $u = Z / |Z|$ (góc hướng mũi tên / nhịp xích đu):** Hai người đẩy hai chiếc xích đu cao bằng nhau (cùng biên độ), nhưng nếu cùng lên đỉnh một lúc là **cùng pha ($0^\circ$)**, còn một người lên đỉnh trái trong khi người kia lên đỉnh phải là **ngược pha ($180^\circ$)**. Trong âm thanh, pha quyết định **thời điểm khởi phát chính xác từng vi-giây** của đỉnh sóng (giúp tiếng trống gõ sắc nét và giữ cấu trúc sóng khớp với bản gốc).

Và vì biên độ âm thanh trong nhạc thật có thể chênh nhau hàng nghìn lần giữa đoạn nhỏ và đoạn lớn, Encoder dùng **nén lũy thừa (`compress_stft`)** với số mũ `0.3`: $Z_c = Z \cdot |Z|^{0.3 - 1}$ để phần âm nhỏ (như đuôi vang) hiện rõ nét hơn.

> **Đừng nhầm `STFT ↔ iSTFT` với `VAE Encoder ↔ Decoder`!**  
> - **`STFT ↔ iSTFT` (trong nhánh `P`):** Là công thức toán học cố định **không mất thông tin** (giống đổi `1` tờ `100.000đ` thành `10` tờ `10.000đ` rồi đổi ngược lại — không mất một đồng nào, `SSIM ≈ 1.0`).  
> - **`VAE Encoder ↔ Decoder` (trong `SonicMaster`):** Là mạng neural nén cực mạnh (giống tóm tắt cuốn sách `300` trang thành `5` trang rồi viết lại — ý chính còn nhưng câu chữ/pha sóng bị nhòe, làm `SSIM` tụt từ `0.777` xuống `0.546`).

### 2.5. Ba cách chia thước tần số trong `Hybrid-V5`

![Ba cách chia dải tần số trong Hybrid-V5](figures/fig06_psychoacoustic_bands.svg)

Để vừa tinh tế như tai người vừa gọn nhẹ:
1. **24 dải tâm âm học (`BAND_WIDTHS`, tổng 1.025 bin):** Tai người phân biệt nốt nhạc rất tinh ở vùng trầm (chỉ `6` bin một dải từ `0–1 kHz`), vừa phải ở vùng trung (`17–18` bin một dải từ `1–4 kHz`), và rộng dần ở vùng cao (`74–75` bin ở `4–12 kHz`, `155–156` bin ở `12–22.05 kHz`). Nhờ gom `1.025` bin về `24` dải, Attention của mạng chạy nhanh gấp hàng chục lần!
2. **4 dải lớn (`BANDS_4`):** `0–1k`, `1–4k`, `4–12k`, `12–22.05k Hz` — dùng cho chiếc Radar Mù Stage 1.
3. **6 dải EQ (`EQ_BANDS_6`):** `0–250`, `250–1k`, `1k–3k`, `3k–6k`, `6k–12k`, `12k–22.05k Hz` — dùng trong `MultiBandSpectralRatioLoss` để ép cân bằng năng lượng đều từ sub-bass đến siêu cao.

- **Ánh xạ mã nguồn:** `lr_to_ms`, `ms_to_lr`, `stft_ms`, `istft_ms`, `compress_stft`, `compute_track_norm`, `BAND_WIDTHS` tại [v4_models.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_models.py#L11-L102); `BANDS_4` tại [v4_8_phase_utility.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_8_phase_utility.py#L11-L23); `EQ_BANDS_6` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L30-L37).

---

<a id="chuong-3"></a>
## Chương 3 — Cú Ngã `V5-Base-CTF` & Bí Mật "Phase-Penalty Collapse" (H1)

Trước khi xây `V5-BlindRoute`, câu hỏi tự nhiên nhất mà ai cũng nghĩ tới là:
> *"Tại sao không lấy thẳng một mạng Complex Time-Frequency Fusion (`~1,95M` params) — giống ý tưởng ghép lai của **Tongyi AI Lab [arXiv:2601.19113]** (ICASSP 2026 URGENT) — rồi cho nó tự học cổng trộn trực tiếp $Z_x$ và $Z_s$?"*

Cụ thể, **`V5-Base-CTF` (`V5BaseCTFNet`)** chính là phần khung xương trên của `V5BlindRouteNet` (`1.953.070` tham số) nhưng **tháo bỏ Radar Mù Stage 1** và **tháo bỏ Định tuyến Tách Pha–Biên độ**. Mạng chạy đúng 3 bước:
1. Đưa cả `Z_x` và `Z_s` qua Encoder `24` dải + `4 × DualAxisBlock` để hiểu bối cảnh bản nhạc.
2. Tự lọc `Z_x` thành `F_w` và tự đoán ra một ma trận cổng `g_ms ∈ (0, 1)` + phần bù `r_ms`.
3. **Cộng thẳng hai số phức** (phần thực + phần thực, phần ảo + phần ảo): `Z_hat = (1 - g_ms)·F_w + g_ms·Z_S + 0.5·r_ms`.

Điểm khác biệt quan trọng là Tongyi huấn luyện mạng trộn trên giọng nói bằng thêm nhánh `L_SQA` (5 chỉ số thẩm mỹ đánh giá chất lượng), còn **`V5-Base-CTF` là PQ-free complex TF fusion baseline** (không dùng `PQ/SQA` loss). Kết quả trên `Dev 280` lập tức bộc lộ hiện tượng **tụ máu sập cổng do lệch pha (*phase-mismatch-induced fusion degradation*)**:

![Hiện tượng Phase-Penalty Collapse](figures/fig03_phase_collapse.svg)

### 3.1. Hai cơ chế nối tiếp xảy ra bên trong một ô STFT bị lệch pha

Trong bản nhạc bị vang dài (`Reverb`), Teacher $S$ (`SonicMaster`) tạo ra âm thanh khô ráo nghe rất hay, nhưng vì đi qua VAE + Flow Matching nên **mũi tên pha của $S$ bị lệch $90^\circ$–$170^\circ$ so với mũi tên pha của $P$** (và cả so với bản sạch gốc $c$).

Khi `V5-Base-CTF` cộng trực tiếp hai số phức $\hat{Z} = (1 - g) F_w + g Z_S$, hai cơ chế có thật xảy ra nối tiếp nhau:
1. **Triệt tiêu pha ở đầu ra (*Phase cancellation*):** Cộng hai mũi tên gần ngược hướng nhau làm độ dài mũi tên tổng $\hat{Z}$ bị **lõm ngắn lại** -> âm thanh bị hụt lực, méo tiếng.
2. **Sụp cổng do gradient phạt lệch pha (*Phase-mismatch-induced gate collapse*):** Những hàm loss nhạy pha như `Wav L1` và `Compressed Complex STFT L1` so trực tiếp tọa độ $(a, b)$ của $\hat{Z}$ với bản sạch gốc $Z_c$. Chỉ cần $S$ lệch pha chút thôi là loss tăng vọt, khiến gradient đẩy mạng **đóng chặt cánh cổng $g \to 0$ để trốn phạt**!

### 3.2. Bằng chứng đanh thép từ `Dev 280`

Con số đo được trên nhóm `Reverb (N=106)` của `Dev 280` trong [HYBRID_V5_REPORT.md](file:///d:/SonicMaster_Reproducing/HYBRID_V5_REPORT.md#L76-L107):
- Gate trung bình trên Reverb của `V5-Base-CTF` bị bóp nghẹt chỉ còn **`g_M = 0.0697`**, **`g_S = 0.0676`** (tức bỏ rơi >93% công sức khử vang của SonicMaster $S$!).
- Hậu quả: `Reverb PQ` tụt thê thảm xuống **`6.7586`** (thua cả `A0` là `7.5946` hơn `0.83` điểm!), `Reverb FAD` vọt lên `0.3481`, và toàn tập vi phạm **`3/15` Attribute Guards** (`bright`, `stereo`, `volume`).

Như vậy, thí nghiệm này chứng minh rõ ràng: **trong cùng điều kiện huấn luyện không dùng quality-assessment loss (`PQ/SQA-free`), ghép phức trực tiếp kiểu `V5-Base-CTF` gặp thất bại nặng trên Reverb**. Muốn khắc phục triệt để mà vẫn giữ kỷ luật PQ-free, cần giải quyết hai việc cùng lúc:
1. Biết **chính xác vùng nào cần gọi $S$** mà không cần nhãn suy hao (-> **Chương 4: Radar Mù Stage 1**).
2. **Tách riêng Biên độ và Pha** khi trộn + nới lỏng phạt phức cục bộ tại vùng $S$ hoạt động (-> **Chương 6 & 7**).

- **Ánh xạ mã nguồn:** `V5BaseCTFNet` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L531-L553); script train tại [v5_kaggle_train_ctf.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_ctf.py).

---

<a id="chuong-4"></a>
## Chương 4 — Chiếc Radar Mù Stage 1 (`StandaloneBlindUtilityNet` — 92.473 Params)

Làm sao một mạng nhỏ xíu (`92.473` tham số) có thể nhìn vào một đoạn nhạc chưa hề biết nhãn, rồi chỉ ra chuẩn xác: *"Ở giây thứ 2–4 trên dải 1–4 kHz này đang bị vang nặng hoặc mất sóng, $P$ không cứu nổi đâu, hãy gọi Teacher $S$ đi!"*?

Đó chính là nhiệm vụ của **Stage 1 (`V5-Stage1-U`)** theo **Giả thuyết H2**.

![Chiếc Radar Mù Stage 1 StandaloneBlindUtilityNet](figures/fig04_stage1_radar.svg)

### 4.1. Tại sao gọi là "Mù" và "Đứng Độc Lập"?

Trong `V4` trước đây, đầu dự đoán vang (`BlindReverbHead`) ăn bám vào **trạng thái ẩn $h$** của mạng chính (bảng tóm tắt nội bộ `(B, T, 24, 64)` do Encoder + `DualAxisBlock` tạo ra) và được train bằng nhãn `is_reverb` (1 hoặc 0). Nếu cho Radar đọc $h$, mạng $P$ lúc train có thể tự bẻ cong $h$ để "mớm bài" hoặc ăn gian.  
Sang `V5`, `StandaloneBlindUtilityNet` cắt đứt 100% dây liên hệ đó (tách chữ tiếng Anh: **`Standalone`** = đứng độc lập khỏi $h$; **`Blind`** = mù nhãn & mù PQ; **`Utility`** = chấm điểm lợi ích chọn $S$ chứ không đoán tên lỗi):
1. **ZERO nhãn suy hao:** Không hề có nhãn `reverb`, `clip`, `bright` ở đầu vào hay hàm loss.
2. **ZERO backbone state $h$:** Chỉ nhìn duy nhất 28 con số vật lý trích trực tiếp từ sóng đầu vào $(x_{\text{in}}, s_{\text{in}})$ và STFT $(Z_x, Z_s)$.
3. **Train xong -> Đóng băng vĩnh viễn (`requires_grad = False`):** Khi sang Stage 2, bộ khung $P$ không thể sửa lại Radar để "ăn gian".

### 4.2. Bí quyết phát hiện phi tuyến bằng "Phổ Điều Chế Hai Thang Thời Gian" (Nyquist-Safe)

Hãy nhìn phần trên của **Hình 4**:
- Ở bản nhạc khô sạch, mỗi tiếng trống/guitar gõ xuống là đường bao biên độ (envelope) vọt lên rồi rơi xuống dứt khoát (**đường bao sắc nét**).
- Khi dính **Reverb**, âm thanh cũ ngân dài tràn sang âm thanh mới làm đường bao bị nhòe phẳng đi — **các dao động nhanh (`10–80 Hz`) và chậm (`0.5–10 Hz`) của đường bao bị mất độ tương phản**!
- Khi bị **Severe Clipping** hoặc **Missing detail**, đường bao và cấu trúc phổ cũng biến dạng mạnh so với bản sạch $c$, trong khi Teacher $S$ tái tạo lại được nhịp điều chế gần với $c$ hơn.

Để đo chính xác dao động của đường bao mà không bị **lỗi gập tần số (Aliasing / vi phạm định lý Nyquist)** — một lỗi kỹ thuật phổ biến nếu lạm dụng STFT cửa sổ quá thưa — `V5` tính qua 2 đường riêng rẽ trên 4 dải `BANDS_4`:

1. **`high_mod` (`10–80 Hz`, cửa sổ `0.5s`):** Trích bằng `STFT(n_fft=256, hop=64)` tại [v4_8_phase_utility.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_8_phase_utility.py#L62-L82). Tần số lấy mẫu đường bao là $f_{\text{env}} = 44100/64 = 689.06\text{ Hz} \Rightarrow \text{Nyquist} = 344.53\text{ Hz} \gg 80\text{ Hz}$ (`36` bin thật, độ phân giải $\Delta f \approx 2\text{ Hz}$).
2. **`low_mod_2s` (`0.5–10 Hz`, cửa sổ ngữ cảnh `2.0s`):** Trích qua `STFT(n_fft=1024, hop=512)` trong `compute_low_mod_2s_targets` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L111-L164). Tần số đường bao là $f_{\text{env}} = 44100/512 = 86.13\text{ Hz} \Rightarrow \text{Nyquist} = 43.07\text{ Hz} \gg 10\text{ Hz}$ (`20` bin thật, độ phân giải $\Delta f \approx 0.5\text{ Hz}$).

### 4.3. Đích học Phản Thực Tế (*Counterfactual Utility Target*)

Lúc train Stage 1 trên tập Train (nơi ta có bản sạch tham chiếu $c$), ta đặt ra một câu hỏi **phản thực tế**:  
*"Giữa giữ nguyên sóng đầu vào $P = x$ và dùng bản sửa của Teacher $S$, bên nào có phổ điều chế giống bản sạch $c$ hơn tại ô cửa sổ $0.5\text{s}$ thứ $w$ và dải tần $b$?"*

- Gọi khoảng cách tới bản sạch $c$ là:
  $$d_P = d_{\text{hm}}(x, c) + 0.5\, d_{\text{lm}}(x, c), \qquad d_S = d_{\text{hm}}(S, c) + 0.5\, d_{\text{lm}}(S, c)$$
- Độ chênh lệch tương đối $s_{\text{rel}}(w, b) \in [-1, +1]$ và xác suất đích $u^*(w, b) \in (0, 1)$ được tính bởi:
  $$s_{\text{rel}}(w, b) = \frac{d_P - d_S}{d_P + d_S + 10^{-8}}, \qquad u^*(w, b) = \sigma\!\left(\frac{s_{\text{rel}}(w, b)}{0.08}\right)$$

- **Tại sao phải chia cho tổng $(d_P + d_S)$ rồi chia tiếp cho `0.08` trước khi qua `Sigmoid`?**
  - Chia cho tổng $(d_P + d_S)$ biến hiệu số thành **tỷ lệ phần trăm tương đối** nằm gọn trong `[-1, +1]`, không bị phụ thuộc đoạn nhạc to hay nhỏ.
  - Chia thêm cho `0.08` (phóng đại độ dốc gấp `12,5×`) giúp Radar **quyết đoán** thay vì lơ lửng quanh `0.5`: ví dụ bài Reverb có `d_P = 0.90, d_S = 0.30` $\Rightarrow s_{\text{rel}} = +0.50 \Rightarrow \sigma(0.50/0.08) = \mathbf{0.998}$ (gọi $S$!); còn bài EQ nhẹ có `d_P = 0.20, d_S = 0.40` $\Rightarrow s_{\text{rel}} = -0.33 \Rightarrow \sigma(-0.33/0.08) = \mathbf{0.015}$ (giữ $P$!).
  - *(Lưu ý phân biệt `u*` và `u_eff`: **`u*`** là "đáp án mẫu" tính từ bản sạch $c$ chỉ dùng lúc train Stage 1; còn **`u_eff`** là van điều khiển thực tế do Stage 1 tự đoán ra khi không có $c$, đã trải lên STFT và cắt qua vùng chết `[0.25, 0.57]`).*

### 4.4. 28 Đặc trưng mù & Kiến trúc 4 trạm của `StandaloneBlindUtilityNet`

Phần lớn trong **28 đặc trưng** này đều là thước đo kinh điển của ngành Xử lý Âm thanh / Audio Mastering (`Modulation Spectrum`, `Crest Factor`, `Spectral Flatness`, `Spectral Flux`, `Mid/Side Ratio`, `Phase Decorrelation`), kết hợp thêm mẹo bắt clipping `flat2_cue`, trích hoàn toàn từ cặp $(x, s)$ trong mỗi ô $(0.5\text{s}, 4\text{ dải})$:
- **10 cues vật lý trực giác:** độ lệch `high_mod_xs`, độ lệch `low_mod_2s_xs`, chênh lệch crest factor (`crest_diff_xs`), tỷ số log năng lượng (`log_e_ratio_xs`), mức mất đồng bộ pha `phase_decorr_xs = 1 - cos`, **chỉ báo cắt đỉnh `flat2_cue`** (đếm các cặp mẫu liên tiếp nằm phẳng lì gần đỉnh sóng để bắt lỗi clipping mà không cần nhãn!), chênh lệch độ phẳng phổ `spec_flatness_diff_xs`, chênh lệch biến thiên phổ `flux_diff_xs`, chênh lệch tỷ số Side/Mid `ms_ratio_diff_xs`, và độ to `log_rms_x_b`.
- **18 thống kê phổ mịn:** Lấy 6 chỉ số (`log_mag_x`, `log_mag_s`, `log_diff`, `std_x`, `std_s`, `phase_cos`) trên 24 dải tâm âm học rồi gộp về 3 sub-band cho mỗi dải lớn (`6 × 3 = 18`).

Kiến trúc xử lý `28` đặc trưng đó đi qua **4 trạm**:
1. **Trạm 1 (`LayerNorm(28) → Linear(28, 64) → GELU`):** Chuẩn hóa 28 con số về cùng thang đo rồi chiếu thành 64 chiều cho mỗi ô.
2. **Trạm 2 (`Conv1d(k=3, d=1) → Conv1d(k=3, d=2)`):** Trượt dọc trục thời gian. Vì lớp 1 đã gộp `[t-1, t, t+1]` vào từng ô, nên khi lớp 2 lấy `[t-2, t, t+2]` thì vùng nhìn chạm tới **`t-3..t+3` (`3,5 giây`)** — tạo thành **hình chuông gối đầu liên tục** thay vì nhảy cóc `d=3` dễ tạo 3 cụm rời rạc và chạm lề padding trên clip train `4,0s`.
3. **Trạm 3 (`Band-Mix Linear(256 → 256)`):** Nối đuôi 4 vector `64` chiều của 4 dải tần thành 1 hàng `256` số rồi nhân ma trận đầy đủ để **4 dải bass/mid/high/air trao đổi thông tin với nhau**.
4. **Trạm 4 (`Linear(64, 1) → Sigmoid`):** Xuất ra điểm `u_wb (B, W, 4)` rồi nội suy lên ma trận `Z`.

**Thành tích thật trên `Pilot Val (560 clips)`:** Dù hoàn toàn mù nhãn suy hao và mù PQ, Stage-1 đạt **`AUROC Reverb = 0.9788`**, **`AUROC Missing = 0.9274`**, **`AUROC Severe Clipping = 0.9368`**, và tỷ lệ báo động giả trên nhạc tuyến tính/nén là **`0.0% / 0.0%`** ([summary.json](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/summary.json)).

- **Ánh xạ mã nguồn:** `compute_v5_counterfactual_targets`, `extract_standalone_blind_features`, `StandaloneBlindUtilityNet` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L168-L514).

---

<a id="chuong-5"></a>
## Chương 5 — Giải Phẫu Toàn Bộ Mạng `V5BlindRouteNet` (2.045.567 Params)

Bây giờ hãy ghép Stage 1 vừa học vào toàn bộ cỗ máy `V5BlindRouteNet`. Tổng số tham số là **`2.045.567`** (`1.953.094` trainable ở nhánh $P$ + `92.473` frozen ở Radar Mù) — nhỏ hơn SonicMaster gốc hàng trăm lần!

![Sơ đồ kiến trúc toàn bộ V5BlindRouteNet](figures/fig05_v5_architecture.svg)

### 5.1. Luồng Trên: Nhánh $P$ Phục Hồi Phổ Phức (`1.953.094` tham số trainable)

Nhiệm vụ của luồng trên là sửa mọi lỗi EQ, âm sắc, âm lượng, độ rộng stereo và giữ từng vi-giây pha cho thật khớp. Gồm 3 tầng:

1. **`PsychoacousticBandEncoder` (`553.824` params):**
   - Nhận `Zc_x`, `Zc_s` (STFT đã nén lũy thừa `0.3` để nhìn rõ chi tiết nhỏ, trong khi bộ trộn cuối vẫn giữ `Z_x, Z_s` tuyến tính chưa nén để xuất sóng chuẩn) và `raw_stats` (`[log(rms_x), log(rms_s), gain_db_norm]` từ `compute_track_norm`, giúp mạng không quên độ to gốc sau chuẩn hóa).
   - Chia `1.025` bin thành **24 dải tâm âm học**, chuẩn hóa theo RMS từng dải, tính thêm độ lệch năng lượng và độ lệch Side/Mid giữa $S$ và $x$, rồi chiếu mỗi dải vào một vector nhúng `64` chiều -> tensor `h` shape `(B, T, 24, 64)`.
2. **`4 × DualAxisBlock` (`433.152` params):** Tensor `h` giữ nguyên hình dạng `(B, T, 24, 64)` nhưng nội dung bên trong được làm giàu dần qua 4 khối nối tiếp, mỗi khối xoay qua 3 bước kèm 3 đường tắt `Residual` (`h = h + lớp_mới`, khác hoàn toàn với `r_ms` ở Decoder):
   - **Trục Tần số (`Cross-Band Self-Attention`, 4 heads):** Khác với `Linear` cố định ở Stage 1, 24 dải dùng cơ chế **Query (`Q`) – Key (`K`) – Value (`V`)** để tự tính trọng số chú ý động tùy theo từng bài nhạc (dải trung tự hỏi dải treble xem có đang bị chói không). `4 heads` chia `64` chiều thành `4 × 16` để soi song song 4 góc nhìn (`boom`, `bright`, `vocal`, `stereo`).
   - **Trục Thời gian (`Temporal BiGRU`):** Đọc chuỗi thời gian `T` từ đầu đến cuối (`0 → T`) và ngược lại (`T → 0`), giúp mỗi lát cắt `11,6 ms` mang theo ký ức nhịp phách trước–sau để phân biệt nốt ngân thật với đuôi vang giả.
   - **Khối `FFN` (`64 → 256 → GELU → 64`):** Hàm `GELU` bẻ cong phi tuyến đóng vai trò như hàng trăm công tắc *"NẾU... THÌ..."* (vì không có `GELU` thì nhiều lớp `Linear` nhân lại cũng chỉ bằng 1 phép tuyến tính), mở ra `256` nơ-ron suy luận trước khi nén về `64` chiều.
3. **`MF7 BlindRoute Decoder` (`966.094` params):** Từ biểu diễn `h` đã thông minh sau 4 block, sinh ra 4 thứ:
   - **`dW0` (lọc `2×2` phức tại khung hiện tại $k=0$):** Cho phép trộn chéo giữa kênh Mid và Side trong cùng một bin tần số -> sửa trực tiếp cân bằng EQ lẫn độ rộng Stereo.
   - **`dwk` (6 tap đa khung `k ∈ {-5, -4, -3, -2, -1, +1}`):** Cộng thêm phần lọc từ các khung lân cận (`-58 ms` đến `+11.6 ms`) -> tạo thành sóng đã lọc của $P$ gọi là **`F_w`**.
   - **`g_ms` (gate nền 2 kênh M/S):** Khởi tạo `gate_bias_init = -3.5` (tức $\sigma(-3.5) \approx 0.029$) — mặc định gần như đóng, chỉ hé mở nhẹ khi nhánh $P$ tự thấy cần chút hỗ trợ ở chỗ cực nhỏ.
   - **`r_ms` (residual phức cộng thêm):** Vì `F_w` chỉ là phép **nhân** (`W × Z_x`, nếu `Z_x ≈ 0` tại ô nào đó thì nhân mấy cũng ra `0`), `r_ms` là phần bù **cộng thẳng** (`0.5 · r_ms`) do Decoder sinh ra để vá nhẹ khe hở chi tiết và chỉnh tinh pha vi mô cho nhánh $P$.
   - Và **`gamma_band_logits` (24 số thực):** học trần biên độ riêng cho từng dải tần trong 24 dải (xem Chương 6).

### 5.2. Luồng Dưới: Radar Mù Đóng Băng & Nội Suy Mượt Lên Lưới STFT

1. Cặp tín hiệu đầu vào `(x_in, s_in, z_x, z_s)` đi qua `extract_standalone_blind_features` -> `(B, W, 4, 28)`.
2. Đưa vào `self.utility_net` (đã khóa `eval()` và `requires_grad_(False)`) -> ra bản đồ thô `u_wb` có kích thước `(B, W, 4)` (mỗi ô `0.5s × 4 macro-band`).
3. **`upsample_gate_to_stft`:** Không để nhảy bậc thô ráp giữa 4 dải và các cửa sổ `0.5s` (nếu nhảy bậc sẽ nghe tiếng "khực" khi đóng mở gate!), V5 nhân bản 4 dải ra `1.025` bin rồi **làm mượt 3 lần (`avg_pool1d(kernel=5)`)** theo chiều tần số và nội suy tuyến tính (`bilinear`) theo chiều thời gian -> cho ra bản đồ mịn `u_loc` shape `(B, 1, 1025, T)`.

### 5.3. Chạy trên cả bài dài (`forward_track`): Cửa sổ trượt 8.0s & Cân bằng RMS mù

Lúc train, GPU học trên các đoạn cắt dài `4.0 giây`. Nhưng khi chấm trên `Dev 280` (`30 giây`) hoặc bài hát dài (`3–4 phút`), `V5BlindRouteNet.forward_track` làm 2 bước:
1. Cắt bài dài thành các đoạn `chunk_sec = 8.0s`, chồng lấn `50%` (trượt mỗi `4.0s`) và ghép lại bằng cửa sổ **Hann Overlap-Add (OLA)** mượt mà.
2. **Khớp âm lượng mù theo Teacher:** Ở 4 dòng cuối [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L784-L788), tổng đầu ra được nhân hệ số `rms_s / rms_y`. Nhờ đó volume đầu ra bám theo Teacher $S$ mà không cần đoán nhãn `volume`! Và mọi lần kiểm tra `forward_normalized` vs `forward_track` trên đoạn `8.0s` đều đạt sai số tối đa **`0.000e+00` (`parity = 0.0`)**.

- **Ánh xạ mã nguồn:** `PsychoacousticBandEncoder`, `DualAxisBlock`, `BAND_WIDTHS` tại [v4_models.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_models.py#L105-L234); `upsample_gate_to_stft` tại [v4_8_phase_utility.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_8_phase_utility.py#L298-L326); `V5BlindRouteNet._decode_blind_route` & `forward_track` tại [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L556-L789).

---

<a id="chuong-6"></a>
## Chương 6 — Định Tuyến Tách 3 Ngả, Vùng Chết `[0.25, 0.57]` & Trần Biên Độ `γ(f)`

Đây chính là **"trái tim"** giúp `V5-BlindRoute-v3` thoát khỏi cú sụp đổ của `V5-Base-CTF` và đạt `15/15` Guard PASS.

### 6.1. Vùng Chết (Deadzone) Hiệu Chỉnh Theo Phân Vị Không Nhãn `[0.25, 0.57]`

Đầu ra xác suất thô $u_{\text{loc}}(t, f) \in (0, 1)$ của Stage 1 không bao giờ bằng `0.000` tuyệt đối (trên nhạc sạch nó vẫn dao động khoảng `0.05–0.22`). Nếu đem thẳng $u_{\text{loc}}$ đi trộn Teacher $S$, các bài sạch cũng bị dính `10%–20%` pha trôi của Diffusion!

Giải pháp là cho $u_{\text{loc}}$ đi qua một chiếc **"Ngưỡng Cửa Thông Minh" (Deadzone)**:

$$u_{\text{eff}}(t, f) = \operatorname{clip}\!\left(\frac{u_{\text{loc}}(t, f) - u_{\text{lo}}}{u_{\text{hi}} - u_{\text{lo}}},\; 0.0,\; 1.0\right)$$

![Vùng chết Deadzone và Trần biên độ Gamma thật từ checkpoint](figures/fig07_deadzone_and_gamma.svg)

Hãy nhìn **Hình 7A** bên trái (với `u_lo = 0.25, u_hi = 0.57`, mẫu số `0.32`):
- **Thử 3 con số thật để hiểu công thức:**
  - Nhạc sạch (`u_loc = 0.15`): `(0.15 - 0.25) / 0.32 = -0.31` $\xrightarrow{\text{clip}}$ **`u_eff = 0.0`** (đóng kín cửa bảo vệ $P$!).
  - Vang vừa (`u_loc = 0.41`): `(0.41 - 0.25) / 0.32 = 0.50` $\rightarrow$ **`u_eff = 0.50`** (mở `50%`).
  - Reverb nặng (`u_loc = 0.70`): `(0.70 - 0.25) / 0.32 = 1.41` $\xrightarrow{\text{clip}}$ **`u_eff = 1.0`** (mở hết cỡ cho $S$!).
- **Ý nghĩa của `p50` và `p85`:** Khi xếp toàn bộ điểm `u_wb` trên `Pilot Val (560 clips)` từ nhỏ đến lớn (không dùng nhãn!), **`p50 = 0.2404`** là mốc giữa (`50%` số ô thấp nhất nằm dưới `0.24`), còn **`p85 = 0.5656`** là mốc `85%` (top `15%` ô nặng nhất nằm trên `0.5656`). Đặt `[u_lo, u_hi] = [0.25, 0.57]` thay cho ngưỡng cảm tính `[0.25, 0.75]` ở `v1/v2` lập tức giải phóng hoàn toàn vùng reverb (`Rev u_eff = 0.6071`).

### 6.2. Trần Biên Độ `γ(f)` Học Theo 24 Dải Tần Số

Nói đơn giản nhất: **`γ(f)` chính là tỷ lệ tối đa được phép trộn biên độ của `S` vào ở từng dải tần** (tối đa `0.90` để luôn chừa lại ít nhất `10%` của `P`), còn `u_eff` đóng vai trò như "tay vặn van" kéo từ `0` lên đến đúng mức trần `γ(f)` đó qua phép nhân `u_eff · γ(f)`.

Trong code, `gamma_band_logits` chỉ là một vector gồm đúng `24` tham số thực `nn.Parameter` (8 dải trầm khởi tạo `0.0 → γ=0.45`, 16 dải cao khởi tạo `1.2657 → γ=0.70`) được train cùng Stage 2 với tốc độ học nhanh gấp 5 lần (`lr×5`) qua gradient của `MultiResSTFT`, `MelKL`, `MultiBandSpectralRatio`. Hãy nhìn **Hình 7B** bên phải — đây là **24 con số thật đọc trực tiếp từ `v5_blind_route_v3/best.pt`**:
- **8 dải trầm (`b0..b7`, `0–1 kHz`):** `0.489, 0.662, 0.546, 0.563, 0.544, 0.532, 0.532, 0.554` (giữ vừa phải ~0.53–0.66).
- **14 dải trung & cao (`b8..b21`, `1–12 kHz`):** `0.731, 0.674, 0.688, 0.637, 0.615, 0.708, 0.798, 0.766, 0.644, 0.697, 0.752, 0.723, 0.703, 0.829` — **tự động học tăng mạnh (`0.615–0.829`)** vì đây là vùng tiếng hát và vang phòng nằm nhiều nhất!
- **2 dải cận Nyquist (`b22..b23`, `~15.4–22.05 kHz`):** **`0.1911` và `0.2049`!** Mạng tự nhận ra ở tần số siêu cao này, đầu ra của Diffusion $S$ hay có sạn/chói nên **tự động hạ trần xuống còn ~0.20** để chặn lỗi `bright` mà không cần một dòng nhãn `bright` nào!

### 6.3. Cơ Chế Định Tuyến Tách 3 Ngả (*Decoupled Routing*)

Bây giờ, $u_{\text{eff}}(t, f)$ điều khiển cùng lúc **3 ngả độc lập** ([v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L694-L713)):

![Định tuyến tách 3 ngả Decoupled Routing](figures/fig08_decoupled_routing.svg)

1. **Ngả 1 — Trộn Biên Độ ($|Z|$):**
   $$g_{m,\text{eff}} = g_{\text{ms}} + u_{\text{eff}} \cdot \gamma(f) \cdot (1 - g_{\text{ms}})$$
   $$|Z|_{\text{fused}} = (1 - g_{m,\text{eff}}) |F_w| + g_{m,\text{eff}} |Z_S|$$
   Đây là trung bình có trọng số (tổng 2 hệ số luôn là `100%`) giữa độ to của `P` (`|F_w|`) và độ to của `S` (`|Z_S|`): nếu `gm_eff = 0.05` (bài sạch) thì lấy `95% |F_w| + 5% |Z_S|`; nếu `gm_eff = 0.80` (Reverb nặng) thì lấy `20% |F_w| + 80% |Z_S|`. Vì độ lớn luôn dương ($\ge 0$), phép cộng này **không bao giờ triệt tiêu lẫn nhau**.

2. **Ngả 2 — Trộn & Chuẩn Hóa Pha Đơn Vị ($u$):**
   $$u_P = \frac{F_w}{|F_w|}, \qquad u_S = \frac{Z_S}{|Z_S|}$$
   $$u_{\text{mix}} = (1 - u_{\text{eff}}) u_P + u_{\text{eff}} u_S, \qquad \hat{u} = \frac{u_{\text{mix}}}{\sqrt{|u_{\text{mix}}|^2 + 10^{-6}}}$$
   Nhìn vòng tròn trong **Hình 8**: Dù hai vector hướng lệch góc, phép chia chuẩn hóa $\hat{u}$ **kéo mũi tên trở lại đúng vòng tròn bán kính 1.0**, nên năng lượng không bị hụt! *(Lưu ý toán học tinh tế: trong trường hợp cực đoan hai pha đối nhau $180^\circ$ và $u_{\text{eff}} = 0.5$, tử số $u_{\text{mix}} \to 0$ sẽ tạo điểm kỳ dị $0/\epsilon$; vì vậy trong Giai đoạn B của [PLAN_HYBRID_V5_FINAL.md](file:///d:/SonicMaster_Reproducing/PLAN_HYBRID_V5_FINAL.md) có thí nghiệm đối chứng thêm phép nội suy pha tròn theo cung ngắn nhất `Circular Phase Interp` để xử lý triệt để trường hợp này).*

3. **Ngả 3 — Thu Hồi Residual ($r_g$) & Tổng Hợp:**
   $$r_g = 1 - u_{\text{eff}}, \qquad \hat{Z} = |Z|_{\text{fused}} \cdot \hat{u} + 0.5 \cdot r_g \cdot r_{\text{ms}}$$
   Ở vùng sạch ($u_{\text{eff}} = 0 \Rightarrow r_g = 1$), `r_ms` bật `100%` để bù chi tiết cho bộ lọc nhân `F_w`. Nhưng khi $u_{\text{eff}} \to 1$, $r_g \to 0$: tắt sạch nhánh `r_ms` (vốn tính theo pha của đầu vào cũ $Z_x$) để $P$ không đắp nhầm sai lệch pha lên vùng $S$ vừa tái tạo! Cuối cùng `istft_ms` + `ms_to_lr` đưa $\hat{Z}$ về sóng stereo 44.1 kHz.

> **Kiểm chứng thực nghiệm (`Pilot Val 560`):** Nếu ai đó tách pha và biên độ theo hướng ngược đời (lấy Pha của $S$ nhưng lại giữ Biên độ của $P$, gọi là `A2_SphPmag`), STFT sẽ bị mất nhất quán nặng nhất (`inconsistency = 0.3169` trên `Reverb` so với `0.1032` của định tuyến đồng bộ `A3`) và chất lượng Reverb tệ nhất bảng (`mean_D = 1.1246`). Điều này chứng minh **Pha và Biên độ bắt buộc phải định tuyến đồng bộ qua cùng bản đồ $u_{\text{eff}}$**.

---

<a id="chuong-7"></a>
## Chương 7 — Nghệ Thuật Dạy Mạng: Hàm Mất Mát & Tiến Hóa `v1 → v2 → v3 → Iter1`

Có kiến trúc tốt rồi, làm sao **dạy** mạng đạt được sự cân bằng hoàn hảo mà vẫn giữ `0` nhãn suy hao và `0` PQ?

![Bản đồ hàm mất mát và lịch trình 20 epochs](figures/fig09_losses_and_schedule.svg)

### 7.1. Hai nhóm Hàm Mất Mát & Bước ngoặt `Counterfactual Utility-Weighted Complex Loss`

Nhìn vào **Hình 9**, toàn bộ hàm loss lúc train Stage 2 chia thành 2 phe rõ rệt:

- **Phe 1 — Không nhạy pha (chấm độ hay âm sắc & cấu trúc năng lượng — giữ 100% trọng số ở mọi nơi):**
  1. `MultiResSTFTLoss` ($\times 1.00$): So biên độ STFT ở nhiều cỡ cửa sổ -> ép khử vang sạch sẽ.
  2. `MelKLLoss` ($\times 0.25$): So phân bố năng lượng Mel -> giữ chỉ số `KL×1000` cực thấp.
  3. `ModSpecLoss` ($\times 0.25$): So phổ điều chế đường bao -> chống nhòe vang, giữ lực trống (`punch`).
  4. `MultiBandSpectralRatioLoss` ($\times 0.40$): So tỷ lệ năng lượng 6 dải `EQ_BANDS_6` (cả tuyến tính và log) -> giữ cân bằng âm sắc.
  5. **Stereo M/S Loss $l_{\text{ms}}$ ($\times 0.75$ từ Epoch 6):** Ép tỷ số $\text{RMS}(\text{Side}) / \text{RMS}(\text{Mid})$ của đầu ra khớp với bản sạch -> bảo vệ độ rộng stereo.

- **Phe 2 — Loss tái tạo phức nhạy pha (nới lỏng theo lợi ích phản thực tế):**
  - Ở `v1` và `v2`, chúng tôi giảm loss phức `CompComplex L1` theo **1 con số trung bình cả đoạn** ($1 - \bar{u}_{\text{eff,clip}}$). Hậu quả: một đoạn nửa vang nửa sạch sẽ chia sai mức phạt!
  - Sang **`v3`**, ta thay bằng **`LocalUtilityComplexLoss` ($\eta = 0.8$ — *Counterfactual Utility-Weighted Complex Loss*)** ([v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py#L85-L108)):
    $$\mathcal{L}_{\text{comp}}^{\text{local}} = \operatorname{mean}\!\Big(\operatorname{clip}\big(1.0 - 0.8\,u_{\text{eff}}(t, f),\, 0,\, 1\big) \cdot \big|\mathcal{C}(\hat{Z}) - \mathcal{C}(Z_c)\big|\Big)$$
    - Tại ô sạch ($u_{\text{eff}} = 0$): trọng số $= 1.0 \Rightarrow$ giữ 100% lực ràng buộc pha–sóng cho $P$.
    - Tại ô vang ($u_{\text{eff}} = 1$): trọng số $= 0.2 \Rightarrow$ **giảm 80% lực phạt phức** (bao gồm cả lệch pha lẫn biến động phức vi mô, trong khi 4 loss biên độ ở Phe 1 vẫn giữ nguyên 100% ràng buộc âm sắc!).
    - **Chống gian lận gradient 100%:** `utility_net` đã đóng băng hoàn toàn suốt Stage 2 và trong code có `u_eff_tf.detach()`, nên mạng tuyệt đối không thể đẩy giả $u_{\text{eff}} \to 1$ để ăn gian giảm loss. Đồng thời vì không chia mẫu số theo clip, ngay cả clip 100% reverb trọng số vẫn giữ chuẩn `0.2`.

Lịch trình huấn luyện kéo dài **`20` epochs** (`batch_size = 12`, `4.0s` random crop, `lr = 5e-4`, riêng `gamma_band_logits` học nhanh gấp 5 lần `lr×5`):
- **Epoch 1–5 (`Warm-up`):** Chưa bật phạt `l_ms` và `l_g` để nhánh $P$ ổn định bộ lọc EQ trước.
- **Epoch 6–20 (`stage2_epoch = 6`):** Bật đầy đủ `l_ms = 0.75`, phạt gate nền `l_g = 0.002` và phạt trọng số lọc `l_w = 0.005`. Tổng thời gian train `V5-BlindRoute-v3` trên Kaggle GPU là **`6.483 giây` (~1.8 giờ)**!

### 7.2. Hành trình tiến hóa trên `Dev 280` (`N = 280`)

![Tiến hóa và đường biên Pareto trên Dev 280](figures/fig11_evolution_dev280.svg)

Mỗi bước từ `v1` đến `v3` đều xuất phát từ việc đọc bảng kiểm toán `15` Attribute Guards trên `Dev 280`:

| Hệ thống | Thay đổi chính | All SSIM ↑ | All KL×1000 ↓ | All PQ ↑ | All FAD ↓ | Rev PQ ↑ | Vi phạm Guard (`15`) |
|---|---|---:|---:|---:|---:|---:|---|
| `A0` (`SonicMaster`) | Teacher đóng băng | `0.6064` | `1.1064` | `7.6452` | `0.1674` | `7.5946` | — |
| `V5-Base-CTF` | Complex TF fusion không route | `0.8304` | `1.0802` | `7.2657` | `0.1502` | `6.7586` | `['bright', 'stereo', 'volume']` |
| `V5-BlindRoute v1` | `dz=[0.25,0.75]`, `λ_ms=0.45`, `s2=11` | `0.8247` | `0.9666` | `7.5020` | `0.1118` | `7.2528` | `['stereo']` (`0.12490`) |
| `V5-BlindRoute v2` | `λ_ms=0.75`, `s2=6`, `bias=-5.0`, `λ_g=0.005` | `0.8224` | `0.9856` | `7.5067` | `0.1088` | `7.2746` | `['bright']` (`0.00692`) |
| **`V5-BlindRoute v3`** *(Chốt)* | `dz=[0.25,0.57]`, `LocalComp η=0.8`, trả `bias=-3.5` | `0.8089` | `0.9932` | **`7.5737`** | **`0.1037`** | **`7.4051`** | **`[]` (15/15 PASS)** |
| `V5-BlindRoute Iter1` | Thử `V5IterUtilityNet` vòng 2 + `γ(x,s)` | **`0.8174`** | **`0.9520`** | `7.5372` | `0.1056` | `7.3213` | **`[]` (15/15 PASS)** |
| `V4-8 A1` *(mốc có nhãn)* | Dùng nhãn `reverb` ground-truth | `0.8220` | `0.9041` | `7.5820` | `0.1040` | `7.4006` | `[]` |

**Vì sao chọn `v3` làm bản chốt chính thức?**
- So với `V5-Base-CTF`, `v3` tăng **`+0.3080` All PQ**, tăng **`+0.6465` Reverb PQ**, giảm `-31%` FAD (`0.1502 -> 0.1037`) và sạch bóng mọi lỗi Guard (`3/15 -> 0/15`).
- So với `Teacher A0`, `v3` tăng **`+0.2025` SSIM**, giảm **`-38%` FAD**, giảm **`-0.1133` KL×1000**, và giữ `All PQ = 7.5737` sát `7.6452`.
- Thậm chí so với mốc **dùng nhãn Reverb (`V4-8 A1`)**, `v3` không dùng nhãn suy hao nhưng vẫn đạt hiệu năng **tương đương (`comparable`)** trên cùng split: **`All FAD (0.1037 vs 0.1040)`**, **`Reverb PQ (7.4051 vs 7.4006)`**, **`Reverb FAD (0.2355 vs 0.2548)`**, và **`Reverb MSD (0.3791 vs 0.3805)`**!
- *(Còn `Iter1` với `KL = 0.9520` tốt nhất V5 và `Clip FAD = 0.1185` được giữ làm nhánh bổ trợ để đối chiếu ở Phase 3).*

---

<a id="chuong-8"></a>
## Chương 8 — Chụp X-Quang Bộ Não `V5-BlindRoute-v3` Trên 2 Bài Nhạc Thật & Bản Đồ Code

Để không chỉ nói lý thuyết suông, chúng ta đã **nạp trực tiếp checkpoint thật** [best.pt](file:///d:/SonicMaster_Reproducing/artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt) và chạy qua **cùng một đoạn nhạc gốc `source_id = 1144328`** (giây `10.0s -> 18.0s`) trong `Dev 280`, nhưng bị làm hỏng theo 2 cách khác nhau hoàn toàn!

![Ảnh chụp X-quang bộ não V5-BlindRoute-v3 trên 2 đoạn nhạc thật Dev 280](figures/fig10_real_clips_v3.svg)

Hãy đọc các con số đo thật trong [real_examples_meta.json](file:///d:/SonicMaster_Reproducing/docs/v5_book/figures/real_examples_meta.json) (`parity = 0.0` cho cả hai bài):

| Chỉ số bên trong mạng | Bài A: `1144328_deg4` (**Reverb thật — `real`**) | Bài B: `1144328_deg1` (**EQ trầm — `boom`**) | Tỷ lệ tự động phân biệt |
|---|---:|---:|---|
| Radar thô trung bình (`u_loc_mean`) | `0.3795` | `0.0743` | gấp **5.1 lần** |
| Sau Deadzone `[0.25, 0.57]` (`u_eff_mean`) | **`0.4473`** | **`0.0076`** | gấp **58.5 lần** |
| Cổng trộn biên độ (`gm_eff_mean`) | **`0.4569`** | **`0.0304`** | gấp **15.0 lần** |
| Cổng nền Mid / Side (`g_mean_M / S`) | `0.4387 / 0.0942` | `0.0254 / 0.0281` | Bảo vệ Side cực khéo |

**Nhìn vào Hình 10, bạn sẽ thấy ngay điều kỳ diệu:**
- **Ở Hàng 1 (`1144328_deg4`, Reverb):** Bản đồ `u_eff` và `gm_eff` rực sáng màu xanh lá – vàng – đỏ ở vùng tần số thấp và trung (nơi tiếng vang đuôi đè lên nhạc), nhưng **dải siêu cao trên cùng lại tối màu xanh thẫm** chính nhờ 2 chốt $\gamma_{22}=0.191, \gamma_{23}=0.205$ chống chói!
- **Ở Hàng 2 (`1144328_deg1`, Boom EQ):** Dù là **cùng một bài nhạc y hệt**, chỉ vì suy hao là lệch EQ tuyến tính nên radar `u_loc` chỉ báo `0.0743`, qua Deadzone `0.25` bị ép xuống gần như **`0.0076`** -> toàn bộ bản đồ `u_eff` và `gm_eff` xanh thẫm gần bằng `0`! Mạng giữ trọn vẹn tay nghề của $P$ để cắt tiếng ù boom mà không cho phép $S$ làm biến dạng pha hay màu âm!

### Bản Đồ Mã Nguồn & Bước Tiếp Theo

| Vai trò | File liên quan |
|---|---|
| Lõi toán học, losses & kiến trúc V5 | [v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_core.py) |
| Khối Encoder, DualAxisBlock, Decoder nền | [v4_models.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_models.py) · [v4_losses.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_losses.py) |
| Helper Stage-1, `high_mod` & `upsample_gate_to_stft` | [v4_8_phase_utility.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v4_8_phase_utility.py) |
| Train Stage 1 & Stage 2 trên Kaggle | [v5_kaggle_train_stage1_u.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_stage1_u.py) · [v5_kaggle_train_blind_route.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_kaggle_train_blind_route.py) |
| Suy luận GPU & Unit Tests (`7/7 PASSED`) | [v5_infer_blind_route_dev_gpu.py](file:///d:/SonicMaster_Reproducing/scripts/extension/v5_infer_blind_route_dev_gpu.py) · [test_v5_core.py](file:///d:/SonicMaster_Reproducing/scripts/extension/tests/test_v5_core.py) |
| Báo cáo tổng hợp & Kế hoạch Phase 3 | [HYBRID_V5_REPORT.md](file:///d:/SonicMaster_Reproducing/HYBRID_V5_REPORT.md) · [PLAN_HYBRID_V5_FINAL.md](file:///d:/SonicMaster_Reproducing/PLAN_HYBRID_V5_FINAL.md) |

---

<a id="phu-luc"></a>
## Phụ Lục — Từ Điển Ký Hiệu & Thuật Ngữ A–Z

- **`A0` / `S` (Teacher):** Checkpoint chính thức của SonicMaster (`commit ab32b2d`), luôn đóng băng.
- **`BAND_WIDTHS` (24 dải):** Cách chia `1.025` bin STFT thành `24` dải tần từ hẹp ở bass đến rộng ở treble.
- **`Deadzone [0.25, 0.57]`:** Khoảng lọc ngưỡng cho $u_{\text{loc}}$; dưới `0.25` cắt về `0.0`, trên `0.57` mở tối đa `1.0`.
- **`dW0` & `dwk` (`MF7`):** Các bộ lọc phức `2×2` (tại khung `0` và `6` khung lân cận `{-5..-1, +1}`) tạo nên sóng phục hồi $F_w$ của nhánh $P$.
- **`FAD-CLAP` ↓:** Khoảng cách Fréchet giữa phân bố embedding âm thanh sinh ra và bản sạch (tính một lần trên toàn bộ tập gộp; **càng thấp càng tốt**).
- **`γ(f)` (`gamma_band`):** Đường cong trần biên độ tối đa `0.90` học riêng cho 24 dải tần, giới hạn tỷ lệ trộn $|Z_S|$ ngay cả khi $u_{\text{eff}} = 1$.
- **`g_ms` & `gm_eff`:** `g_ms` là cổng nền của $P$ (`bias = -3.5`); `gm_eff = g_ms + u_eff · γ(f) · (1 - g_ms)` là cổng trộn biên độ cuối cùng.
- **`Guard` (`15` Attribute Guards):** 15 thước kiểm định chống hỏng từng thuộc tính riêng lẻ (`bright`, `stereo`, `volume`, `clip`, `dark`, `mic`, `xband`, v.v.); mục tiêu bắt buộc là `0/15` vi phạm (`[]`).
- **`KL×1000` ↓:** Độ phân kỳ Kullback–Leibler giữa phổ Mel đầu ra và bản sạch (**càng thấp càng tốt**).
- **`LocalUtilityComplexLoss` ($\eta = 0.8$):** Loss L1 trên STFT phức nén lũy thừa, nhân với trọng số `clip(1 - 0.8 · u_eff(t,f), 0, 1)` để giảm 80% phạt pha ở nơi $S$ đang sửa vang/vỡ đỉnh.
- **`M / S` (Mid / Side):** Kênh Giữa `(L+R)/√2` và kênh Bên `(L-R)/√2`.
- **`P` (`F_w`):** Nhánh phục hồi trực tiếp trên STFT tuyến tính (`1,95M` params), giữ pha và sóng gốc cực tốt.
- **`PQ` ↑ (`Audiobox Aesthetics`):** Điểm đánh giá chất lượng cảm nhận tổng thể (**càng cao càng tốt**); tuyệt đối không dùng để tối ưu khi train V5.
- **`r_ms` & `r_g`:** Phần bù phức tinh chỉnh của nhánh $P$, bị tắt dần qua hệ số $r_g = 1 - u_{\text{eff}}$.
- **`SSIM` ↑:** Độ tương đồng cấu trúc phổ Mel giữa đầu ra và bản sạch (**càng cao càng tốt**).
- **`u_loc` & `u_eff`:** Xác suất thô từ Radar Mù Stage 1 sau khi nội suy lên lưới STFT (`u_loc`), và xác suất hiệu dụng sau Deadzone (`u_eff`).

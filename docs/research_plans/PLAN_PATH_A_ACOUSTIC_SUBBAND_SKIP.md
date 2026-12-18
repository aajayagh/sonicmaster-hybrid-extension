# Kế hoạch thử nghiệm Con đường A cho SonicMaster

**Bản thiết kế ngày 06/12/2026 · Trạng thái Path A: planned.** Mục tiêu là giữ chi tiết âm nhạc ở những vùng prompt không yêu cầu thay đổi, đồng thời duy trì khả năng khử vang, sửa clipping và thực hiện prompt của SonicMaster A0. Bước 0 xác nhận hệ tọa độ thời gian, latent và đường giải mã. Bước 1 thử một điểm chèn ở decoder, so sánh skip đặc trưng với skip theo băng âm học. Chỉ mở rộng mô hình khi kết quả đầu ra ủng hộ cơ chế đó.

## 1. Quyết định mà pilot cần trả lời

| Câu hỏi | Phép so chính | Bằng chứng quyết định |
|---|---|---|
| Skip có giữ được chi tiết gốc? | Cùng clip, prompt và latent, bật hoặc tắt skip | Sai số giảm trên vùng sạch và ngoài dải được yêu cầu sửa. No-op trên clean cho biết trần tái tạo. |
| Skip có làm hỏng phần A0 sửa đúng? | Cùng checkpoint, cùng latent, so skip ON với OFF | Reverb PQ/FAD, clip guard, sai số đuôi vang và lõi clipping. Báo cả khi SSIM toàn clip tăng. |
| Việc điều khiển từng băng có giá trị riêng? | Arm 2 với affine và gate riêng từng băng so với cùng Arm 2 dùng chung cả ba hệ số | Cải thiện trên waveform ở vùng ngoài dải, đồng thời giữ hướng và mức sửa trong dải. |
| Thành quả có đủ để thay V5? | A0, V5-BlindRoute v3 và các arm trên cùng Dev 280 | Bảng 15 guard và các ngưỡng mục 7, kèm chênh lệch theo cặp nguồn. |

Mốc **đã đo** trên Dev 280 là A0 đạt All SSIM **0.6064**, All PQ **7.6452**, Reverb PQ **7.5946**, Reverb FAD **0.2029**. V5-BlindRoute v3 lần lượt đạt **0.8089, 7.5737, 7.4051, 0.2355**. Mốc 0.546 trong Bảng 3 là SSIM của tín hiệu suy hao sau vòng VAE so với clean. Đo riêng vòng VAE trên clean ở Bước 0. [Bảng Dev và các biến thể V5](../../artifacts/10_extension/v5/oracle_b2_dev280/results_table.md) · [Bảng tái lập 7.000 clip](../reproduction/BAO_CAO_REPRODUCE_7000.md)

## 2. Dữ liệu, quyền sử dụng từng tập và đầu vào mô hình

| Tập | Kích thước dự kiến | Cách dùng |
|---|---:|---|
| Pilot Train | 400 nguồn, 2.800 clip suy hao | Fit adapter, thêm ví dụ identity lấy từ clean của chính các nguồn train. |
| Pilot Val | 80 nguồn, 560 clip | Chọn epoch bằng validation loss, chẩn đoán alignment, tạo bộ thử prompt và lỗi cục bộ theo danh sách cố định. |
| Dev 280 | 40 nguồn, 280 clip 30 giây | Chấm đồng loạt các checkpoint đã chọn. Reverb 106, Non-Reverb 174, Clip 48. Ghi rõ phần giao giữa Clip và Reverb. |
| Confirm lịch sử | 280 nguồn, 1.960 clip | V5 đã dùng tập này. Nếu chấm Path A, báo là so sánh trên tập xác nhận lịch sử. |
| Xác nhận độc lập | Khóa trước khi phát triển tiếp | Dành riêng một phần nguồn official validation, hoặc nguồn mới có clean và quyền sử dụng phù hợp. Khóa ID, RIR, prompt, seed và tiêu chí trước khi xem kết quả. |

Đọc các khóa trong phần `pilot` của manifest. Tên `test_sources` ở đây chỉ Dev 280. Kiểm giao theo **source ID** và kiểm bản âm thanh trùng bằng hash khi có thể. Với clip có chung clean, chỉ đếm một lần mỗi nguồn trong phép đo clean no-op. Truy ngược audio 30 giây và tọa độ crop từ manifest. Cache V5 chỉ chứa crop 5 giây cần được nối lại với bản nguồn đầy đủ trước khi sinh latent A0. [Manifest chia nguồn](../../artifacts/10_extension/v4/pilot_splits.json) · [Lịch sử sử dụng Confirm](../methods/v5/PLAN_HYBRID_V5_FINAL.md)

Đầu vào lúc suy luận gồm waveform suy hao stereo `x`, prompt qua teacher, `z_x = Enc(x).mode()` và `z_s` do flow trả về. Clean `c` chỉ đi vào loss, nhánh identity và phép chấm. Metadata loại lỗi chỉ dùng để tạo benchmark có kiểm soát và phân nhóm báo cáo. Backbone, VAE, Flan-T5 ở chế độ eval và đóng băng tham số. Giữ đường gradient từ đầu ra đến từng adapter.

## 3. Bước 0 xác nhận hệ thời gian và cache A0

### 0.1 Khóa đường suy luận và kiểm một clip

1. Dùng manifest chính thức, clip stereo 44.100 Hz, 1.323.000 mẫu, prompt đúng hàng dữ liệu. Ghi SHA-256 của waveform, checkpoint, config và revision VAE. Ghi phiên bản thư viện, GPU, TF32, dtype, seed, solver, guidance và cách xuất PCM. Dùng cấu hình A0 đã tái lập gồm Euler 10 bước, guidance 1 và seed 0.
2. Chạy encode trên đủ 1.323.000 mẫu. Đưa `z_x.transpose(1, 2)` vào flow. Cache đầu ra ngay trước lệnh decode theo layout `[B,64,T]`. Trước tiên dùng fp32. Đối chiếu với WAV A0 sau cùng clamp, cùng subtype và cùng số mẫu. Đo thêm max absolute error và RMS trước lượng tử hóa khi có float tham chiếu. [Mã cache latent có sẵn](../../scripts/research_pilots/decoder_mixed_latent_pilot.py) · [Đường sinh WAV A0](../../kaggle_pipeline/06_discovery70/inference70_gpu.py)
3. Xác nhận `z_x` và `z_s` có 645 frame, đầu ra có 1.320.960 mẫu. Chạy nhánh decode nguyên bản và nhánh đã gắn adapter khởi tạo zero trên **cùng tensor** trong cùng chế độ tính. Yêu cầu sai khác cực đại bằng 0 ở phép thử fp32 xác định. Nếu WAV lưu cũ khác, truy seed, prompt, checkpoint, TF32, clamp và PCM theo thứ tự. Ghi chênh lệch do xuất file riêng với sai lệch của decoder.

### 0.2 Đo shape, gốc thời gian và biên crop

Gắn hook sau các tầng sau. Mỗi hàng lưu tên module, dtype, shape thật, stride tích lũy và mốc mẫu đầu tiên của khoảng đưa vào so sánh. Bảng là dự đoán kiến trúc cho clip 30 giây.

| Encoder ↔ decoder | C | T encoder | T decoder | Phần dư theo đơn vị của tầng |
|---|---:|---:|---:|---:|
| conv1 ↔ block[4] | 128 | 1.323.000 | 1.320.960 | 2.040 |
| block[0] ↔ block[3] | 128 | 661.500 | 660.480 | 1.020 |
| block[1] ↔ block[2] | 256 | 165.375 | 165.120 | 255 |
| block[2] ↔ block[1] | 512 | 41.343 | 41.280 | 63 |
| block[3] ↔ block[0] | 1.024 | 5.167 | 5.160 | 7 |
| block[4] ↔ conv1 | 2.048 | 645 | 645 | 0 |

**Đo độ trễ theo ba cách.**

1. Đặt burst băng rộng, burst cao tần và xung vào tín hiệu nền đã biết, ở giữa clip và gần hai biên. Thử các offset 0, 1, 2, 4, 512, 1.024, 2.047 mẫu trong một hop. Lấy hiệu đáp ứng có và không có burst. Tại mỗi tầng, dùng năng lượng qua kênh để xác định vùng đáp ứng, ghi đỉnh và trọng tâm theo tọa độ mẫu đầu vào. Encoder và decoder có cơ sở kênh khác nhau nên việc ghép trực tiếp hai kênh cùng chỉ số dễ cho lag giả.
2. Với nhạc thật, đo tương quan chéo chuẩn hóa giữa từng kênh của `x` và `Dec(z_x)` trên phần giao. Định nghĩa lag dương khi đầu ra trễ. Quét thô đến ±1 hop để phát hiện sai mốc lớn, rồi đo chi tiết từng mẫu quanh đỉnh. Báo theo cửa sổ, kênh, dải tần, độ cao đỉnh và độ phân biệt với đỉnh kế tiếp. Mẫu tuần hoàn, im lặng hoặc đỉnh mơ hồ được đếm riêng. Kiểm dấu của thuật toán bằng một tín hiệu dịch nhân tạo có độ trễ biết trước.
3. Lấy crop bắt đầu tại `k × 2048`, thêm context hai phía, so tâm crop với kết quả chạy đủ 30 giây. Kiểm cả `h_enc`, `s₀` và sáu băng âm học trước/sau khi ghép mẫu chẵn/lẻ. Tăng context cho đến khi sai số ở tâm crop đạt mức sai số chạy lặp đã ghi. Lưu số hop context, padding biên và quy tắc ánh xạ frame STFT ↔ mẫu ↔ frame latent. Pilot cũ cắt hai hop **cả dự đoán và target** để bỏ biên của crop. [Cách tạo crop cũ](../../scripts/research_pilots/decoder_mixed_latent_pilot.py)

**Điều kiện qua.** Chốt một quy tắc ánh xạ có thể tái hiện trên burst và cửa sổ nhạc đáng tin cậy. Nếu cùng gốc thời gian, dùng phần giao bắt đầu tại mẫu 0 và cắt đuôi encoder theo từng tầng. Chỉ bù offset cố định khi có bằng chứng về độ trễ hệ thống và quy tắc còn đúng trên nguồn khác. Không dịch theo từng clip để tối đa hóa điểm so với clean. Nếu một scale còn mơ hồ, giữ scale đó ngoài pilot và ghi lý do. Xác nhận được gốc của scale 0b và thứ tự mẫu chẵn/lẻ của bank âm học trước khi train.

### 0.3 Cache theo shard và đo chi phí thực tế

1. Sau một clip, chạy một shard nhỏ có nhiều nguồn rồi mới cache tối đa **3.640 clip** của Pilot Train, Pilot Val và Dev. Dùng `(source_id, clip_id, audio_hash, prompt_hash, model_revision, inference_config, dtype)` làm khóa. Lưu shape, số mẫu, checksum và trạng thái theo clip. Ghi file tạm rồi đổi tên sau xác minh. Khi resume, chỉ tính lại mục thiếu hoặc hỏng.
2. Một latent fp32 có `64 × 645 × 4 = 165.120` byte/clip, khoảng **601 MB cho 3.640 clip** nếu chỉ lưu `z_s`. Tính riêng `z_x`, clean latent, metadata và audio. Dùng fp16 cho cache chỉ sau khi decode lại một shard, đối chiếu sai số với fp32 và ghi rõ dtype dùng cho mọi arm. Latent của prompt khác cần khóa cache khác.
3. Đo riêng `Dec(Enc(c)) ↔ c`, `Dec(Enc(x)) ↔ x`, `Dec(Enc(x)) ↔ c` và `Dec(z_s) ↔ c`. Báo Mel-SSIM, KL×1000, PQ và pooled FAD khi tập đủ nguồn. Lưu phân bố độ lớn `z_s−z_x` theo nguồn và nhóm lỗi. Phân bố chồng lấp là lý do thử controller học được. Giá trị tăng thêm của controller đầy đủ sẽ do ablation đo.
4. Profile trên đúng GPU dự định dùng. Ghi thời gian cache/clip, một train step gồm backward, một lần infer 30 giây, peak VRAM allocated/reserved, dung lượng cache và tốc độ ghi. Bắt đầu microbatch 1, tăng dần, dùng gradient accumulation để đạt effective batch 8. Dự toán GPU-giờ từ thông lượng đo được nhân số clip hoặc số optimizer step cho từng arm và seed.

## 4. Kiến trúc pilot tại một điểm chèn

**Điểm chèn chung ở scale 0b.** Lấy `h = decoder.block[3](../../…)`, ngay trước `decoder.block[4]`. Với latent 645 frame, `h` có shape `[B,128,660480]`. Đặt `D(u) = conv2(snake1(block[4](../../u)))`. Khi tắt skip, `s₀ = D(h)`. Khi bật, `y = D(h + P(m))`. Projection `P` là Conv1d 1×1 về 128 kênh, không bias, weight khởi tạo zero. Residual đi qua Snake1d, upsampling 2× và ba residual unit của block cuối trước khi ra waveform. Điểm chèn cũ sau Snake1d cuối chỉ cộng một thành phần qua conv2 tuyến tính kernel 7. Với projection có bias, thành phần đó còn có thêm số hạng do bias. [Mã Oobleck v0.35.1](https://github.com/huggingface/diffusers/blob/v0.35.1/src/diffusers/models/autoencoders/autoencoder_oobleck.py#L232-L265) · [Cách tách decoder tail trong pilot cũ](../../scripts/research_pilots/decoder_mixed_latent_pilot.py)

**Autograd và VRAM.** Chạy encoder và decoder đến hết block[3] dưới `no_grad()`. Toàn bộ trọng số VAE đóng băng. Khi train, truyền gradient từ loss qua `D` đến `P` và adapter, dùng `checkpoint(..., use_reentrant=False)` cho block[4]. Chỉ tính riêng `D(h)` dưới no-grad khi cần xuất A0 đối chứng. Đo VRAM đỉnh của forward, backward và infer trên T4 theo mục 0.3.

| Nhánh | Tín hiệu đưa vào skip | Phép điều biến |
|---|---|---|
| A0 | Latent `z_s` của đúng clip/prompt | Xuất `D(h)` |
| Arm 1, plain feature skip | Lấy đầu ra `encoder.block[0]` có 661.500 frame trên clip chuẩn, căn về 660.480 theo mục 0.2, chiếu về 24 kênh. | Affine và gate theo feature và thời gian, cùng dạng toán học và cùng điểm chèn với Arm 2 |
| Arm 2, điều biến riêng | Phân tích waveform stereo `x` thành sáu băng âm học, đóng gói mỗi băng thành bốn kênh tại nửa tốc độ. | Dự đoán bộ `(α, β, g)` theo băng và thời gian, dùng chung cho L/R và hai vị trí mẫu của mỗi cặp |
| Arm 2, điều biến chung | Cùng 24 kênh, bank, controller, head, projection và decoder tail với Arm 2 riêng. | Lấy trung bình từng đầu ra thô của head theo trục sáu băng trước phép biến đổi thành α, β, g. Broadcast cả ba về sáu băng khi train lẫn infer. |

**Controller và đối chứng.** Ghép `[z_x, z_s, z_s−z_x]` ở shape `[B,192,Tz]`. Conv1d 192→128 kernel 3, tiếp theo ba residual block dilation 1, 2, 4, mỗi block dùng hai convolution kernel 3 cùng dilation. Receptive field lý thuyết là 31 frame latent, khoảng 1,44 giây. Head kết hợp mã latent, thống kê năng lượng cục bộ của tín hiệu skip và bản tóm tắt của `h` trên cùng cửa sổ. Dự đoán hệ số trên lưới hop 512 mẫu gốc, rồi nội suy đến tâm từng frame của lưới L/2 theo tọa độ ở Bước 0. Hai nhánh Arm 2 dùng chính xác cùng thống kê đầu vào và độ rộng head. Arm 1 dùng cùng controller, lịch train, kích thước tín hiệu 24 kênh trước projection và ngân sách head tương đương. Báo số tham số, VRAM và giây/step thực của từng arm. Phép so Arm 2 riêng/chung đo lợi ích của **cả bộ điều biến theo băng**. Muốn quy lợi ích cho riêng gate cần thêm ablation chỉ buộc chung `g`.

**Phân tích sáu băng và giữ cao tần ở L/2.** Dùng STFT stereo của `x` ở 44,1 kHz, Hann tuần hoàn, FFT 2.048, hop 512, `center=True`. Sáu mask cộng lại bằng 1 ở mọi bin từ DC đến Nyquist, với biên 0, 250, 1.000, 3.000, 6.000, 12.000 và 22.050 Hz. Mỗi `u_b = iSTFT(mask_b · STFT(x))` có cùng gốc thời gian và chiều dài với waveform phân tích. Áp dụng context và quy tắc lấy phần giao đã kiểm ở Bước 0. Trên phần giao chuẩn 1.320.960 mẫu, ghép `u_b[...,2t]` và `u_b[...,2t+1]` thành hai kênh riêng cho mỗi kênh stereo. Sáu băng × hai kênh âm thanh × hai vị trí chẵn/lẻ cho shape `[B,24,660480]`. Phép sắp xếp đảo được này mang cả dải 12–22,05 kHz đến điểm chèn. Bỏ một mẫu trong mỗi cặp sẽ làm mất thông tin cao tần. [Định nghĩa biên dải trong repo](../../scripts/extension/v5_core.py)

**Affine và gate.** Gọi `v` là tensor đặc trưng sau căn chỉnh. Dùng `m = g · (α · v + β)`, rồi cộng `P(m)` vào `h`. Head dùng `α = exp(a)` với log-scale được chặn ở ±ln(8), β học được và `g = sigmoid(q)`. Khởi tạo gần α=1, β=0 và g=0,5. Cả hai arm có thể học hệ số bù mức 4× cho lỗi gần −12 dB. Mức bù thực tế và khả năng giữ chi tiết phải được xác minh trên đầu ra. Arm 2 lấy tín hiệu mang pha từ các băng của `x`. Latent đã chỉnh và feature decoder cung cấp điều kiện để chọn chi tiết đưa vào đường tổng hợp.

**Cơ sở của phép kiểm pha.** Khi hai tín hiệu có cùng công suất và tương quan bằng 0, trộn 50/50 cho công suất bằng một nửa, tức khoảng −3,01 dB. Giá trị từng ô phụ thuộc biên độ và pha. Đo E5 cũ là cosine pha giữa nhánh P và S của V5. Đối với Path A, kiểm riêng comb filtering và suy giảm cao tần trên waveform khi bật skip, với tone/burst và transient thật. [Chẩn đoán E5 của V5](../methods/v5/PLAN_HYBRID_V5_FINAL.md)

**Kiểm trước train.**

1. Với α=1, β=0, g=1, đảo phép ghép chẵn/lẻ rồi cộng sáu băng phải tái tạo `x` trên phần giao, relative RMS error ≤ 1e−5 ở fp32. Kiểm xung tại cả hai vị trí chẵn/lẻ, tone 8, 14, 18 kHz, hai kênh stereo và điểm sát biên crop. Dùng sai số tuyệt đối cho tín hiệu im lặng.
2. Trước projection, cưỡng bức g=0 phải cho `m=0`. Với gain mở, đo đáp ứng khi đặt α=4 trên một băng và khi thay β. Giữ tất cả hệ số giống nhau để kiểm parity giữa Arm 2 riêng và chung sau khi sao chép cùng trọng số.
3. Ở zero-init, yêu cầu `D(h+P(m)) = D(h)` trong cùng đường fp32 xác định. Backward đầu tiên phải cho gradient hữu hạn, khác zero ở projection trên crop có tín hiệu. Sau một lần cập nhật projection, kiểm gradient về head/controller và gradient của các trọng số VAE vẫn rỗng. Kiểm clip lỗi volume biết trước trên waveform ON/OFF và guard khi train pilot.

## 5. Cách train và chọn checkpoint

1. **Crop có cùng đồng hồ với flow.** Lấy tâm dài 108 hop = 221.184 mẫu, khoảng 5,0155 giây. Chọn điểm bắt đầu theo frame nguyên trên latent A0 của cả clip. Đọc `x`, `c`, `z_x`, `z_s` và context theo cùng mốc, chỉ chấm loss trên vùng tâm hợp lệ. Với identity, chọn clean theo source, đặt `x=c`, `z_s=z_x=Enc(c).mode()`. Với crop cũ dài 220.500 mẫu, đọc thêm từ file 30 giây.
2. **Lịch lấy mẫu.** Đề xuất 80% ví dụ suy hao và 20% identity trên tổng số ví dụ mỗi epoch. Dùng danh sách crop, thứ tự ví dụ và seed giống nhau giữa các arm. Lưu manifest crop và trạng thái RNG để resume đúng lịch.
3. **Loss trên suy hao.** Dùng MR-STFT magnitude/log-magnitude với FFT 512, 1.024, 2.048 (trọng số 1,0), Mel-KL (0,25), modulation hai thang (0,25), tỷ lệ năng lượng sáu băng (0,40) và tỷ lệ RMS M/S (0,75). Cố định log floor, chiều KL, cách chuẩn hóa và phép lấy trung bình theo clip trong config. Đối chiếu implementation Mel với scorer bằng một cặp WAV. Với modulation, lấy phổ biên độ của bao năng lượng ở cửa sổ 0,5 s và 2 s, cùng hop nửa cửa sổ, so log-magnitude với clean. Tính rFFT của envelope trong fp32 và dùng `log(sqrt(Re² + Im² + 1e−8) + eps_log)` cho phổ điều chế, ghi eps_log trong config. Test forward/backward trên im lặng, gần im lặng và tone có envelope biết trước, kiểm loss và gradient hữu hạn cùng mức nền tại 0. Kiểm cả pipeline AMP để epsilon được cộng trong fp32. Ghi cả giá trị thô và sau nhân trọng số.
4. **Loss trên identity.** Đề xuất `0,5 × (Waveform L1 + compressed complex STFT L1)`, cùng quy ước nén của repo. Loss của mỗi ví dụ chạy đúng nhánh. Trong smoke test, đếm ví dụ và kiểm trực tiếp paired waveform/complex loss trên nhóm suy hao bằng 0. Theo dõi riêng giá trị của từng thành phần để phát hiện sai scale. Chạy pilot đầu với loss tái tạo, chưa thêm GAN.
5. **Cấu hình xuất phát đề xuất.** AdamW, lr 1e−4, weight decay 0, clip gradient norm 1, effective batch 8, tối đa 20 epoch, seed train 27. Trên T4 dùng fp16 AMP kèm GradScaler cho phần tương thích, tính STFT/loss bằng fp32. Dùng cùng số optimizer step cho ba arm học. Chọn epoch có validation loss tổng thấp nhất với lịch Val cố định 80/20. Lưu best và last cùng optimizer, scaler, RNG, config và con trỏ manifest.
6. **Thứ tự cấp GPU.** Chạy thử forward/backward, save/resume và infer đầy đủ với một minibatch ở mỗi arm. Tiếp theo thử overfit vài crop train, kiểm residual đã thay đổi và loss identity giảm. Sau khi smoke đạt mới train ba arm. Nếu OOM, hạ microbatch và tăng accumulation. Nếu infer 30 giây vẫn OOM, kiểm cách giải phóng activation, rồi đo phương án chia đoạn có context so với full-pass trên clip đủ ngắn để chạy hai cách. Khóa chung phương án phục vụ trước khi so arm.

## 6. Hai phép thử locality cần làm ngay trong pilot

### 6.1 Cùng đoạn nhạc với prompt giảm bass và giảm treble

Chọn trước 24 nguồn Pilot Val theo seed cố định, cùng một đoạn mỗi nguồn cho hai prompt. Khóa nguyên văn hai lệnh giảm bass và giảm treble, lưới phổ, ngưỡng năng lượng hợp lệ và mask trước khi sinh output. Với bass, lấy dải đích 0–250 Hz và ngoài dải từ 1 kHz trở lên. Với treble, lấy dải đích 6–22,05 kHz và ngoài dải đến 3 kHz. Lưu mask chính xác theo bin, loại vùng chuyển tiếp khỏi cả hai phép chấm và ghi số mẫu thiếu năng lượng. Prompt chỉ thị hướng sửa. **A0 cung cấp độ lớn sửa tham chiếu cho từng clip và từng prompt.**

1. Chạy A0 trước trên mỗi cặp, lưu đúng latent và dùng lại cho cả ba arm học. Đặt `Δ_B(y,x) = 10 log10((E_B(y)+ε)/(E_B(x)+ε))`, trong đó E là công suất gộp cùng frame và kênh trên dải B. Trong dải đích, ghi **từng cặp** đạt nếu `abs(Δ_B(y,x) − Δ_B(s₀,x)) ≤ 0,5 dB`. Ví dụ A0 giảm 10 dB và adapter giảm 6,5 dB thì sai lệch là 3,5 dB, vượt biên. Báo tỷ lệ cặp đạt, trung vị, p90 và chiều thay đổi của A0 lẫn từng arm. Nếu A0 đáp ứng yếu hoặc sai chiều, giữ mẫu trong báo cáo và phân tầng theo quy tắc đã khóa. Bám A0 và thực hiện đúng hướng prompt là hai kết quả riêng.
2. Ngoài dải, đo sai số log-phổ và SSIM phổ theo **waveform đầu vào x** với cùng mask và cùng thời điểm. Vẽ đáp ứng dB theo Hz của A0 và các arm so với x, kèm vùng đích và vùng chuyển tiếp. Với mỗi prompt, báo chênh lệch ghép cặp Arm 2 riêng so với A0 và Arm 2 chung.
3. Khóa trước khi chấm tiêu chí pilot sau. Tất cả cặp đủ năng lượng cần đạt biên 0,5 dB để tuyên bố giữ mức sửa trong dải trên bộ probe này. Báo riêng từng ngoại lệ. Để kết luận có lợi ích ngoài dải, dùng log-phổ làm metric chính và yêu cầu cận dưới CI 95% của mức giảm lỗi lớn hơn 0 cho cả hai phép so (A0 và điều biến chung), lấy lại mẫu theo nguồn và giữ hai prompt cùng nhau. Báo SSIM, kết quả riêng theo prompt và tỷ lệ đúng chiều để phát hiện đánh đổi. Nếu cỡ mẫu cho CI rộng, giữ kết luận mở.

### 6.2 Clip 30 giây có 5 giây lỗi cục bộ

Dùng cùng 24 nguồn Pilot Val và clean toàn đoạn. Tạo hai bản mỗi nguồn với lỗi bắt đầu ở giây 12,5 và kết thúc ở giây 17,5. Bản reverb dùng RIR đã lưu hash, trộn tín hiệu wet phát sinh từ lõi để đuôi được ngân tự nhiên sau 17,5 giây. Bản clip dùng ngưỡng clipping và ramp cố định theo công thức ghi trong manifest. Lưu clean, input lỗi, prompt, RIR, ngưỡng, mask lõi, ramp và đuôi theo **đơn vị mẫu**. Chọn ngưỡng/kịch bản trước khi sinh output của các arm.

| Vùng | Phép đo theo nguồn | Câu hỏi |
|---|---|---|
| Sạch trước và sau lỗi, bỏ vùng chuyển tiếp | Mel-SSIM, L1 và sai số phổ ngoài lỗi | Skip có lấy lại chi tiết ở nơi clean thực sự bằng input? |
| Lõi 5 giây | Sai số log-phổ, modulation distance, tỷ lệ mẫu đỉnh bị bẹt đối với clip | Adapter có đưa distortion trở lại? |
| Đuôi reverb và ramp | Sai số bao năng lượng theo thời gian so với clean, năng lượng dư cuối đuôi | Skip có kéo dài tiếng vang ở nơi A0 đã làm sạch? |

Đo clean so với input để kiểm mask trước, rồi chạy **A0 skip OFF trên chính input lỗi cục bộ**, sau đó tái dùng đúng latent cho mọi arm. Báo sai số tuyệt đối A0 và `error_ON − error_OFF` trên từng vùng. Tính metric trên từng đoạn sạch liên tục rồi gộp theo thời lượng hợp lệ. Chấm tâm cửa sổ nằm trọn trong mask và phần giao độ dài giữa các nhánh. Ghi số giây thực sự sạch. Dùng PQ toàn clip cho gate chính, còn điểm cảm nhận trên đoạn 5 giây chỉ báo phụ khi scorer phù hợp với độ dài đó.

## 7. Bảng nghiệm thu và quy tắc ra quyết định

| Đại lượng | Mốc A0 trên Dev | Mục tiêu gốc của Path A |
|---|---:|---:|
| SSIM no-op trên clean của Dev | Đo ở Bước 0 | ≥ 0.92 |
| All Mel-SSIM | 0.6064 | ≥ 0.82 |
| Reverb PQ | 7.5946 | ≥ 7.55 |
| Reverb FAD | 0.2029 | ≤ 0.215 |
| All PQ | 7.6452 | ≥ 7.62 |
| Attribute guards | 0 vi phạm trên 15 | 15/15 PASS theo scorer đã khóa |

Mốc All PQ 7.62 cho phép giảm 0.0252 so với A0. Những số đầu bảng là điều kiện theo **ước lượng điểm**. Để tuyên bố chất lượng tương đương trong một biên cho trước, báo thêm cận CI chênh lệch theo đúng biên và chiều metric. So sánh các checkpoint trên cùng waveform, cùng pipeline export và mức âm gốc.

Chạy scorer Bảng 1–3 của dự án. Báo All, Single, Double+Triple, Reverb, Non-Reverb và Clip với N nguồn/clip, missing, NaN, silent và 15 guard riêng. Dùng bootstrap ghép cặp theo source, B=2.000, giữ toàn bộ biến thể của mỗi nguồn trong lần lấy mẫu. FAD dùng toàn bộ embedding của từng tập để tính một khoảng cách Fréchet. Với CI của ΔFAD, tái lấy theo nguồn cùng chỉ số giữa clean và các arm, tính lại hai FAD mỗi lượt và kiểm độ chệch so với jackknife bỏ một nguồn. Báo pooled FAD cùng độ bất định và cảnh báo nếu phép ước lượng không ổn định ở nhóm nhỏ. [Scorer đối chứng Dev](../../scripts/extension/v5_oracle_b2_score.py) · [Scorer Bảng 1–3](../../scripts/extension/eval_tables123.py)

| Tình huống | Quyết định |
|---|---|
| Sai shape, sai cache, parity hỏng, crop lệch hoặc gradient không đến adapter | Sửa đường chạy, hủy kết quả phụ thuộc cache/config lỗi và tái chạy smoke trước train. |
| Đạt đủ ngưỡng Dev và Arm 2 có lợi thế locality so với A0 và điều biến chung theo mục 6.1 | Sang Bước 2. Lặp các arm quyết định với hai seed bổ sung, cùng ngân sách và split. |
| Đạt ngưỡng chất lượng nhưng điều biến riêng chưa vượt điều biến chung | Giữ kết quả hệ thống, ghi cơ chế tách băng chưa được xác nhận. Ưu tiên phương án đơn giản hơn khi lập biến thể tiếp. |
| SSIM tăng nhưng reverb/clip hoặc prompt xấu đi | So ON/OFF trên từng vùng, residual theo băng và nhóm nguồn. Nếu rò rỉ được tái hiện, dừng mở rộng scale và GAN. |
| Ví dụ đạt SSIM 0.81, PQ/reverb đạt và 15 guard qua | Báo là kết quả pilot đáng theo dõi, chưa đạt ngưỡng chính 0.82. Mọi thay đổi kế tiếp có mã biến thể riêng. |
| Đủ số liệu điểm nhưng CI còn rộng | Báo kết quả chưa phân giải được khác biệt. Mở rộng nguồn độc lập theo giao thức đã khóa trước khi kết luận. |

## 8. Bước 2 và Bước 3 sau pilot

**Bước 2 · Cô lập từng cơ chế.** Giữ cùng dữ liệu, loss, seed, số bước và cách chọn epoch. Thứ tự ưu tiên là controller đầy đủ so với chỉ norm của Δz, tỷ lệ identity 20% so với 0%, rồi thêm riêng Waveform L1 trên suy hao để kiểm giả thuyết sao chép pha. Complex feature matching là thí nghiệm riêng nếu cần. Sau pilot ở 0b, thêm lần lượt scale 1 rồi tùy chọn scale 2, mỗi phép so thêm một điểm chèn. Phân biệt phép tách băng trên waveform với skip feature ở scale thấp. Nếu sai số cao tần còn rõ trong khi pilot qua các điều kiện an toàn chất lượng, thử riêng magnitude feature matching hoặc unpaired GAN và chấm lại toàn bộ gate. Chuyển sang một tác vụ audio-to-audio dùng chung Oobleck là phép kiểm tính khái quát riêng, cần tái kiểm alignment, trigger prompt và baseline tại tác vụ đó.

**Bước 3 · Train độc lập và nghiệm thu.** Khóa kiến trúc, loss, epoch rule và prompt. Khởi tạo adapter mới. Chia 500 nguồn official validation theo source cho train, chọn epoch và xác nhận độc lập, ví dụ 350/50/100, sau khi kiểm nguồn trùng và xác nhận 100 nguồn cuối chưa tham gia phát triển. Với bảy clip mỗi nguồn, Confirm có khoảng 700 clip. Báo số nguồn và số clip riêng cho airy, warm, clarity, chiều embedding CLAP và CI pooled FAD theo nguồn. Đánh dấu guard thiếu dữ liệu khi chưa đủ điều kiện của scorer. Cỡ tập lớn hơn vẫn cần kiểm độ rộng CI thực tế. Nếu điều kiện đó không đạt, lấy nguồn xác nhận mới. Kiểm giao giữa nguồn dùng để fit/chọn checkpoint với Official Test bằng rỗng. Kết quả Official 7.000 phải công bố lịch sử dùng một phần nguồn official test ở pilot phát triển, cùng kết quả riêng trên tập xác nhận độc lập. Báo 4.000 Single, 3.000 Double+Triple và All 7.000 theo Bảng 1–3.

**Nghe mù.** Chọn trước 35–40 đoạn theo nguồn và loại lỗi, gồm cả clip có rủi ro bỏ sót reverb, clipping và suy giảm stereo. Dùng MUSHRA có clean reference, hidden reference, anchor được mô tả rõ, A0, Arm 1 và Arm 2. Ngẫu nhiên hóa thứ tự và che danh tính nhánh. Khóa câu hỏi nghe, quy tắc loại phiếu, cách chuẩn hóa phát lại và phân tích theo nguồn/người nghe trước thu thập. Với bài prompt, hỏi riêng mức thực hiện yêu cầu và mức bảo toàn phần còn lại. Báo số người và số lượt nghe thực tế.

## 9. Sản phẩm và thứ tự bàn giao khi triển khai

Tên dưới đây là đầu ra **dự kiến** trong thư mục thử nghiệm riêng của Path A. Mỗi lần chạy ghi mã config, checkpoint và trạng thái partial/complete để có thể đối chiếu sau khi resume.

| Thứ tự | Sản phẩm | Nội dung cần đọc để quyết định việc tiếp theo |
|---:|---|---|
| 1 | Manifest và run lock | Nguồn, prompt, hash, revision, dtype, split audit, cấu hình A0, danh sách probe và seed |
| 2 | Báo cáo alignment và parity | Shape thật, độ dài từng WAV, lag và độ tin cậy, đáp ứng burst, biên crop, sai số A0 trước/sau export |
| 3 | Cache index và ngân sách | Số clip thành công/lỗi, hash mỗi shard, kết quả resume, thời gian/clip, VRAM và GPU-giờ dự kiến |
| 4 | Báo cáo smoke | Tổng sáu băng, parity chẵn/lẻ, affine và gate, zero-init, gradient qua block[4], ModSpec trên im lặng, checkpoint/resume, parity crop/full, thử infer 30 giây |
| 5 | Checkpoint và log pilot | A0 cùng ba nhánh học, loss theo loại batch, residual theo băng, best/last, mã manifest crop và thời gian train |
| 6 | Bảng Dev và hai bộ locality | 15 guard, CI, đáp ứng hai prompt theo Hz, lỗi từng vùng và chênh ON/OFF, danh sách thất bại |
| 7 | Biên bản Go/No-Go | Đánh dấu từng ngưỡng, kết luận riêng về giá trị hệ thống và giá trị tách băng, quyết định Bước 2 có căn cứ |

Điểm bắt đầu khi chuyển sang triển khai là **một clip, một lần encode/flow, hai đường decode và một bảng hook**. Chỉ mở rộng cache sau khi xác nhận được cùng waveform A0 và cùng hệ tọa độ cho điểm chèn trước block[4].

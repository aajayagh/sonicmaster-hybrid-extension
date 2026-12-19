# SonicMaster Research — Báo cáo bàn giao D01–D028

**Ngày chốt hồ sơ:** 19/12/2026. **Phạm vi:** tổng hợp kết quả và mã nghiên cứu thực có trong repository, phục vụ cộng tác D029. Tất cả số thực nghiệm lấy từ hồ sơ đã có, không phải dự đoán về lần chạy mới. Không công bố là kết quả test độc lập hay chính thức của SonicMaster.

## Tóm tắt cho cộng tác viên

- **Vấn đề:** muốn khôi phục bản nhạc bị mất cân bằng phổ, vang, thay dải động, clipping, sai âm lượng và stereo, không làm mất nội dung (giọng, nhạc cụ, pha, nhịp).
- **Ứng viên Hybrid phát triển tốt nhất hiện tại:** D028_EQ_M2 — EQ32 và EQ_TF32 trộn đều waveform, rồi M2 learned mastering. Macro mean gain 17,05%, median 13,35%, 13/19 tốt hơn Input, 10/19 tốt hơn SM Generic trên validation D028. Đối với 90 giây, EQ_M2_FULLTRACK có kết quả rất tốt tại D028E; vẫn cần đo test mới và nghe.
- **Ứng viên khóa khoa học**: D028_EQ_M2_HALF được calibration D028A/B/D chọn, RESIDUAL_EQ_HALF ở C; calibration objectives đều âm so với reference 0. Không coi đây là ứng viên an toàn một cách tuyệt đối, không tái khóa theo kết quả validation.
- **Hướng thống nhất:** IFM và TRACE tìm cách học trực tiếp, khác Hybrid fixed mixture. Chưa chứng minh thắng SM. Kết quả âm là thông tin quan trọng.
- **D029 tiếp theo:** tích hợp có kiểm soát (sequential, residual, projection, learned continuous fusion, distillation); chưa có notebook hoàn chỉnh hoặc kết quả chạy D029 ở snapshot này.

## 1. Bản đồ các chặng

Mỗi chặng dưới đây có hồ sơ chi tiết theo nhánh, cách triển khai, đối chứng, số liệu và lý do bước tiếp ở [HISTORY_D01_D025.md](HISTORY_D01_D025.md), [D026_D027_TRACE.md](D026_D027_TRACE.md). Tra notebook thực theo tên ở [NOTEBOOK_CATALOG.csv](NOTEBOOK_CATALOG.csv).


| ID | Câu hỏi và triển khai | Kết quả/bài học |
| --- | --- | --- |
| D01/D0 | Tách pipeline Official, COPY, VAE_INPUT, VAE_GT; Longform32. | VAE_GT vẫn sai lớn; chưa có archive riêng D0.1. Bắt đầu audit timebase. |
| D02 | Giữ nguyên đoạn decoded, sửa mốc đặt chunk và overlap. | E0 MSE 0,05892 → 0,02614; giảm 55,6%. Từ đây cần fixed geometry. |
| D03 | Cô lập loudness, RMS và VAE sau sửa timebase. | Loudness chỉ giải thích một phần; tiếp tục kiểm tra phổ. |
| D04 | Gain/EQ/HF DSP, thử bù sai lệch đơn giản. | Không coi cân mức/phổ là phục hồi toàn bộ nội dung. |
| D05 | Đo năng lượng theo từng khâu encoder–flow–decoder. | Tìm hụt năng lượng, không mặc định chỉ do codec. |
| D06 / .1–.4 | Đọc latent, channel ablation, giảm vận tốc Flow, fulltrack/closed-loop. | Chọn mức can thiệp có trade-off; không gán kênh latent cho nhạc cụ. |
| D07 | Audit dataset và severity, kiểm tra COPY. | COPY đôi khi rất cao khi input gần GT; cần đề có độ khó và metric đích. |
| D08 A/B/C | Controlled và isolated degradation VAE, gain equivariance. | Tách lỗi codec khỏi mức âm; kiểm chứng độ nhạy theo loại hỏng. |
| D09A | Residual waveform để giữ phần VAE mất. | Có code; thiếu báo cáo độc lập đầy đủ trong hồ sơ. |
| D010 / .1–.3 | So Oobleck/KVAE, phase blind, fulltrack. | KVAE giữ dạng sóng tốt hơn; fidelity roundtrip khác restoration. |
| D011A | Multi-VAE residual. | Bổ sung detail có thể giảm lỗi; tránh trộn lệch thời gian hoặc pha. |
| D012 A–C | Phase probe, latent bridge, decoder oracle, gradient/overfit. | CNN_WAVE bridge MSE 0,04334; oracle KVAE 0,00285 (so input, phép thử D012C), bridge thất bại. |
| D013 C/.1/.2/.4 | KVAE residual adapter; kiểm chứng transformer, waveform/temporal loss, residual-source ablation. | Giữ KVAE làm nền; R3_WAVE/KVAE_ONLY tạo donor WRP. Không khẳng định Flow source hữu ích mọi case. |
| D014A | WRP waveform residual trên input thật, multiband, adaptive beta; 90s. | Học hệ số, giữ phần tín hiệu không cần tái tạo; trade-off. |
| D015A/A.1 | Chuẩn hóa E0 và metric PQ/FAD, full90s. | Đối chứng đúng geometry và protocol, không so số FAD/PQ tùy tập. |
| D016 | Hướng tối ưu tốc độ/compute. | Chưa có báo cáo xác nhận riêng trong archive hiện có. |
| D017 A/A.1/B/B.1 | Kiểm toán dataset/metric, chuyển Restoration64, nhiều degradation. | Cần phân bài fit/cal/validation/test; fast pilot không tương đương full. |
| D018 A/A.1/C | Balanced WRP training, energy diagnostic. | Kiểm tra học thật, identity và transformer signal. |
| D018 D/D.1/B.1/B.2/E | DSP adaptive và Hybrid waveform fusion/routing; artifact/harm. | DSP mạnh ở sửa đặc tính có mô tả; fusion có thể gây méo hoặc bảo toàn input quá mức. |
| D019 A–C | Khóa phương pháp, đánh giá độc lập theo protocol riêng; peak và seam longform. | Cần giữ split và version; không xem test đã mở là reserved cho lựa chọn mới. |
| D020 A–E | Tonal/stereo/mastering, kiểm tra official E0, FAD. | Định chuẩn metric và baseline trước khi ghép. |
| D021 A–C | Ghép cải tiến và tái kiểm chứng. | Có tác dụng phụ khi ghép; ablation thay từng yếu tố. |
| D022 A–E | Mở rộng lỗi phổ, stereo, reverb, không biết nhãn lỗi. | Known-label chỉ là diagnostic; blind selection khó và dễ overprocess. |
| D023 A–E/T/LA/LC | Safe guards, Flow intervention, matched edit strength, learned selection và room. | Độ mạnh can thiệp, quan hệ consistency và nội dung phải kiểm soát. |
| D024M | Mastering sau restoration, kiểm tra loudness/peak. | Cần đo cùng GT đã master khi đánh giá delivery. |
| D025 CL1/R1/T/EQ1/M1 | Specialist clipping/room, học dừng Flow, EQ và controls. | Các checkpoint EQ/M1 và WRP dùng lại; CL1/R1 thiếu binary trong package. |
| D025 A1/B1/A2/A19/K19/B19/B20/C0/C1 | Ngân hàng phương án, 19 coverage, WRP, utility router, fusion, full90s. | B19 JOINT chỉ 18 lỗi đơn matched; B20 hầu hết chọn alpha 0, không nâng mạnh; C0 listening có nhãn. C1 code có, không xác nhận report C1 Hybrid. |
| D026 EQ2/M2 | Utility/risk router chỉ dựa waveform; numeric-bank proxy. | EQ32/M1 controller vẫn hữu ích; proxy không waveform exact. |
| D027 IFM A–F | Intervention-consistent flow learning, seed và backbone ablation. | IFM V1 chưa chứng minh lợi ích ổn định; identity còn yếu. |
| D027 TRACE A–K3/C2A | Oracle → operator embedding → recoverability → codec/latent → distribution. | Các screen quan trọng C1/C1R/K3 chưa đạt; K01 KVAE fidelity tốt; C2A có thiết kế chưa xác minh kết quả. |
| D028 A–F | Benchmark cố định tích hợp thế mạnh, 19 degraded, prompt và nhạc 90s. | EQ_M2 dẫn đầu fixed Hybrid theo mean gain; FULLTRACK mạnh trên longform. |


## 2. D028 — protocol và run status

| Study | Tập, số ca | Phương pháp | Dòng metrics | Mục đích |
|---|---|---:|---:|---|
| A | 450 fit + 150 cal + 462 val = 1.062 | 40 | 42.480 | Screening tích hợp 19 lỗi đơn + controls/mixed |
| B | 150 cal + 462 val = 612 | 13 | 7.956 | EQ/M2: strength, thứ tự, controls ablation |
| C | cùng 612 | 14 | 8.568 | Residual/WRP/KVAE và projection |
| D | cùng 612 | 15 | 9.180 | Room/WPE/clipping, tránh overprocess |
| E | 12 bài validation × 4 điều kiện 90 giây = 48 | 9 | 432 | Fulltrack vs OLA, seam, mixed, sạch |
| F | 19 lỗi × 4 ca = 76 | 8 | 608 | Prompt đúng, sai, generic, rỗng |

Các dòng trên là lượt case × method, không phải số bài nhạc độc lập. Cùng dữ liệu reused không cộng thành độc lập. D028A chia 30/10/12 bài fit/cal/val; 12 bài reserved chưa mở trong protocol này. D028B–D dùng lại cùng input/GT; E là ca mới trên 12 bài validation đã biết. F chỉ 4 ca mỗi degradation.


### D028A: tất cả phương pháp trên bảng rank19 gốc

| Phương pháp | Vai trò | Mean gain % | Median gain % | Thắng input | Thắng SM | Số deg |
| --- | --- | --- | --- | --- | --- | --- |
| HYBRID_WRP_PAR50_KNOWN | LABEL_KNOWN_DIAGNOSTIC | 26.11 | 27.27 | 18 | 12 | 19 |
| DSP_TASK_KNOWN_EXT | LABEL_KNOWN_DIAGNOSTIC | 23.76 | 26.21 | 15 | 12 | 19 |
| D028_EQ_M2 | FIXED_INTEGRATION | 17.05 | 13.35 | 13 | 10 | 19 |
| EQ32 | COMPARATOR | 15.21 | 2.11 | 12 | 9 | 19 |
| D028_EQ_BLEND | FIXED_INTEGRATION | 15.07 | 11.98 | 13 | 10 | 19 |
| D028_WRP_EQ_M2 | FIXED_INTEGRATION | 15.03 | 8.91 | 12 | 9 | 19 |
| EQ_TF32 | COMPARATOR | 13.14 | 11.69 | 12 | 10 | 19 |
| D028_STACK_RAW | FIXED_INTEGRATION | 12.42 | 5.24 | 13 | 8 | 19 |
| D028_EQ_M2_HALF | FIXED_INTEGRATION | 11.30 | 5.66 | 14 | 8 | 19 |
| D028_LOCKED_GLOBAL | FIXED_INTEGRATION | 11.30 | 5.66 | 14 | 8 | 19 |
| D028_STACK_LEVEL | FIXED_INTEGRATION | 9.47 | 2.89 | 12 | 9 | 19 |
| D028_FLOW_EQ_M2 | FIXED_INTEGRATION | 8.16 | 6.47 | 12 | 8 | 19 |
| D028_STACK_RELAXED | FIXED_INTEGRATION | 7.93 | 3.65 | 15 | 9 | 19 |
| D028_STACK_SAFE | FIXED_INTEGRATION | 7.85 | 3.65 | 15 | 9 | 19 |
| D028_STACK_MILD | FIXED_INTEGRATION | 7.57 | 2.60 | 13 | 9 | 19 |
| D028_SPECIALIST_STACK | FIXED_INTEGRATION | 7.46 | 4.29 | 17 | 9 | 19 |
| WRP_FREQ | COMPARATOR | 4.72 | -0.35 | 9 | 8 | 19 |
| SAFE_WRP_FREQ | COMPARATOR | 3.85 | -0.07 | 9 | 9 | 19 |
| MIX50 | COMPARATOR | 3.35 | 1.43 | 14 | 9 | 19 |
| M2_ALL | COMPARATOR | 3.26 | 0.24 | 13 | 9 | 19 |
| MIX25 | COMPARATOR | 3.18 | 0.85 | 15 | 9 | 19 |
| HYBRID_WRP_BLIND25 | COMPARATOR | 3.03 | 2.25 | 13 | 9 | 19 |
| B20 | COMPARATOR | 2.89 | 0.66 | 15 | 9 | 19 |
| B19 | COMPARATOR | 2.88 | 0.66 | 15 | 9 | 19 |
| RESIDUAL25 | COMPARATOR | 2.64 | 0.38 | 11 | 9 | 19 |
| DSP_ADAPTIVE | COMPARATOR | 2.42 | 1.77 | 12 | 9 | 19 |
| GLOBAL50_GENERIC | COMPARATOR | 2.26 | 3.17 | 11 | 8 | 19 |
| WRP_ADAPT | COMPARATOR | 2.05 | -0.32 | 9 | 9 | 19 |
| E0_GENERIC | COMPARATOR | 1.90 | 12.72 | 10 | 0 | 19 |
| WRP_KVAE_ONLY | COMPARATOR | 1.69 | 0.17 | 10 | 9 | 19 |
| SAFE_WRP_KVAE_ONLY | COMPARATOR | 1.47 | -0.04 | 9 | 9 | 19 |
| HYBRID_FIXED_BLIND | COMPARATOR | 1.36 | 1.14 | 10 | 8 | 19 |
| M2_LEVEL_DYN | COMPARATOR | 0.58 | 0.01 | 11 | 9 | 19 |
| SAFE_GLOBAL50_GENERIC | COMPARATOR | 0.35 | 1.67 | 11 | 8 | 19 |
| COPY | COMPARATOR | 0.00 | 0.00 | 0 | 9 | 19 |
| CLIP_LOCKED | COMPARATOR | -1.37 | 0.00 | 0 | 9 | 19 |
| GAIN_EXTENDED | COMPARATOR | -1.84 | -0.00 | 8 | 8 | 19 |
| ROOM_LOCKED | COMPARATOR | -3.43 | -0.65 | 9 | 9 | 19 |
| WPE_LONG25 | COMPARATOR | -3.43 | -0.65 | 9 | 9 | 19 |
| SAFE_ROOM_LOCKED | COMPARATOR | -3.47 | -0.65 | 9 | 9 | 19 |

### D028B: tất cả phương pháp trên bảng rank19 gốc

| Phương pháp | Vai trò | Mean gain % | Median gain % | Thắng input | Thắng SM | Số deg |
| --- | --- | --- | --- | --- | --- | --- |
| GT | baseline/experimental | 100.00 | 100.00 | 19 | 19 | 19 |
| D028_EQ_M2 | baseline/experimental | 17.05 | 13.35 | 13 | 10 | 19 |
| EQ100_LEVEL_DYN | baseline/experimental | 15.39 | 7.66 | 13 | 10 | 19 |
| EQ_BLEND | baseline/experimental | 15.07 | 11.98 | 13 | 10 | 19 |
| EQ75_M2_75 | baseline/experimental | 14.76 | 9.90 | 14 | 9 | 19 |
| EQ75_M2_25 | baseline/experimental | 13.61 | 7.64 | 13 | 8 | 19 |
| M2_FIRST_EQ50 | baseline/experimental | 12.40 | 8.82 | 13 | 8 | 19 |
| D028_EQ_M2_HALF | baseline/experimental | 11.30 | 5.66 | 14 | 8 | 19 |
| EQ50_M2_NODUP | baseline/experimental | 10.55 | 7.61 | 14 | 8 | 19 |
| EQ50_LEVEL_DYN | baseline/experimental | 10.49 | 6.37 | 13 | 8 | 19 |
| EQ25_M2_75 | baseline/experimental | 7.92 | 4.16 | 14 | 9 | 19 |
| E0_GENERIC | baseline/experimental | 1.90 | 12.72 | 10 | 0 | 19 |
| COPY | baseline/experimental | 0.00 | 0.00 | 0 | 9 | 19 |

### D028C: tất cả phương pháp trên bảng rank19 gốc

| Phương pháp | Vai trò | Mean gain % | Median gain % | Thắng input | Thắng SM | Số deg |
| --- | --- | --- | --- | --- | --- | --- |
| GT | baseline/experimental | 100.00 | 100.00 | 19 | 19 | 19 |
| D028_EQ_M2 | baseline/experimental | 17.05 | 13.35 | 13 | 10 | 19 |
| RESIDUAL_EQ_HALF | baseline/experimental | 12.97 | 9.88 | 12 | 8 | 19 |
| WRP_ENVELOPE_PROJ | baseline/experimental | 12.75 | 8.71 | 14 | 8 | 19 |
| WRP_MID_PROJ | baseline/experimental | 12.38 | 5.46 | 13 | 8 | 19 |
| WRP_EQ_HALF | baseline/experimental | 11.98 | 5.05 | 13 | 8 | 19 |
| WRP_EQ_MILD | baseline/experimental | 11.73 | 5.16 | 13 | 9 | 19 |
| WRP_SIDE_PROJ | baseline/experimental | 11.48 | 5.67 | 14 | 8 | 19 |
| D028_EQ_M2_HALF | baseline/experimental | 11.30 | 5.66 | 14 | 8 | 19 |
| WRP_FREQ | baseline/experimental | 4.72 | -0.35 | 9 | 8 | 19 |
| RESIDUAL25 | baseline/experimental | 2.64 | 0.38 | 11 | 9 | 19 |
| E0_GENERIC | baseline/experimental | 1.90 | 12.72 | 10 | 0 | 19 |
| WRP_KVAE_ONLY | baseline/experimental | 1.69 | 0.17 | 10 | 9 | 19 |
| COPY | baseline/experimental | 0.00 | 0.00 | 0 | 9 | 19 |

### D028D: tất cả phương pháp trên bảng rank19 gốc

| Phương pháp | Vai trò | Mean gain % | Median gain % | Thắng input | Thắng SM | Số deg |
| --- | --- | --- | --- | --- | --- | --- |
| GT | baseline/experimental | 100.00 | 100.00 | 19 | 19 | 19 |
| D028_EQ_M2 | baseline/experimental | 17.05 | 13.35 | 13 | 10 | 19 |
| SIDE_WPE_EQ | baseline/experimental | 11.50 | 5.58 | 13 | 8 | 19 |
| D028_EQ_M2_HALF | baseline/experimental | 11.30 | 5.66 | 14 | 8 | 19 |
| SPECIALIST_MILD | baseline/experimental | 11.04 | 5.49 | 13 | 9 | 19 |
| ROOM_POST_EQ | baseline/experimental | 10.88 | 6.97 | 14 | 9 | 19 |
| ROOM_CLIP_EQ | baseline/experimental | 10.85 | 5.42 | 14 | 9 | 19 |
| ROOM_SIDE_PROTECT | baseline/experimental | 10.64 | 5.40 | 15 | 9 | 19 |
| ROOM_EQ25 | baseline/experimental | 10.29 | 5.38 | 14 | 9 | 19 |
| ROOM_EQ50 | baseline/experimental | 9.91 | 6.33 | 15 | 9 | 19 |
| E0_GENERIC | baseline/experimental | 1.90 | 12.72 | 10 | 0 | 19 |
| COPY | baseline/experimental | 0.00 | 0.00 | 0 | 9 | 19 |
| CLIP_LOCKED | baseline/experimental | -1.37 | 0.00 | 0 | 9 | 19 |
| ROOM_LOCKED | baseline/experimental | -3.43 | -0.65 | 9 | 9 | 19 |
| WPE_LONG25 | baseline/experimental | -3.43 | -0.65 | 9 | 9 | 19 |


**Cách đọc gain:** mỗi degradation dùng metric đích tương ứng, lấy mean error trên các ca của degradation. Gain vs Input = 100 × (error_input − error_method) / error_input. Mean gain là trung bình bằng trọng số theo 19 loại, không phải % cải thiện nghe. So trực tiếp SM dùng mẫu số error_SM. Khi mẫu số gần 0, gain có thể rất âm; clean không dùng mẫu số 0. Oracle/GT và label-known diagnostic không là ứng viên blind. Nhiều p19 là proxy trùng họ như brightness/darkness, reverb; không quảng bá là evaluator paper chính thức.


### D028_EQ_M2 vs SonicMaster Generic: 19 lỗi đơn

| Degradation | SM gain vs input % | EQ_M2 gain vs input % | EQ_M2 gain vs SM % | Ca |
| --- | --- | --- | --- | --- |
| airiness | -7.66 | 1.98 | 8.95 | 18 |
| big_room | -42.37 | -10.78 | 22.19 | 36 |
| boominess | 12.72 | 16.24 | 4.03 | 18 |
| brightness | 92.61 | 76.75 | -214.48 | 18 |
| clarity | 23.38 | 2.17 | -27.68 | 18 |
| clipping | 72.36 | 21.71 | -183.30 | 18 |
| compression | -64.66 | 35.51 | 60.84 | 18 |
| darkness | -54.63 | -17.00 | 24.33 | 18 |
| destereo | -4.67 | -0.04 | 4.43 | 18 |
| microphone | 81.95 | 77.09 | -26.92 | 18 |
| mixed_room | -48.07 | -9.90 | 25.78 | 36 |
| muddiness | 37.47 | 43.04 | 8.90 | 18 |
| punch | -205.48 | 5.84 | 69.18 | 18 |
| real_rir | -0.59 | -3.13 | -2.53 | 12 |
| small_room | -34.54 | -5.48 | 21.60 | 54 |
| vocals | 42.76 | 20.02 | -39.73 | 18 |
| volume | 36.35 | 15.46 | -32.83 | 18 |
| warmth | 72.83 | 41.10 | -116.78 | 18 |
| xband | 26.36 | 13.35 | -17.67 | 18 |


**Hạn chế:** real RIR, small/big/mixed room, darkness, destereo vẫn không cải thiện hoặc âm so với input. Việc hơn SM ở reverb không đồng nghĩa sửa được reverb. Brightness, clipping, vocals, warmth, microphone, volume còn thua SM theo metric đích. Punch/compression là đóng góp mạnh; trung bình SM bị kéo xuống bởi một số lỗi lớn. Nghe thực tế chưa xác minh xếp hạng EQ_M2.


### Tổng quan short validation D028B

| Method | NMSE | MR_STFT | LSD_dB | Mel_SSIM | LUFS_error | side_NMSE | envelope_dB_MAE | PQ | FAD_CLAP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COPY | 0.32233 | 0.41918 | 4.77886 | 0.85286 | 3.50366 | 1.59858 | 3.94143 | 7.54872 | 0.06713 |
| E0_GENERIC | 0.80785 | 0.90695 | 11.60776 | 0.49682 | 10.23230 | 1.28172 | 10.46294 | 7.73695 | 0.22597 |
| D028_EQ_M2 | 0.27654 | 0.40123 | 4.48412 | 0.86778 | 2.36231 | 1.40019 | 2.82040 | 7.63528 | 0.05404 |
| D028_EQ_M2_HALF | 0.29004 | 0.39920 | 4.56657 | 0.86212 | 2.83663 | 1.48493 | 3.26489 | 7.60999 | 0.05850 |

### D028E: tất cả cấu hình, 90 giây

| Method | NMSE | MR_STFT | LSD_dB | Mel_SSIM | LUFS_error | side_NMSE | envelope_dB_MAE | PQ | FAD_CLAP | seam_derivative_error_dB | seam_level_jump_error_dB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COPY | 0.47530 | 0.61737 | 7.57242 | 0.74713 | 9.71519 | 0.74835 | 9.93995 | 7.39499 | 0.18803 | 10.21880 | 0.59808 |
| D028_EQ_M2 | 0.41050 | 0.57804 | 6.12143 | 0.80804 | 6.73886 | 0.66200 | 6.84208 | 7.49440 | 0.13048 | 7.26894 | 0.70213 |
| D028_EQ_M2_HALF | 0.43664 | 0.59541 | 6.80595 | 0.78025 | 8.29648 | 0.68555 | 8.35809 | 7.47195 | 0.15620 | 8.72322 | 0.63101 |
| E0_GENERIC | 1.20077 | 1.01138 | 12.02430 | 0.47397 | 9.14764 | 0.82272 | 10.43800 | 7.41137 | 0.29005 | 12.25586 | 1.12327 |
| EQ_M2_FULLTRACK | 0.40949 | 0.56800 | 5.99576 | 0.81072 | 6.78946 | 0.67875 | 6.77180 | 7.50068 | 0.13011 | 7.10950 | 0.67088 |
| EQ_M2_HALF_FULLTRACK | 0.43656 | 0.59106 | 6.74423 | 0.78178 | 8.32584 | 0.69856 | 8.32740 | 7.47506 | 0.15601 | 8.63264 | 0.61611 |
| EQ_M2_HALF_OLA_GLOBAL_M2 | 0.43769 | 0.59538 | 6.78310 | 0.78107 | 8.33242 | 0.69975 | 8.36399 | 7.47393 | 0.15620 | 8.68180 | 0.63122 |
| EQ_M2_OLA_GLOBAL_M2 | 0.41236 | 0.57708 | 6.07507 | 0.80931 | 6.81442 | 0.68206 | 6.84947 | 7.49888 | 0.13047 | 7.22284 | 0.69874 |
| GT | 0.00000 | 0.00000 | 0.00000 | 1.00000 | 0.00000 | 0.00000 | 0.00000 | 7.84258 | 0.00000 | 0.00000 | 0.00000 |


FULLTRACK chạy trên cả waveform và M2 đọc đặc trưng toàn bài; OLA_GLOBAL_M2 ghép EQ từ cửa sổ rồi mới master. D028E dùng 11 cửa sổ cho 90s, chấm perceptual đoạn trung tâm 10s (không phải nghe trọn bài). FULLTRACK thắng SM Generic trên 9 metrics tổng quan trên, nhưng seam-level error của COPY thấp hơn; các cấu hình không thắng nhau đồng đều. Không xếp hạng 19 single-degradation từ 4 điều kiện mixed/clean.


### D028F: robustness với prompt

| Method | Mean gain % | Median gain % | Thắng input | Thắng SM Generic |
| --- | --- | --- | --- | --- |
| GT | 100.00 | 100.00 | 19 | 19 |
| E0_CORRECT | -67.11 | 19.01 | 13 | 11 |
| D028_EQ_M2 | 17.42 | 8.06 | 12 | 10 |
| E0_GENERIC | -6.94 | 3.86 | 11 | 0 |
| D028_EQ_M2_HALF | 11.54 | 3.53 | 14 | 10 |
| E0_EMPTY | -6.62 | 1.74 | 10 | 9 |
| COPY | 0.00 | 0.00 | 0 | 8 |
| E0_WRONG | -11.24 | -1.35 | 9 | 9 |


SM prompt đúng có median tốt hơn, nhưng mean bị outlier darkness (−1.405,41%), punch, compression kéo thấp. EQ_M2 không nhận text, không phụ thuộc text nhưng không hỗ trợ điều khiển ý định người dùng; không thể tuyên bố prompt-aware tốt hơn. F nhỏ, cần thêm seed/track và severity.

## 3. Calibration và phân ranh khoa học

- D028A/B/D lock HALF; C lock RESIDUAL_EQ_HALF. Mean calibration objectives khoảng −0,04541 và −0,04173; reference 0. Giữ kết quả âm; không chọn FULL dựa validation rồi gọi independent test.
- B19 JOINT 450 validation/444 waveform distinct: 18 lỗi đơn sau khi loại real RIR không matched từ A19/K19. 19 cột proxy vẫn tồn tại. B20 462 validation, alpha 0 tại 435, alpha .5 tại 1 và alpha 1 tại 26 ca; NMSE B19 0,32873 và B20 0,32934. Không nhảy từ routing sang claim universal.
- C0 nghe có tên phương pháp: song040 giọng và nhạc cụ nhòe; song054 âm lượng rất thấp bản thô, HYB_MAS mất một phần trống; các ca khác có Copy Master tốt hơn. Ghi chú chi tiết trong [history](HISTORY_D01_D025.md). Không có nghe mù, MOS hoặc đánh giá listener độc lập.
- Mọi khác biệt protocol: sample rate, metric formula, số bài độc lập, prompt, duration, dataset/manifest, code/revision, normalization, split phải ghi trước. Báo cáo không chứa raw audio/embedding; cần artifact gốc để xác minh waveform lại.

## 4. Tại sao chưa thể gọi EQ_M2 là mô hình cuối?

EQ_M2 là kết hợp hai mạng EQ nhỏ và controller DSP, không phải end-to-end unified model. Chỉ có khả năng điều chỉnh waveform đã quan sát; không thể đảm bảo tái tạo thông tin không còn (clipping, mono, missing band). Đóng góp của WRP và specialist chưa chuyển thành lợi ích chung. TRACE/IFM là các thử nghiệm kiến trúc/điều kiện, chưa chứng minh kết quả vượt baseline.

## 5. Lộ trình cộng tác D029 (đề xuất, chưa thực nghiệm)

1. Tạo một giao diện waveform thống nhất, kiểm tra shape/sample rate/phase/canary, không dùng nhãn lỗi/GT trong inference.
2. D029A thử thứ tự xử lý và residual fusion cùng một tập cal/val, gồm EQ_M2, EQ_M2_HALF, SM, INPUT (chỉ mốc).
3. D029B tách spectrum, envelope, temporal, mid/side correction; đo xung đột; không gọi đây là orthogonal toán học nếu chưa chứng minh.
4. D029C học continuous fusion từ input với loss sạch, harm, preservation; không hard route. Tách fit và calibration theo track.
5. D029D distill sang student duy nhất; kiểm tra ablation donor và train-seed; không dùng oracle làm model inference.
6. D029E khóa cấu hình từ cal, kiểm tra mới 90s/mixed, prompt, nghe đồng mức và raw, test thật chỉ sau lock. So với SM có protocol matched; tránh dùng lại validation làm final test.
7. Các notebook nghiên cứu mới mặc định full/T4×2, atomic checkpoint local, resume khi bytes còn, không auto HF commit. Không hứa không lỗi hoặc lưu bền sau khi session mất.

**Research Compass:** mục tiêu cuối là một mô hình stereo full-band unified restoration + mastering có khả năng tổng quát hóa, không expert router/candidate selection/COPY fallback. Tiến độ 59% là ước lượng quản lý dự án đã dùng ở cuộc trao đổi, không phải xác suất công bố. Bản bàn giao không thay đổi kết quả khoa học.

## 6. Đọc và sử dụng repository
- [README](../README.md): bắt đầu, code example, file thiếu.
- [Integration guide](INTEGRATION_GUIDE.md): API, module, cách tái lập và khai báo phiên bản mới.
- [Weights manifest](../weights/manifest.json): binary, source, SHA.
- [Historical report index](HISTORICAL_REPORT_INDEX.json), [TRACE report index](TRACE_REPORT_INDEX.json): nguồn dữ liệu thực tế, phạm vi audit.
- [Historical D01–D025 full detail](HISTORY_D01_D025.md); [D026/IFM/TRACE full detail](D026_D027_TRACE.md); [all notebook paths](NOTEBOOK_CATALOG.csv).


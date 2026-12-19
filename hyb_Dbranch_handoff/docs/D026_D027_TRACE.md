# D026, D027/IFM và TRACE — cập nhật 19/12/2026

D026 là nhánh học chọn tham số/phương án của Hybrid; IFM và TRACE là nhánh tìm mô hình hợp nhất. NMSE, sample rate, độ dài, loại lỗi và cohort khác nhau. Không xếp hạng chung với D028 nếu chưa tái chạy trên cùng waveform. Các bảng là bằng chứng từ các báo cáo đã lưu, không phải lần chạy mới.

## D026EQ2 và D026M2

**Bối cảnh:** D025EQ1/M1 có mạng nhỏ học hiệu chỉnh phổ và controls mastering nhưng cấu hình khóa bảo thủ. D026 học lựa chọn từ 99 đặc trưng waveform, phạt nguy cơ gây hại, nhằm kiểm tra mất mát do lựa chọn khi không biết nhãn.

| Nghiên cứu | Tài nguyên, triển khai | Ca | Kết quả đáng chú ý |
|---|---|---:|---|
| EQ2 | EQ16, EQ32, EQ_TF32, EQ1_LOCKED, DSP_EQ; predictor utility + risk | 198 | NMSE COPY 0,19254, EQ32 0,14531, EQ2_ROUTED 0,15588; task-error 0,13354 / 0,07867 / 0,09190. EQ32 riêng tốt hơn router theo hai cột này. |
| M2 | LEARNED_ALL, LEVEL_DYN, SPECTRAL, M1_LOCKED, M2_ROUTED, FIXED_RMS3 | 72 | NMSE COPY 0,30890; LEARNED_ALL 0,25868; M2_ROUTED 0,24440. Task-error lần lượt 0,13163; 0,12600; 0,12429. |

Cả hai có COMPLETE, objective/PQ/FAD true, test_used=false nhưng **waveform_exact_preflight=false** do dùng RESTORATION64_BANK_PROXY_AUDIT_V2. So sánh lịch sử với SM chỉ có ý nghĩa trong protocol proxy, không xác nhận waveform parity hoàn chỉnh.

**Kế thừa:** D028 dùng checkpoint eq_models.pt và master_controller.pt từ **D025EQ1/D025M1**, không cần predictor router D026. Tên D028 “M2” là cách gọi pipeline learned mastering; không đồng nghĩa checkpoint là utility_router.joblib của D026M2. Source: notebooks/training_and_prior; số liệu: reports/history/D026*. Kết quả gợi ý phát huy dự đoán liên tục, không mặc định hard selection là cải thiện.

## D027 IFM — Intervention-Consistent Flow Matching

Từ các thất bại fidelity/consistency: nếu xử lý biến đổi mục tiêu A đồng thời input có nuisance B cần giữ, output nên giữ B. Học thêm transport-consistency ngoài FM/endpoint. Điều kiện giao hoán/khả nghịch là kiểm định, không giả định biết mọi B trong thực tế.

| ID | Câu hỏi / phương pháp | Kết quả trong review |
|---|---|---|
| A | CPU, 336 quartet, 12 bài; COPY, DSP_FIXED, ORACLE_TARGET | Consistency tốt không đồng nghĩa sửa đúng; DSP_FIXED vẫn làm xấu 24/48 identity. Không train. |
| B | Hook SM thực, gain và swap; 24 case, 72 endpoint rows | Fidelity và quan hệ biến đổi suy giảm sau codec/flow; phép đo velocity hữu hạn có chỗ thiếu ổn định. Không phân chia lỗi theo nhân quả. |
| C | FM, ENDPOINT, TRANSPORT, IFM × 3 seed, stereo 22,05 kHz, ~1,486 s; 600 update/model | Tăng consistency, giảm chỉnh sai sạch nhưng không thắng FM vững. 12 weight cuối; calibration 10 bài; D nhận weight khóa C. |
| D | Dùng nguyên 12 trọng số C, 336 ca validation, 4.704 dòng | Mean NMSE có lợi cho IFM nhưng chủ yếu một bài/một seed; spectral, identity còn yếu. |
| E | Backbone multiscale, 12 model mới cùng plan D | Không tái hiện lợi ích IFM: mean NMSE cao hơn FM cả bảy regime. |
| F | Digits 8×8, 24 ảnh validation, 672 ca, 12 weight | Tốt hơn FM trên sáu nhóm suy giảm, ENDPOINT gần bằng, identity/harm chưa đạt; không là bằng chứng âm nhạc. |

**Quyết định:** IFM V1 không đủ cơ sở thay thế SM. Giữ kết quả âm tránh lặp lại giả thuyết. Review chi tiết: [A](reviews/D027A_Review.md), [B](reviews/D027B_Review.md), [C/F](reviews/D027CF_Review.md), [D/E](reviews/D027DE_Review.md). Code và README gốc: [branches/IFM](../branches/IFM/). Trọng số IFM không thuộc bộ 6 trọng số Hybrid; cần archive C gốc và manifest để chạy D đúng lịch sử.

## TRACE — từ waveform surrogate đến latent và conditional distribution

Mục tiêu dài hạn: mô hình blind unified, không chọn expert/candidate, giữ nội dung; học phần có thể khôi phục từ quan sát và phần mơ hồ. Không phải cùng nhánh/version với D028 Hybrid.

| Stage | Thiết kế / nguyên do | Kết quả và quyết định | Code / README |
|---|---|---|---|
| TRACE-A | Oracle feasibility, 438 ca, 18.834 records, nhiều nguồn waveform. Không train. | Giới hạn kỹ thuật và oracle; không có bằng chứng blind từ oracle. | [A](../branches/TRACE_A_5GPU/README_VI.md) |
| TRACE-B / B0 / B1 | Universal operator embedding; học biểu diễn từ audio rồi chuyển sang nội dung khác; waveform deterministic pilot. | B1 không vượt COPY/DIRECT nhiều nhóm; cần chống co embedding và operator vật lý. | [B](../branches/TRACE_B_5GPU/README_VI.md) |
| TRACE-B2 | DIRECT, ANTI, PHYS, UNIFIED, 16 kHz stereo; 3 seed chuẩn, 2 job loại nhóm operator khi train. | M19 V4 kiểm định lại weight/waveform; J2 là job chuẩn có nguồn gốc verified. J0/1 alternate artifacts; J3/4 held-out train không gộp như seed. | [B2](../branches/TRACE_B2_5GPU/README_VI.md), [POST V4](../branches/TRACE_B2_POST_M19_REEVAL_V4_5GPU/README_V4.md) |
| M19 | 19 proxy R64, 768 cases; 57.960 records trong merger V4. | 16 kHz không đo airiness đầy đủ; upsample 44 kHz không tái tạo băng cao; không FAD/PQ hoặc measured IR trong diagnostic M19. | [M19](../reports/trace/TRACE_B2_REEVAL_M19_DIAGNOSTICS/README.txt) |
| TRACE-C0 | Baseline full-band, matched waveform, SM generic/specific, VAE; neo phép so sánh 44,1 kHz. | 252 degraded severity 2 + 12 clean cho FAD; không coi VAE_CLEAN là baseline triển khai. | [C0/B3](../branches/TRACE_C0_B3_5GPU/README_VI.md) |
| TRACE-B3 | Waveform context, ablation matched 2 seed. | DIRECT NMSE44 0,32976 so với COPY44 0,32819 trên degraded; thêm biến thể không mặc định tốt hơn. | [Diagnostic](../reports/trace/TRACE_C0_B3_FULL_DIAGNOSTICS/README.txt) |
| TRACE-C1/LRR | Learned recoverability/signature/sensitivity; calibration, retrieval, standard và holdout family. | SCREEN_NOT_MET: standard LRR NMSE44 0,33067 vs DISTORTION 0,32996 (+0,217% lỗi); ba seed đều không cải thiện; success 21,34%; clean/harm không đạt. | [C1](../branches/TRACE_C1_LRR_5GPU/README.md), [screen](../reports/trace/TRACE_C1_FULL_DIAGNOSTICS/C1_SCREEN.json) |
| TRACE-C1R-A/B | Oracle operator + structured physical projection. B single seed 83, 240 ca, 2.640 rows, PILOT, 300 updates. | Toán học verified, COPY NMSE 0,59212 → COPY_PROJECTED 0,09591 nhờ biết operator; các oracle LRR/distribution prior screens false. Không gọi là blind win. | [C1R](../branches/TRACE_C1R_ORACLE_PROJECTION_DUAL_GPU/README_VI.md) |
| TRACE-K01 | Native KVAE và Oobleck, 324 ca, 4.992 rows, PILOT, không train. | KVAE input roundtrip relative gain 70,26%, CI favors. Đây là fidelity codec, không phải tỉ lệ phục hồi GT. | [K](../branches/TRACE_K_NATIVE_FLOW_DUAL_GPU/README_VI.md) |
| TRACE-K2 | Direct vs paired latent flow, native codec + projection, 240 ca, 10.560 rows. | KVAE COPY_PROJECTED gain 22,97%, KNOWN_MINNORM 31,99% theo screen; DIRECT_WRP_PROJECTED 0,47%, CI không favor. Oobleck direct WRP gain −3,31%. Known projection là privileged diagnostic; deterministic flow không vượt direct ổn định. | [K](../branches/TRACE_K_NATIVE_FLOW_DUAL_GPU/README_VI.md), [screen](../reports/trace/TRACE_K_K2_PILOT_MERGED_5e921f212945_reports/SCREEN.json) |
| TRACE-K3 | Frozen pretrained SM, native30 và context khác; audit phần mơ hồ. | PILOT 288 case-context/240 vật lý, 5.472 rows; mọi screen gain ≥5% + CI đều false. Chưa chứng minh pretrained output giúp phần mơ hồ so với projected baseline. | [K3](../branches/TRACE_K3_PRETRAINED_AMBIGUOUS_DUAL_GPU/README_VI.md) |
| TRACE-C2A | Recoverability-Constrained Conditional Distribution Learning: học phân phối phần tự do thay vì dự đoán duy nhất. | Có code/pilot protocol, chưa tìm thấy báo cáo kết quả trong hồ sơ kiểm kê; chưa khẳng định tiến triển. | [C2A](../branches/TRACE_C2A_CONSTRAINED_DISTRIBUTION_DUAL_GPU/README_VI.md) |

Một số notebook TRACE lịch sử chạy **một GPU/phiên**, không được mô tả là đã nâng cấp T4×2. Với nghiên cứu mới dùng hai GPU thật, giữ kế hoạch thực nghiệm. Không trộn kết quả revision cũ/mới. SYNTHETIC_QA chỉ test luồng code, không phải kết quả thực nghiệm.

### Hướng chuyển giao
- KVAE là ứng viên mạnh về fidelity roundtrip, không chứng minh tự khôi phục.
- Consistency/projection chỉ là ràng buộc; không tự sinh lại thông tin đã mất. Đánh giá đúng nhiệm vụ mơ hồ, clipping, mono, room.
- D029 nên dùng EQ_M2 làm baseline và kiểm chứng bổ trợ, hoặc distill thành student dùng chung. Không lấy oracle/GT/task-label theo ca điều khiển phương pháp triển khai.
- Xem [TRACE report index](TRACE_REPORT_INDEX.json) để biết archive nguồn và hash. Không có đầy đủ trọng số TRACE; phải có đúng dataset và artifact theo README gốc.

# D027-TRACE-A — 5 GPU parallel feasibility benchmark

Đây là nhánh TRACE, không phải D027-IFM. Mục tiêu kiểm chứng giới hạn của tái tạo waveform nhiều nguồn, chưa huấn luyện TRACE model, chưa chứng minh superiority hay novelty.

## Chạy ngay

1. Import 5 notebook `00_TRACE_A_GPU1.ipynb` đến `04_TRACE_A_GPU5.ipynb` vào 5 phiên GPU được nền tảng cho phép. Mỗi notebook đã có shard ID khác nhau. Không dùng nhiều tài khoản để vượt quota. Các notebook tự chứa runtime, không cần tải source .py riêng.
2. Gắn cùng phiên bản **Restoration64**, **ResearchBank v1 Final** đã giải nén, **D025A1 FULL CandidateBank** (ZIP hoặc thư mục đủ marker), **Checkpoints_2** (D025CL1 và D025R1, hai bundle riêng). Internet On để sửa dependency nếu thiếu / resolve metadata model khi cần. Chọn GPU; Persistence Files only nếu có. HF token không cần mặc định.
3. Giữ `MODE='FULL'` ở cả 5 và Save Version → Save & Run All. Có thể chọn SMOKE (2 ca/shard, tổng 10) để thử môi trường, hoặc PILOT (8 ca/shard, tổng 40). FULL kiểm tra canary thật ở case đầu, tự chạy tiếp, không phụ thuộc pilot hay GPU khác. SMOKE/PILOT là run riêng, không tự resume vào FULL. Cả 5 shard phải dùng cùng MODE và dependency versions.
4. Theo dõi `[SHARD PLAN]`, `[DEPENDENCY PREFLIGHT PASS]`, `[MODEL FUNCTIONAL PREFLIGHT PASS]`, `[REAL CASE CANARY PASS]`, `[EARLY PILOT COMPLETE]`, và `[TRACE A SHARD COMPLETE]`. ETA tính từ các ca mới nhất, không phải cam kết walltime. Nếu lỗi, giữ FAILURE.json, log, và local snapshots. Chỉ rerun shard lỗi; không cần rerun 4 shard khác nếu identity vẫn giống.
5. Khi hoàn tất, import `05_TRACE_A_MERGE_CPU.ipynb` (CPU). Add Input output của 5 notebook đã lưu, không gắn lại Bank. Nếu thấy nhiều run, đặt `SHARD_OVERRIDES` bằng danh sách 5 đường dẫn ZIP report/thư mục output cụ thể. Merge từ chối thiếu, trùng hoặc mixed identity.
6. Gửi `TRACE_A_FULL_FINAL_*.zip` cho ChatGPT để phân tích. WAV nghe thử nằm trong `audio/` của mỗi shard; không nằm trong ZIP report nhỏ.

## Inputs cần xác minh

- ResearchBank: `RESEARCHBANK_COMPLETE.json`, inventory, cache, assets. Không copy toàn bộ Bank vào working.
- A1: `A1_COMPLETE.json`, `A1_OBJECTIVE_COMPLETE.json`, `run_identity.json`, `split.json`, `input_features.csv`, `candidate_metrics.csv`; `case_plan.json` nếu có. ZIP thật đã kiểm tra 438 ca, 16622 metric rows, 15 labels. Không có toàn bộ candidate waveform trong A1 ZIP.
- Restoration64: manifest, degradation generator, metadata, evaluation_cases, audit CSV/NPZ, ground_truth. Generator và source waveform được kiểm tra SHA256.
- Checkpoints_2: D025CL1 + D025R1, mỗi bundle có expert_weights.pt, expert_lock.json, training_protocol.json, split_protocol.json, data_identity.json. Loader chấp nhận cả extracted/zip.
- Không cần A2P, PREP, B2, HF checkpoint cũ. Nếu auto discovery mơ hồ, cấu hình đường dẫn thực trong /kaggle/input qua *_OVERRIDE. RIR_OVERRIDE chỉ dùng nếu case plan có real_rir.

## Sharding / khoa học

Case-level sharding: 88, 88, 88, 87, 87; phân tầng partition/kind/severity, trộn các nhóm sớm. 180 fit / 60 calibration / 198 validation theo A1. 12 test tracks bị loại trừ. Cân bằng theo số ca, không cam kết runtime từng GPU bằng nhau hoặc tăng tốc đúng 5x. GPU khác nhau có thể tạo sai khác nhỏ; ghi hardware, yêu cầu phần mềm đồng nhất. Mỗi ca tái tạo 30s stereo float32 đúng source; chấm center 10s 44.1 kHz. Dùng Bank latent chỉ khi exact waveform hashes; nếu không exact, phải qua numeric audit và encode/flow lại, không giả tái sử dụng cache. Mỗi ca chạy đủ 43 method rows, 18834 rows FULL (bao gồm unavailable rows, không có điểm giả). GT chỉ dùng oracle/metrics, không tạo candidate. Operator-aware oracle biết tham số degradation thực, là diagnostic privileged, không được báo như inference. Một số operator inversion là xấp xỉ/regularized. Oracle tối ưu dưới ràng buộc; không phải mathematical upper bound tuyệt đối. Không có 19/19 tasks: A1 chỉ bao phủ 15 labels kể cả clean, mono và mixed3. Không có PQ/FAD, mastering training hay human listening test trong TRACE-A.

Pool: 27 ứng viên gồm COPY, 13 raw, 13 safe; thêm GT, E0_SPECIFIC, VAE_RECON làm đối chứng; 13 oracle/diagnostic: GLOBAL_WITH_COPY, GLOBAL_NO_COPY, GLOBAL_CONVEX_NO_INPUT, GLOBAL_CONVEX_WITH_INPUT, LOCAL_TIME_NO_INPUT, LOCAL_TIME_WITH_INPUT, TF_NO_INPUT, TF_WITH_INPUT, MID_SIDE_ORACLE, OPERATOR_PRIOR, RECOVERABILITY_ORACLE, TRACE_CONSTRAINED_ORACLE, TRACE_PRIVILEGED_ORACLE. Chi tiết công thức ở runtime/trace_oracle.py trong gói source. Mỗi oracle chạy trên waveform thật cùng case, không tính metric từ weighted average điểm lịch sử. A1 scores chỉ so sánh provenance.

TRACE feasibility guard: giảm task artifact proxy tối thiểu 5%, NMSE tối thiểu 1% so với COPY, không component harm >5%, peak guard, effective input change >1e-5. Đây là threshold nghiên cứu tạm khóa, chưa validated perceptual. Clean control có thể giữ input. Không có phương án đủ tốt thì UNAVAILABLE_OR_FAILED (NMSE null), không thay bằng COPY. Coverage và success trên toàn degraded set bắt buộc báo cạnh mean NMSE trên available. Không so sánh available-only như full cohort. `paired_comparisons.csv` là so sánh trên giao các ca có kết quả, kèm coverage và CI track-level bootstrap; không phải kết quả independent test. Các metrics proxy (paper task distance, re-degradation consistency, phase, spectral, stereo, clipping regions) cần phân tích theo task, không kết luận chất lượng nghe chỉ từ NMSE.

## Checkpoint mới — compute first

Atomic unit JSON mỗi ca, snapshot ZIP local mỗi 300 giây **tại biên ca** và cuối run, giữ snapshot gần nhất + trước đó/đang upload. Không auto-resume, không backpressure, không flush/join/wait HF cuối phiên. `ENABLE_HF_BACKUP=False` mặc định. Nếu bật `True`, đặt HF_REPO là private dataset của bạn, Kaggle Secret HF_CHECKPOINT_TOKEN; snapshot metrics/audit upload bằng subprocess, kiểm tra readback, chỉ một upload đang chạy, các đợt sau coalesce. Không upload raw audio/model. Lỗi mạng không chặn compute. Việc nén/lưu snapshot local có I/O ngắn; nếu mất toàn bộ working, local snapshot có thể mất; snapshot cloud thành công là giới hạn recoverability, không bảo đảm mất tối đa 5 phút. Không có loader resume tự động trong release này. Final Kaggle report không đòi cloud VERIFIED. Không dùng token trong cell hay chia sẻ token.

## Reports

- `case_metrics.csv`: từng case/method, NMSE/SDR/SI-SDR, STFT, phase, artifact proxy, raw/effective copy, success, status.
- `summary.csv`: partition/kind/method, coverage, failure, mean metrics, degraded success.
- `paired_comparisons.csv`: pairwise delta, matched coverage, track bootstrap CI, win/harm10.
- `validation_headline.csv`: headline validation subset; không test.
- `case_audit.json`, `run_identity.json`, `hardware_audit.json`, completion markers: provenance, identity, hashes.

## Validation done / limits

- Validated all notebook JSON and Python cells; embedded runtime SHA256 checked; actual A1 manifest coverage and reserved-track exclusion verified.
- Synthetic stereo tests for oracle math, known gain inverse, COPY rejection, local periodic checkpoints, CPU merge of five synthetic shards and missing-shard rejection. Synthetic test results are not music benchmark results.
- No real Kaggle GPU execution, no access to real 18GB ResearchBank / model checkpoint weights / full Restoration64 waveforms in local QA, no HF upload test. First real case on each GPU must pass. Actual runtimes unknown. No result or scientific improvement claimed yet.

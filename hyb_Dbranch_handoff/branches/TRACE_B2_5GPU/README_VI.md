# D027-TRACE-B2 — Physics-grounded Compositional Operator Learning

## Mục tiêu
Một mô hình phục hồi dùng chung, không hard routing, không COPY fallback, có khả năng thích nghi với operator chưa gặp. Đây là nghiên cứu waveform surrogate, chưa phải SonicMaster latent Flow Matching hay mastering model. TRACE-B1 không vượt COPY/DIRECT ở nhiều nhóm; B2 kiểm chứng giả thuyết chống co embedding và học operator có cấu trúc vật lý. Không bảo đảm thành công.

## Chạy 5 GPU
- Import `01` đến `05` vào năm phiên Kaggle GPU độc lập (mỗi phiên sử dụng một GPU). JOB_ID đã đặt sẵn. Gắn duy nhất Restoration64 đúng phiên bản B/A. Không cần Bank, A1, A2P, Checkpoints_2, B model weights hoặc B MERGE.
- GPU 1–3: seed 31, 59, 83; GPU 4: loại echo khỏi tất cả training chains; GPU 5: loại clipping/dynamics khỏi tất cả training chains. Mỗi GPU chạy DIRECT, ANTI, PHYS, UNIFIED trên cùng sampling/updates; COPY chỉ đối chứng.
- FULL: 2000 updates mỗi model, effective batch 8, microbatch 2, 16 kHz stereo, 32768 samples (~2.05 s). 20 trained models, 40000 optimizer updates, 444 cases/job, 11100 metric rows. MICROBatch có thể giảm xuống 1 nếu OOM, nhưng để cùng scientific identity hãy sử dụng cùng config trên cả 5 job. Không coi nhiều seed là bài nhạc độc lập. Cùng updates/inputs/2 lần restorer, không phải cùng FLOPs (auxiliary forward và consistency có chi phí khác nhau).
- SMOKE tùy chọn: 3 updates mỗi model và 12 cases; không gộp chung với FULL. CPU SYNTHETIC QA 4 updates chỉ kiểm tra kỹ thuật, không đánh giá hiệu quả.
- Notebook tự kiểm tra SHA của Restoration64 manifest, metadata, generator, WAV và chính xác fingerprint resampled audio cùng eval plan 444 cases của B. Nếu B PARITY không qua, không tắt assert: kiểm tra môi trường B cũ NumPy 2.1.3, SciPy 1.16.3, soundfile 0.14.0. Cần cùng dữ liệu và config toàn bộ 5 job. Không mở 12 reserved test tracks. 30 fit + 12 validation; calibration 10 tracks không dùng để huấn luyện. Validation đã được xem ở B, chỉ là development benchmark.
- Internet ON nếu cần cài thư viện; GPU accelerator. Snapshot atomic mỗi 300s tại biên update, cuối variant. HF OFF mặc định; optional ENABLE_HF_BACKUP=True + HF_REPO private + Kaggle secret HF_CHECKPOINT_TOKEN. Worker riêng không chờ commit, không ép final commit. Không auto-resume. RESTORE_ZIP chỉ dùng khi cần và identity khớp (bao gồm hardware/library config), với working directory mới. Local checkpoint không bảo vệ khỏi mất cả session; remote snapshot chỉ an toàn sau readback xác minh.
- Save Version / Run All. Giữ đủ `TRACE_B2_FULL_J*_reports.zip` và `TRACE_B2_FULL_J*_models.zip`. Không trung bình trọng số.

## Ablation
DIRECT: chung encoder và 2 lần shared restorer, có loss clean preservation và harm penalty.
ANTI: DIRECT + forward CNN cross-content + probe signature supervision + same-operator signature alignment. 12 chiều code đầu được supervise bằng response cố định của canonical stereo probe; không phân loại nhãn. Target chỉ được sử dụng trong training hoặc đánh giá diagnostic.
PHYS: cùng ANTI, nhưng forward là hai stage liên tục cùng kiến trúc gồm spectral response 8 knots, fractional delays, nonlinear clipping strength, dynamics envelope, mid/side và balance. Không nhánh chọn tác vụ, không biết operator thật tại inference; phạm vi vật lý hữu hạn và không đảm bảo đại diện mọi operator.
UNIFIED: PHYS + correction dựa trên learned operator residual, confidence và local perturbation transmission map; frozen forward trong consistency loss tránh gradient collusion. Sensitivity chỉ là proxy cho perturbation transmission cục bộ, KHÔNG phải Jacobian đầy đủ hay bằng chứng xác định được thông tin đã mất. Không có cơ chế COPY fallback. Mô hình chưa được đánh giá về mastering.

## MERGE
1. Khi 5 GPU xong, upload 5 reports (không cần model ZIP) vào dataset. Tốt nhất giải nén mỗi report vào thư mục riêng `job_0`...`job_4` rồi nén chung một ZIP không lồng ZIP. MERGE cũng nhận ZIP trực tiếp, outer ZIP và thư mục giải nén nhiều cấp với marker còn nguyên. Không trộn B và B2.
2. Import `06_TRACE_B2_MERGE_CPU.ipynb`, gắn dataset reports, CPU (None), Run All. EXPECTED_MODE FULL. Mỗi report có marker và SHA256 per member, kiểm tra chung scientific identity, 444 plan, đủ methods/rows, history hoàn thành, duplicate/missing jobs, COPY parity giữa B2 và lịch sử B.
3. Output `TRACE_B2_FULL_MERGED_reports.zip`; file CSV lịch sử B được xuất riêng. Lưu model ZIP để kiểm tra trọng số sau. Ba seed chính average theo case trước bootstrap theo track; held-out jobs riêng (chỉ một seed mỗi họ). Các bảng chính: main_degraded, main_3seed_regimes, macro_regimes (không clean), clean_controls, by_job_task, heldout_families, paired_main_comparisons, operator_diagnostics (embedding variance/effective rank, signature, shuffled forward, residual và sensitivity). So với B cũ có khác số update (1500 vs 2000) và architecture/loss; B2 ablation nội bộ là đối chứng chính.

## Quyết định nghiên cứu
Đặt mục tiêu sơ bộ NMSE giảm >=15% vs COPY, Harm10 <=5%, proxy success >=60%, clean NMSE <=0.001, UNIFIED vượt DIRECT trên các nhóm OOD. Báo cáo cả failure/coverage, macro, per-regime, confidence intervals, seed spread. Không phải cam kết kết quả; không lấy success proxy làm listening score. Nếu forward/signature tốt nhưng restoration không cải thiện, xem xét coupling thay vì thêm specialist. Không dùng independent test cho tuning. Chỉ chuyển C (pretrained SonicMaster flow intervention) khi có bằng chứng trên validation và thí nghiệm giữ ngoài operator đủ tốt; cần lặp seed held-out để xác nhận. Full-song, text instruction, mastering và external/real-world vẫn chưa giải quyết.

## QA đã thực hiện
Xem QA.txt và SYNTHETIC_QA_REPORTS.zip: chạy thật 5 job CPU, 4 updates/model, 1950 metric rows; kiểm tra full-shape microbatch 2, checkpoint, merge recursively extracted, reject duplicate/missing/corrupt. Chưa chạy CUDA/Restoration64 thật hoặc HF network, chưa xác định runtime GPU hay chất lượng B2. Không sử dụng số liệu synthetic 4-update để khẳng định hiệu quả.

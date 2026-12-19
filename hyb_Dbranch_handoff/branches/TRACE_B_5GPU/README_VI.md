# D027-TRACE-B — Universal Operator Learning (5 GPU)

## Mục tiêu khoa học
TRACE-A đã gộp 438 cases, 18.834 records từ 5 shard. A là oracle benchmark, không phải 5 mô hình cần ghép trọng số. TRACE-B kiểm tra xem một encoder chung có thể học biểu diễn degradation từ audio và chuyển biểu diễn đó sang nội dung khác, và liệu sự giám sát này giúp phục hồi blind trên các điều kiện chưa gặp. Đây là pilot **deterministic waveform restoration**, chưa tích hợp SonicMaster, Flow Matching hay mastering; không phải model cuối cùng.

## Cách chạy trên Kaggle
1. Giải nén gói ZIP. `00_TRACE_B0_SYNTHETIC_CPU.ipynb` chỉ dùng để tái lập pilot đã chạy; không cần chạy lại.
2. Import đồng thời `01_TRACE_B_GPU1.ipynb` đến `05_TRACE_B_GPU5.ipynb` vào 5 notebook riêng. Gắn đúng dataset **Restoration64** đã giải nén (có `restoration64_manifest.json`, `metadata.csv`, `degradation_generator.py`, `ground_truth/song_*.wav`). Không cần ResearchBank, A1, A2P hoặc specialist checkpoints. `reference_contract.json` từ A đã nhúng vào mỗi notebook.
3. Chọn một GPU mỗi phiên, Internet ON nếu cần cài dependency thiếu. Cấu hình mặc định `MODE='FULL'`, `FULL_UPDATES=1500`, batch 8, 16 kHz stereo, patch 32768 samples (2,048 giây). Cả 5 job phải dùng cùng phiên bản notebook, cùng mode/updates/dataset và môi trường thư viện tương thích. Mỗi notebook sử dụng CUDA device 0, không phải cả hai GPU nếu Kaggle cấp T4 x2. GPU runtime và VRAM thực chưa được đo.
4. Chạy cả 5 notebook. Mỗi notebook kiểm tra imports, CUDA, manifest, SHA256 metadata/generator/WAV, split, rồi mới huấn luyện. Chỉ đọc waveform của 30 fit và 12 validation tracks, không đọc 10 calibration hay 12 test_reserved tracks. Không dùng test_reserved để chọn phương pháp.
5. Giữ cả `TRACE_B_FULL_J*_reports.zip` và `TRACE_B_FULL_J*_models.zip` trong output. Báo cáo và trọng số tách riêng. Khi hoàn tất 5 job, gắn 5 ZIP báo cáo (hoặc 5 thư mục report đã giải nén) vào `06_TRACE_B_MERGE_CPU.ipynb` hoặc gửi ZIP về để phân tích. Giữ riêng model bundles cho nghiên cứu kế tiếp; không lấy trung bình trọng số của các job.

## Phân bổ tài nguyên
| GPU | JOB_ID | Seed | Degradation loại khỏi toàn bộ training |
|---|---:|---:|---|
| 1 | 0 | 31 | Không |
| 2 | 1 | 59 | Không |
| 3 | 2 | 83 | Không |
| 4 | 3 | 31 | Echo (cả single lẫn mixed) |
| 5 | 4 | 31 | Clip và dynamics (cả single lẫn mixed) |

Mỗi job huấn luyện 3 variants x 1.500 updates (4.500 updates/job; 22.500 tổng), đánh giá 444 cases trên cùng plan x 4 methods = 1.776 records/job, 8.880 records tổng. Đây là 444 ca đánh giá chung, không phải 2.220 bài nhạc độc lập. 3 seed đầu cùng distribution; 2 job cuối là stress test held-out, không được tính như 2 seed bổ sung.

## Đối chứng và protocol
- COPY: input chưa xử lý.
- DIRECT: encoder + mạng restoration chung, supervised waveform objective.
- SELF_AUX: cùng inference architecture, học thêm forward operator trên chính nội dung nguồn.
- TRANSFER: cùng inference architecture, học forward operator trên nội dung khác có cùng quy luật degradation, thêm embedding consistency. Mỗi batch có hai tracks khác nhau. Tất cả inference restoration chỉ dùng degraded waveform; clean target, operator, nhãn, donor được dùng trong training/simulator/evaluation chứ không đưa vào restoration inference. Donor sạch chỉ đi vào phép kiểm tra forward-transfer riêng.
- Các variant dùng cùng restoration training pairs, số updates và cùng inference parameter count. Auxiliary variants có thêm forward network và training compute; không khẳng định matched FLOPs hay walltime. Timing và param count lưu riêng.
- 7 operators mô phỏng: gain, spectral, echo, clip, dynamics, stereo, bandwidth. Training gồm single, clean và 5 ordered pairs cố định. Evaluation: 21 single settings (ID, parameter shift, severity shift), 5 novel pairs, 5 reversed-order pairs, 5 alternate implementations, 1 clean control; mỗi setting có 12 development-validation tracks. Tổng 37 x 12 = 444, 432 degraded. Holdout jobs không chứa các operator bị loại ở bất kỳ training chain nào. Không chọn/tune checkpoint từ validation; dùng final update.
- Simulator TRACE-B mới, 16 kHz và đoạn 2,048s. Không cùng input geometry với TRACE-A 44,1 kHz center10s; không dùng NMSE A làm direct baseline hay tính Oracle Gap Closure trực tiếp. Cần chạy đối chứng SonicMaster thật cùng input và sample rate ở giai đoạn C; A chỉ dùng split, provenance và insight. Không có unseen real-world room impulse response thật ở đây; echo chỉ là temporal proxy. Unseen family là operator mô phỏng bị giữ ngoài training, không phải bảo chứng generalization vô hạn.

## Checkpoint
Mỗi ~300s tại biên update, và ở cuối từng variant, lưu checkpoint atomic chứa model, optimizer, history; snapshot ZIP có SHA manifest. Mặc định không có HF commit và không auto-resume. Để bật cloud backup tự chọn: `ENABLE_HF_BACKUP=True`, `HF_REPO='owner/private-repo'`, `HF_CHECKPOINT_TOKEN` trong Kaggle Secret (repo private). Worker upload/readback độc lập, không có wait/flush bắt buộc, gộp snapshot mới nhất. Không bảo đảm upload cuối hoàn tất nếu session bị tắt. Muốn restore: gắn snapshot ZIP đã xác minh, đặt `RESTORE_ZIP` và dùng fresh WORK_ROOT, giữ nguyên scientific identity/hardware/software. Không có remote restore tự động. Local checkpoint không cứu được dữ liệu khi mất toàn bộ session; cần Kaggle output hoặc remote snapshot đã verified. Không upload raw audio.

## Metrics và go/no-go
NMSE, SDR, log-spectrum error, high-band NMSE, RMS/stereo/crest/envelope errors, peak, harm10, proxy success, forward-transfer NMSE và embedding diagnostics. Proxy success chỉ là kiểm tra khách quan sơ bộ: cải thiện NMSE >=1%, proxy error >=5%, không thành phần proxy nào tăng quá 5%, thay đổi thực, peak guard. Echo proxy dùng NMSE; clipping proxy dùng crest factor (không phải đo trực tiếp clipping); các proxy chưa được chứng minh perceptual. Clean controls báo riêng. MERGE kiểm tra hash, identity, coverage, COPY parity; 3 main seeds được gộp theo từng case trước khi bootstrap theo track; held-out jobs riêng. Chỉ đi tiếp nếu có bằng chứng transferable representation và restoration hơn direct baseline trên OOD, kiểm soát clean/harm. Không tuyên bố thành công từ một score hoặc seed. Nếu chưa đạt, phân tích learning curve, donor transfer, operator ambiguity và architecture, rồi dùng protocol mới; không tune trên independent test.

## Kết quả CPU đã chạy
`B0_SYNTHETIC_REPORTS.zip` chứa merge thật của 5 job synthetic (4 kHz, 24 artificial signals, 100 updates mỗi variant, 78 evaluation cases/job; 6 synthetic validation tracks, 72 degraded cases). 3 main seed: COPY NMSE .153534; DIRECT .15161; SELF_AUX .15168; TRANSFER .15173. TRANSFER giảm 1,17% so với COPY, nhưng không vượt DIRECT. Chưa có bằng chứng scientific superiority. Pilot kiểm tra tính khả thi kỹ thuật, không đại diện full music. `QA.txt` ghi kiểm tra actual archives, checkpoint restore, malformed/missing/duplicate reports, FULL-sized tensor forward/backward và plan cardinality. Chưa chạy trên CUDA/Restoration64 thật, chưa kiểm tra HF upload network. Không có đảm bảo về runtime GPU.

## Tiếp theo sau B
TRACE-C: tích hợp representation vào pretrained SonicMaster thật và so sánh baseline, matched-budget post-processing, conditioning trong latent flow, data consistency; cùng cohort và cùng input geometry. TRACE-D: recoverability-aware unified generative training. TRACE-E: instruction-conditioned mastering. TRACE-F: independent 12 reserved tracks, external datasets, unseen operator/combination, full-song và listening tests. Chỉ gộp thành một model chung khi các thành phần được chứng minh hiệu quả. Các task C-F hiện là roadmap, chưa có notebook triển khai trong release B.

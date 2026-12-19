# TRACE-K3 — Pretrained SonicMaster Ambiguous-Information Audit

## Chạy trên Kaggle

- Import `01_TRACE_K3_PRETRAINED_AMBIGUOUS_DUAL_GPU.ipynb`. Notebook tự chứa mã nguồn và các bảng đối chứng lịch sử đã xác minh.
- Add Input: **Restoration64** (đúng bản đã dùng C1R/K2) và **ResearchBank v1 Final** (đúng bank C0/TRACE-A). Không cần K01/K2 reports, Checkpoints_2, model ZIP K2 hoặc C1R snapshot. K01/K2/C1R lịch sử đã nhúng vào runtime.
- Accelerator **GPU T4 ×2**, Internet ON, Persistence Files only nếu có. MODE=PILOT, Run All. Không âm thầm chạy GPU đơn.
- Kết quả: `/kaggle/working/TRACE_K3/TRACE_K3_PILOT_MERGED_*_reports.zip` và `*_snapshots.zip`. Gửi hai file này, không cần MERGE riêng, không có model ZIP mới.

## Câu hỏi đã khóa

SonicMaster pretrained có tạo thông tin hữu ích trên phần mơ hồ, vượt codec round-trip, COPY_PROJECTED và learned native latent baseline K2 không? K2 cải thiện chủ yếu clipping; K3 kiểm tra riêng nonclipping, stereo/joint side-band, bandwidth và clipping. Đây là phép kiểm tra **inference-only**, không huấn luyện và không chọn output tốt nhất theo từng case.

- Primary: `SHORT / SM_GENERIC_PROJECTED` so với `COPY_PROJECTED`, `NATIVE_PROJECTED`, `K2_KVAE_DIRECT_PROJECTED`. Cần giảm ambiguous NMSE >=5% và upper bound CI 95% của paired difference <0. Báo cáo riêng toàn nhóm ambiguous và nonclipping. Nếu chỉ tốt trên clipping, không tuyên bố generalization. Screen là tiêu chí thăm dò trên validation, không phải final hypothesis test đã đăng ký trước ở ngoài nghiên cứu.
- Secondary: task-informed prompt, WRP, raw blind NMSE/harm, wrong-gain projection, native context. So sánh thêm K01/K2 native/projected/direct/flow8 baselines khi đúng waveform hashes; CI bootstrap 10.000 lần theo track, case-weighted ratio (12 nguồn nhạc, không coi 240 ca là độc lập). Không dùng task prompt làm blind result.
- K2 model weights chưa được audit trực tiếp trong lượt này. Các bảng cũ là metric-level historical comparisons, không phải chạy lại model.

## Cohort và budget

240 ca C1R = 12 validation tracks x 20 cấu hình restricted noiseless operators. Context 4s, center 2s giống K2. 48 ca bổ sung (identity, mono, severe bandlimit, severe clipping x 12 tracks) với native 30s context, cùng center 2s. Giữ nguyên 4s context ở trung tâm, 13s trước/sau dùng cùng operator trên các tile, không thay đổi scored audio. Cấu hình delay và spectral dùng toán tử theo tile 100ms như C1R; không phải room/real-world restoration. Không mở fit, calibration hoặc reserved test audio.

Hai workers độc lập, mỗi worker 6 tracks, 120 short + 24 long = 144 context-cases. Hai prompt cho mỗi context, 10 Euler steps, guidance=1, seed=0; 576 flow calls của panel (không tính functional canary). Cùng pinned SonicMaster checkpoint, Oobleck, FLAN-T5-Large của C0. Native30 có 645 latent frames, short dùng dynamic latent length. Model output không clamp; không trim/pad trong vùng scoring. So sánh codec native K3 đúng encoder/decoder của SM; K01/K2 dùng padding khác nên chỉ so sánh trên audio đã hash-identical, không coi latent roundtrip hoàn toàn đồng nhất.

19 methods mỗi context-case:
- COPY, KNOWN_MINNORM, COPY_PROJECTED, COPY_WRONG_GAIN.
- NATIVE, NATIVE_PROJECTED, NATIVE_WRONG_GAIN (codec đúng context của pretrained SM).
- SM_GENERIC và SM_TASK: mỗi nhánh raw, WRP, PROJECTED, WRP_PROJECTED, WRONG_GAIN, WRP_WRONG_GAIN.
- WRP = y + (SM_decode - native_decode) với beta=1 cố định. Không tối ưu beta hay chọn giữa các output. WRONG_GAIN dùng forward operator có gain/pre-gain 1.2 lần, đo measurement consistency với operator thật.
- Projection dùng operator thật ở **diagnostic**; gain/side/cutoff/phase và clip inequalities là thông tin đặc quyền. Ambiguous NMSE là lỗi trên nullspace tuyến tính hoặc mẫu bão hòa, chuẩn hóa theo tổng năng lượng GT; không phải posterior recoverability chung. Correct projection không được xem là blind restoration.

Tổng **5.472** objective rows (4.560 short + 912 long). Fullband stereo 44.1 kHz, sample-aligned metrics: waveform/observed/ambiguous/measurement NMSE, Side/HF NMSE, phase, harmonic-related spectral proxy, clean preservation, harm10 và peak/clip fraction. Không FAD/PQ/listening, không mastering và không independent holdout.

## Preflight, provenance, resume

Runtime và historical references đóng gói kèm SHA256. Dependency preflight tái sử dụng bootstrap C0, gồm pyloudnorm, versions và API checks trước khi đọc audio. Bank manifest/inventory/revision bắt buộc; asset resolver kiểm tra file SHA theo original protocol, tái tạo local model view kể cả snapshot symlink bị mất. Chỉ exact-revision metadata, không tự chọn main. Xác minh Oobleck config/weights khớp K2. Native 30s hook/Euler parity + short 4s API canary chạy trên mỗi GPU. Tất cả 240 input/GT hashes phải khớp K2 trước panel inference. Merge kiểm tra CRC/SHA, worker identity, đầy đủ cases/method, short-long parity và lịch sử.

Auto resume ON; mỗi unit ghi atomic JSON/hash, snapshot từng worker mỗi 300 giây và khi hoàn tất. Local resume không bảo vệ mất toàn bộ working directory. `ENABLE_HF_BACKUP='AUTO'` bật remote nếu đã cấu hình `HF_REPO` (hoặc biến môi trường `TRACE_CHECKPOINT_REPO`). Dùng private Hugging Face **dataset** repo riêng và Kaggle Secret `HF_CHECKPOINT_TOKEN` có quyền ghi; không nhập token trong notebook. Không cấu hình thì thông báo rõ backup chỉ local. Khi bật, snapshot immutable upload + readback SHA, final backup phải VERIFIED. Không coi pending upload là durable. Các snapshot chứa metrics/identity, không waveform hay model weights mới. Backup riêng tài khoản chưa được test ở đây.

Recovery: attach final snapshots bundle ZIP hoặc thư mục Kaggle giải nén; notebook tự nhận diện bundle duy nhất nếu chưa có local run. Nếu có nhiều bundle, chỉ định `RESTORE_BUNDLE` đúng path. Hoặc set `RESTORE_GPU0`, `RESTORE_GPU1` đến từng snapshot ZIP/extracted dir (ví dụ snapshot remote đã tải về). Store xác minh toàn bộ member hashes + protocol identity rồi mới khôi phục. Nếu có local state, resume tự động; không trộn recovery khác identity. Sau restore, API canary và hash audit vẫn chạy, completed panel units không chạy lại. Phiên Kaggle mới có thể khác dependency/device; nếu identity khác phải dừng rõ ràng thay vì tiếp tục sai protocol.

Telemetry parent nvidia-smi theo từng GPU, VRAM, parallel wall time, worker logs, cumulative completed-unit seconds. Local telemetry history lưu qua các lần resume cùng working root; unit time tồn tại trong snapshots. Không thể phục hồi mẫu telemetry của session mất toàn bộ output nếu chưa backup; không phải số quota Kaggle đã trừ.

## Quyết định sau K3

- Nếu generic projection vượt physical/native và K2 trên nonclipping, kiểm chứng lại ở independent data/strong controls trước khi thiết kế C2 transfer. Task-informed chỉ là diagnostic năng lực tiềm ẩn.
- Nếu không vượt native/physical, không mặc định SonicMaster là generative prior hữu ích để chuyển giao. Phân tích từng họ và context; có thể cần pretrained music prior khác/conditional generative objective thay vì adapter mới.
- Nếu chỉ native30 tốt hơn short, context là biến cần kiểm soát, không kết luận từ short riêng.
- Nếu sai operator gây harm, đưa uncertainty-aware soft consistency vào bước nghiên cứu sau, không tuyên bố oracle là blind model.

Research Compass: TRACE-Flow, one unified generalizable full-band music restoration + mastering model; no hard routing, candidate selection or COPY fallback. Current milestone progress 35/100 (not acceptance probability). K3 is a diagnostic pilot, not new learned model.

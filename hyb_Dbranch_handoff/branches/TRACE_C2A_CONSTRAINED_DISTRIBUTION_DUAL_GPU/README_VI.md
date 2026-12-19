# TRACE-C2A — Recoverability-Constrained Conditional Distribution Learning

## Mục tiêu và quyết định khoa học

K2 cho thấy native KVAE reconstruction có lợi ích chủ yếu trên clipping, nhưng flow xác định không vượt DIRECT. K3 không chứng minh frozen SonicMaster output mang thêm thông tin mơ hồ. C2A kiểm chứng **phân phối có điều kiện trên phần tự do của waveform**, trước khi thiết kế C2 đầy đủ. Không khẳng định tính mới của flow matching hay null-space projection; đây là pilot cơ chế, không phải blind restoration hay mastering hoàn chỉnh.

## Chạy Kaggle

1. Import `01_TRACE_C2A_CONSTRAINED_DISTRIBUTION_DUAL_GPU.ipynb`.
2. Gắn **Restoration64** và **ResearchBank v1 Final**. Không cần K01/K2/K3 reports, checkpoints cũ, SonicMaster/T5 hoặc Checkpoints_2. Notebook nhúng 1.920 dòng đối chứng K2 đã xác minh SHA256 và đúng revision KVAE.
3. GPU T4 x2, Internet ON, Persistence Files only nếu có. Run All, giữ MODE=PILOT. Không fallback một GPU mặc định. `ALLOW_SINGLE_GPU=True` chỉ là ngoại lệ rõ ràng, hai worker sẽ chạy tuần tự.
4. Sau khi xong, lưu `TRACE_C2A_PILOT_MERGED_*_reports.zip`, `*_models.zip`, `*_snapshots.zip`. Không cần MERGE riêng.

Nếu preflight lỗi, không bỏ hash checks. Dataset có thể được Kaggle giải nén; loader tìm manifest Restoration64 và inventory ResearchBank theo identity, không phụ thuộc tên slug. `DATA_OVERRIDE`/`BANK_OVERRIDE` chỉ dùng để chọn thư mục hợp lệ. KVAE revision `a2de4a60e777e88896d6bab2069ad53b584e0abe`; hai file config/weights phải khớp SHA256 đã ghi trong K2. Ưu tiên Bank; nếu thiếu asset, chỉ tải đúng revision với official blob metadata và đối chiếu historical SHA. Import preflight ở subprocess trước khi mở audio; pinned diffusers 0.42.0; không cài lại Torch/CUDA. Không dùng pyloudnorm trong metric của pilot này.

## Cơ chế và đối chứng

Với operator tuyến tính đã biết, không nhiễu, a=A^dagger y, Q=I-A^dagger A. Học residual tự do u=x-a trong waveform. Với clipping, a là minimum-norm feasible point; phần tự do nằm trên mẫu bão hòa, và endpoint phải thỏa cone theo dấu. Clipping không phải null space tuyến tính. Các operator tile 100 ms của C1R có forward/inverse giới hạn, không đại diện cho mọi phòng thật, dynamics hay EQ. Toàn bộ arms nhận cùng oracle operator và cùng anchor, không dùng GT tại inference. Các operator được dùng trong physical constraints, không phải specialist routing. KVAE chỉ dùng encoder đóng băng trên degraded context, không dùng decoder hay flow trong latent KVAE. Waveform polyphase packing giữ đủ mẫu.

Mọi arm cùng 87.920 tham số, seed 83, batch 2, LR 3e-4, 240 optimizer updates, 120 base training pairs (30 fit tracks) cùng base draw SHA với K2. Stereo-symmetric target augmentation chỉ áp dụng exact mono: đổi L/R của clean target nhưng giữ observation; mỗi draw dùng Bernoulli 0.5 giống nhau giữa mọi arm. Hai GPU encode 60 cặp mỗi GPU rồi chia sẻ file feature đã xác minh draw/hash; cả bốn arms sử dụng cùng cache và chuẩn hóa chỉ từ training. GPU0 train DIRECT_CONSTR, STOCH_POST; GPU1 train DET_FLOW_CONSTR, STOCH_CONSTR. Tổng 960 updates. Mỗi arm xuất checkpoint riêng. Không thay đổi batch hay ngân sách giữa arms.

| Arm | Initial state | Velocity/endpoint constraint trong training | Inference |
| --- | --- | --- | --- |
| DIRECT_CONSTR | zero residual | Q; feasible endpoint | 1 call |
| DET_FLOW_CONSTR | zero residual | Q; feasible endpoint | Euler 8 steps |
| STOCH_POST | Q(noise), sigma 0.35 relative observation/anchor RMS | Không Q lên learned velocity và endpoint trong loss | Euler 8 steps + endpoint projection |
| STOCH_CONSTR | cùng Q(noise) | Q lên velocity; feasible endpoint trong auxiliary loss | Euler 8 steps, Q mỗi step + endpoint projection |

Conditional path: u_t=(1-t)u_0+t u_1, target velocity=u_1-u_0, u_1=Q(x-a)/scale; loss velocity MSE + 0.25 endpoint MSE. Điều kiện là observation, anchor, frozen KVAE features, numeric true operator descriptor. Stochastic samples lấy từ Gaussian ban đầu, ODE deterministic có điều kiện. Path clipping có thể đi ngoài cone giữa các bước; feasible endpoint được áp dụng đúng. Hai stochastic arms dùng cùng noise seeds và cùng t/draw schedules. Không đánh đồng compute inference 1-call DIRECT với flow 8-step; train budget matched, inference cost báo riêng theo số call.

## Benchmark và screening khóa trước

240 exact C1R/K2 cases (12 validation tracks x 20 operator configurations), 4 s context/2 s scoring, 44.1 kHz stereo. Scored input/GT hashes phải khớp K2 trước training. Không đọc reserved test. K2 historical 1.920 records là point-prediction controls, không suy ra historical energy score. 7.440 objective rows = 240 x (3 baselines + 4 arms x 7 outputs); 1.680 distribution rows = 240 x (3 distribution baselines + 4 arms). Bốn stochastic draws được khóa bằng case ID và seed; deterministic arms được lặp output cho cùng số draw khi chấm empirical score. Không best-of-N, không chọn model per case. Bảng objective gồm raw first, 4 projected samples, projected mean, wrong-gain first cho mỗi arm. Wrong-gain tăng gain hoặc pre-gain 20%, thực hiện lại oracle anchor/conditioning và projection theo operator sai, nhưng chấm measurement bằng operator đúng. Đây chỉ là stress test, không phải learned uncertainty.

Energy score trên thành phần tự do: mean khoảng cách RMS(sample,reference) - 0.5 mean khoảng cách RMS(sample_i,sample_j), chuẩn hóa bởi scale tính từ observation và anchor, không GT. Báo V-statistic (primary, cùng số samples) và U-statistic (secondary). Báo diversity, mean sample ambiguous NMSE, mean waveform ambiguous NMSE; không dùng sample NMSE thấp làm tiêu chí duy nhất của distribution. Đối chứng pure projected noise sử dụng chính noise/scale ban đầu. Mono collision stress test: original reference và L/R swap có cùng observation; so expected empirical energy score trên luật hai điểm equiprobable nhân tạo, báo coverage cả dấu +/− với hệ số chiếu theo GT Side có biên độ >0.25. Đây là phép thử có luật xác định, không đại diện posterior nhạc thật. Đối chứng lý thuyết là luật hai điểm oracle (không triển khai).

Primary: STOCH_CONSTR giảm non-clipping energy score >=5% so DIRECT_CONSTR, DET_FLOW_CONSTR và projected noise, paired track-bootstrap 95% CI delta <0. Mono collision ES >=5% vs DIRECT với CI ủng hộ, >=50% tracks có cả hai dấu với ngưỡng biên độ. Constraint effect: so STOCH_POST cùng noise/steps, ES toàn ambiguous. Guard: mean-wave risk nonclip không tăng quá 5% so DIRECT, true-operator projected measurement NMSE <1e-7. Báo các nhóm clipping/nonclip/mono/bandwidth/side-band và clean/wrong gain, không chọn subset sau kết quả. Track-weighted score và CI lấy mẫu lại track, case-weighted mean cũng báo. 4 draws không phải 4 independent test cases. Các threshold là screening pilot đã khóa, không phải chuẩn phổ quát. 12 tracks/1 seed nhỏ; Energy Score trên waveform không xác nhận chất lượng cảm nhận; cần nhiều seed, phân phối đa nghiệm thực tế, perceptual/listening và mới holdout khi mở rộng.

## Resume và off-session backup

`AUTO_RESUME=True`. Checkpoint training sau mỗi 50 optimizer updates và cuối arm, unit cache/eval atomic theo case. Snapshot định kỳ 300 s tại boundary an toàn và cuối worker. Local resume giữ nguyên protocol + UUID, xác minh mọi hash. Nếu mất session, đưa merged snapshots ZIP lên dataset; Kaggle có thể giải nén. Đặt `RESTORE_ROOT` là đường dẫn file ZIP hoặc thư mục đã giải nén; `WORK_ROOT` mới, giữ các setting khoa học. Loader dò manifest của từng worker, cũng đọc nested worker snapshot ZIP; yêu cầu đúng duy nhất snapshot tương thích mỗi worker; không tự chọn giữa nhiều phiên bản. Cặp snapshot có thể được tải từ cùng merged bundle. Nếu local identity tồn tại, local resume được ưu tiên.

Để bảo vệ mất toàn bộ working directory **cần lưu ngoài phiên**. Tùy chọn private HF: `HF_REPO='yourname/private-dataset'`, Kaggle Secret `HF_CHECKPOINT_TOKEN` có quyền write; notebook tự bật backup nếu HF_REPO khác rỗng. Publisher riêng upload snapshot versioned và đọc lại SHA, không chặn compute. Chỉ coi backup bền vững khi `.remote.json` có status VERIFIED và kiểm tra đường dẫn/commit/hash; chưa có account/token để kiểm thử remote ở đây. Không mặc định cho rằng final backup đã xong; lưu snapshots cuối hoặc xác minh remote readback. Telemetry local lưu từng attempt; restore từ remote không mang parent telemetry cũ. Không đồng nhất GPU-seconds với quota Kaggle.

## Quyết định sau pilot

Nếu stochastic vượt cả DIRECT, deterministic flow và noise trên nonclip/collision, tiếp tục một seed xác nhận và operator mismatch/soft projection. Nếu chỉ diversity tăng hoặc ES thắng DIRECT nhưng không thắng noise, không coi là học prior; xem lại biểu diễn, dữ liệu đa nghiệm và mục tiêu. Nếu constraint không giúp so endpoint-only, không tuyên bố lợi ích trong-flow. Nếu oracle đạt thì vẫn phải giải blind inference trước C2B, mở rộng operator/noise, full M19/19 paper metrics, real-room/music, long-form, mastering intent và final holdout mới. Không tăng progress chỉ vì hoàn thành notebook. Hiện 35/100: nền tảng 15/15; benchmark 15/15; operator/recoverability 5/15; unified restoration 0/20; mastering 0/10; independent eval 0/15; novelty/manuscript/reproducibility 0/10.

## Tham khảo nguyên lý

Lipman et al., Flow Matching for Generative Modeling, ICLR 2023, https://arxiv.org/abs/2210.02747. Gneiting & Raftery, Strictly Proper Scoring Rules, Prediction, and Estimation, JASA 2007. Đây là các nguyên lý đã biết; pilot không tuyên bố phát minh flow hay energy score.

# D032 A–E — technical handoff and reproducibility
**Bản bàn giao nghiên cứu nội bộ, 21/12/2026.** D032 dùng một mạng Inverse31 với EQ/M2 anchor và 5 phương án huấn luyện độc lập. Không có hard routing, không dùng prompt/nhãn degradation ở inference. Không được mô tả là raw-only hoàn toàn: anchor EQ32/EQ_TF32/M2 là bắt buộc.

Đọc trước: `docs/D032_A_C_Technical_Report_VI.docx`. Báo cáo giải thích cấu tạo, âm lượng, PCGrad, kết quả A–E và các hạn chế. Tài liệu run gốc, được giữ nguyên: `D032_RUNTIME/README_VI.md`.

## 1. Thư mục
| Path | Nội dung |
|---|---|
| D032_RUNTIME/ | Chính xác runtime đã dùng; model definitions, EQ/M2, PCGrad/loss, teacher, data plan, metrics, AIR pinned loader và toàn bộ trọng số nền |
| checkpoints/ | 5 TRAIN.bin cuối thật, A/B/C/D/E; có model state + optimizer state, token/hash; đọc bằng common.checkpoint_read |
| notebooks/ | 7 notebook: PREP, A–E T4×2 FULL và merge CPU, tái dựng từ script notebook gốc cùng SHA runtime |
| results/raw/A…E/ | Metrics, comparator, gradient/schedule và nguyên FINAL_STATUS từng run; WAV được bỏ khỏi gói; TRAIN.bin ở checkpoints |
| results/reference/ | Bảng đã merge, calibration lock, bảng so 19 degradation, fidelity và lựa chọn Listening V2 |
| tools/ | Kiểm tra SHA, tạo dataset runtime, tái lập bảng, tạo checkpoint resume, adapter inference |
| docs/ | Report A/C, ghi chú data/teacher, hướng dẫn bàn giao |
| BUNDLE_SHA256.json | Hash từng file trong bản bàn giao (không tự hash chính nó) |

Các file `D032_RUNTIME/weights/*` là trọng số nhỏ gốc: EQ32/EQ_TF32, M2, D031_C (warm start 6000 bước), D030_D, R3_WAVE, KVAE_ONLY_ADAPTER, FRIEND_A1/local head, V5 và WRP policy. Không đổi filename/path trong runtime. Trong `checkpoints/` là năm checkpoint D032 đã train 3000 bước; đừng nhầm với warm start D031_C. Mỗi arm chứa cả optimizer; inference chỉ lấy `state['model']`.

## 2. Ba mức tái lập (quan trọng)

**Mức 1 — tái tạo bảng số liệu không GPU (đã kiểm tra).**
Tại thư mục D032_HANDOFF (Python >=3.11):
```
python tools/verify_bundle.py
python -m pip install numpy pandas
python tools/reproduce_tables.py --out D032_REPRODUCED_TABLES
```
Script tạo report envelope metrics-only tạm thời từ bytes gốc, không tính lại waveform. So với results/reference: các bảng CSV gốc đã được tái tạo giống từng byte trong môi trường kiểm tra. `FINAL_STATUS.json` phát sinh ghi nhận envelope không WAV, vì vậy metadata không phải bản original đầy đủ; status original nằm nguyên trong results/raw.

**Mức 2 — chạy model đã train trên WAV của bạn (không cần ResearchBank/Restoration64/teacher).**
Cài PyTorch + torchaudio cùng phiên bản và build CUDA tương thích máy (hoặc CPU), sau đó:
```
python -m pip install -r requirements-inference.txt
python tools/restore_audio.py --arm C --input input_30s.wav --output output_C_10s.wav --device cuda:0
python tools/restore_audio.py --arm A --input input_30s.wav --output output_A_10s.wav --device cuda:0
```
Input WAV stereo 44.1 kHz, đúng 30 s cho `--mode center` (mặc định). Trả middle 10 s, đúng hình học benchmark; không tự normalize, resample hay dùng GT. Chọn arm A–E bằng --arm. Đã kiểm tra cú pháp & hash; adapter mới chưa chạy thử tensor/GPU trong môi trường bàn giao (không có PyTorch).
`--mode tiled` cho WAV độ dài khác: dùng 30s context, lấy 10s trung tâm và overlap-add 5s, edge pad. Đây là extension tích hợp tiện lợi CHƯA được đánh giá long-form/OOD; không được dùng để tuyên bố tái lập 90s benchmark.
API code (một process cho một device, do frozen anchor dùng globals):
```python
import sys
sys.path.insert(0, "tools")
from restore_audio import D032
restore = D032("C", "cuda:0")
# x = ndarray float32 [2, 1323000], 44.1 kHz stereo, không normalize
y = restore.restore_context(x)  # [2, 441000], middle 10 s
```
Cho xử lý nhiều input, phân job sang process GPU0/GPU1 độc lập. Không nối A rồi C; hai arm là hai model ngang hàng. Output FLOAT WAV chưa limiter, kiểm tra peak trước phát/xuất bản.

**Mức 3 — chạy lại toàn bộ training/eval (GPU T4×2).**
Cần chính xác hai dataset lớn lịch sử:
- Restoration64 đúng version D031: ground_truth stereo 90s, metadata/splits, degradation_generator.py, restoration64_manifest.json, case_audit.csv và case_numeric_audit.npz.
- ResearchBank FULL đúng version D031; RESEARCHBANK_COMPLETE.json, inventory.json, cache/protocol.json (protocol digest pin), các cache/snapshot model và SonicMaster repo/wheels theo inventory.
- Runtime nhỏ từ bộ này. Tạo riêng ZIP làm Kaggle Dataset bằng `python tools/make_kaggle_runtime.py --out D032_RUNTIME.zip` hoặc upload thư mục D032_RUNTIME. ZIP Kaggle thường tự giải nén; notebook hỗ trợ cả hai. Không upload toàn bộ handoff làm runtime dataset.
- AIR 1.4: tải tự động nguồn OpenSLR 20, hoặc attach MAT archive/folder đúng nguyên bản; loader pin 12 measured RIR và đối chiếu hash.
- B/D/E cần thêm cache teacher 300 FIT ca, tạo bằng PREP. Cache gốc KHÔNG có trong gói và chưa tìm thấy trong file đã gửi. Để tái lập đúng identity original B/D/E, cần lấy **D032_SHARED_RUNTIME_TEACHER.zip** từ notebook PREP cũ; digest manifest gốc được ghi trong checkpoints/manifest.json, docs/EXTERNAL_ASSETS.json. PREP mới dùng cùng giao thức và seeds; teacher pack mới có thể khác SHA do environment/numeric. Nếu khác, train lại hợp lệ (một replicate), nhưng không khẳng định bit-for-bit.

### Quy trình chạy 5 notebook song song
1. Import notebook PREP và A/C. Attach Restoration64 + ResearchBank FULL + D032_RUNTIME; đặt GPU T4×2, Internet ON, FULL, không đổi ARM. PREP chỉ tạo shared pack; A/C train độc lập, có thể chạy ngay. Đừng đợi PREP khi chỉ muốn A/C.
2. Sau khi PREP xong, lấy `D032_SHARED_RUNTIME_TEACHER.zip`, upload Kaggle Dataset riêng (chứa runtime + teacher). B/D/E attach Restoration64 + ResearchBank FULL + shared pack đó; không cần thêm runtime cũ (tránh trùng).
3. Run A–E trên 5 notebook T4×2 riêng. Hai GPU dùng đồng thời: prep/eval shard, train synchronize NCCL gradient. Mỗi arm warm-start D031_C bước 6000, thêm 3000 optimizer steps, batch global 4, FP32. Giữ policy/plan/seed không đổi.
4. Đọc [STATUS] fit 0/1260, train 0/3000, eval 0/712; [RESOURCE] nếu session tắt. READY/canary trước train. Nên có ít nhất 15 GiB working trống; checkpoint nhanh định kỳ, không HF commit, local only. Không được đổi code trong frozen runtime, nếu sửa một dòng phải version thí nghiệm mới.
5. Sau khi COMPLETE, lưu report từng arm. CPU merge notebook nhận 5 report đầy đủ original/new (có WAV + status) hoặc ZIP đã giải nén. Script local `python D032_RUNTIME/merge_D032.py --input path_to_5_report_zips --out D032_MERGED`. Dùng tools/reproduce_tables.py cho archival metrics-only của handoff này.
6. Muốn eval lại đúng final weights thay vì train lại: `python tools/make_resume.py --arm C --out resume`, upload snapshot dạng dataset hoặc attach, chạy C như trước. Tương tự A–E. Chỉ dùng nếu identity runtime, bank, data, teacher khớp; với B/D/E cần cache teacher gốc có digest khớp. Launcher tự bỏ train nếu checkpoint COMPLETE. Bỏ checkpoint hoàn toàn khi muốn train từ warm start. File resume không bao gồm per-case eval, nên eval lại. Nếu chỉ muốn restored audio, dùng mức 2, không cần data hay teacher.

## 3. Độ tin cậy và giới hạn
- Final train artifacts có nguồn thực tế, không phải trọng số mới khởi tạo. 5/5 original reports CRC + every file SHA đã kiểm tra trước khi tách WAV; inner state SHA khớp identity. `weights_only=True` kết hợp strict state dict trong runtime; chưa có Torch tại môi trường soạn gói để chạy GPU inference mới.
- Không lưu toàn bộ nhạc, WAV listening, cache dataset, large pretrained model hoặc teacher NPZ vào Git. Checkpoint nhỏ nhất đủ deploy offline với dependencies, nhưng chạy full experiment cần các dataset trên. Access nội bộ không đồng nghĩa được phép public weights/data; kiểm tra license và quyền chia sẻ các code/weights bạn nghiên cứu và cộng tác viên trước khi mở repo public.
- Không có độc lập held-out test; LOCK=null vì calibration/stress gate chưa có arm đạt toàn bộ. Không claim vượt hoàn toàn SM/Input hoặc official paper parity; là benchmark proxy, không có FAD/PQ đo mới. Full-run D032 gốc report chứa listening; bản bàn giao đã tách bỏ WAV, không sửa original runtime (giữ SHA). 
- Kết quả nghe là non-blind, chủ quan; HIGH_ERROR chọn theo Input chứ không chọn theo D032. A là đối chứng train thêm, C là A + PCGrad, không có teacher. A và C có điểm mạnh khác nhau (xem report). 
- Khi upload repo, giải nén gói vào branch riêng. Commit thư mục D032_HANDOFF, không commit ZIP, không commit dataset/cache. Các file trong thư mục đều nhỏ hơn 100 MiB. 
```powershell
# chạy tại root của clone repo của bạn
git switch -c feature/d032-reproducibility
# giải nén D032_HANDOFF vào thư mục repo
git add D032_HANDOFF
git status
git commit -m "Add D032 A-E models and reproducible benchmarks"
git push -u origin feature/d032-reproducibility
```
Nếu không có write access: push branch vào fork của bạn, tạo pull request tới repo của cộng tác viên. Không đưa credential/token vào commit. 

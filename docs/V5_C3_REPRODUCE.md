# Chạy lại V5 C3

Phạm vi của bản này gồm C3, C3b và các phép đo hiện có trong [plan sau C3b](methods/v5/PLAN_HYBRID_V5_POST_C3B.md). Repo công khai bốn checkpoint C3 đã đối chiếu với biên nhận huấn luyện. Audio đánh giá, crop huấn luyện và quyền truy cập vào các đầu vào Kaggle được cấp riêng.

## Bốn checkpoint

| Checkpoint | Vai trò |
|---|---|
| `base/out/v5_base_ctf/best.pt` | Mốc Base-CTF |
| `fixed/out/c4_gamma1_fixed/best.pt` | V5 với gamma cố định trong huấn luyện |
| `learned/out/c4_v3_learned/best.pt` | V5 với gamma học được. M0 dùng cùng checkpoint và đặt gamma bằng 1 khi suy luận |
| `radar/out/v5_stage1_u/standalone_u.pt` | Radar Stage 1 |

Các đường dẫn tính từ `artifacts/10_extension/v5/clean_retrain/`. Kích thước và SHA-256 nằm trong [biên nhận checkpoint](../artifacts/10_extension/v5/clean_retrain/public_release.json).

## Kiểm tra nhanh

Dùng Python 3.11. Lượt render cần PyTorch và torchaudio cùng phiên bản có CUDA. Cài thêm NumPy, SciPy, soundfile, librosa, scikit-image và Kaggle SDK. Bộ chấm cảm nhận còn cần Audiobox Aesthetics, LAION-CLAP và các trọng số đúng phiên bản ghi trong notebook scorer.

```powershell
python -m scripts.extension.v5_c3_release
```

Lệnh trên chỉ đọc các checkpoint từ repo, đối chiếu SHA-256 rồi sao chép sang cache mà các script cũ dùng. Lệnh không cần Kaggle hay GPU.

## Chạy lại các phép đo

Đăng nhập Kaggle SDK bằng token của chính tài khoản được cấp quyền. Để lấy đầu vào đã khóa và chạy thử trên tám clip, thực hiện từ thư mục gốc.

```powershell
python -m scripts.extension.v5_c3_release --audio smoke
python -m scripts.extension.v5_c3c_probe --run artifacts/10_extension/v5/post_c3b/r04 --smoke --factorial
```

Thay `--audio smoke` bằng `--audio all` để chuẩn bị đủ 560 clip. C3c.2–3 dùng `v5_c3c_probe --shard 0` đến `--shard 7` và `v5_c3c_summarize` để tổng hợp. C3d.1–3 và C3d.5 dùng `v5_c3d_score --sweep`; thêm `--perceptual-dir` trỏ đến thư mục chứa Audiobox, CLAP, cấu hình RoBERTa và `v36_scorers.json` để có PQ và FAD. Dùng `--perceptual-python` nếu bộ chấm nằm trong môi trường Python khác.

Để dựng notebook C3d.4 từ mẫu đã chốt, dùng `python -m scripts.extension.v5_c3_release --hydrate --controls-template`, sau đó `python -m scripts.extension.v5_c3d_controls_kaggle --prepare-only`. Job Kaggle hiện dùng tài khoản chủ `maitvng`, với các nguồn riêng tư đã gắn. Thành viên dùng tài khoản riêng cần được cấp quyền và giữ đúng manifest, checkpoint và phiên bản nguồn khi tạo job.

## Những đầu vào vẫn nằm trên Kaggle

- [Crop C3](https://www.kaggle.com/datasets/maitvng/sc203-v5-c3-clean-5s)
- [Audio A0 đã khóa](https://www.kaggle.com/datasets/maitvng/sc203-v36-val-a0-gt)
- [Input và clean tham chiếu C3b](https://www.kaggle.com/code/maitvng/sc203-v5-c3-references-r2)
- [Trọng số Audiobox và CLAP](https://www.kaggle.com/code/maitvng/sc203-v36-scorer-assets-r1)

Nếu cần dựng lại C3/C3b từ đầu thay vì chạy tiếp trên các checkpoint đã khóa, lấy các manifest C3 gốc qua tài khoản có quyền và đặt chúng ở các đường dẫn mà `v5_c3_jobs` báo. C3e và các bước sau chỉ chạy khi đạt điều kiện trong plan. Official Test 7.000 tiếp tục dùng giao thức khóa riêng.

## Bàn giao phần còn lại

**Tài khoản chạy C3d.4 hiện tại là `maitvng`.** Đăng nhập Kaggle bằng tài khoản có quyền và mở [job nhóm 1](https://www.kaggle.com/code/maitvng/sc203-v5-c3d-r04-controls-1-v2) hoặc [job nhóm 2](https://www.kaggle.com/code/maitvng/sc203-v5-c3d-r04-controls-2-v2). Hai job này đã được gửi. Để xem trạng thái từ repo, dùng `python -m scripts.extension.v5_c3d_status` hoặc thêm `--watch` để theo dõi liên tục. Lệnh chỉ đọc trạng thái và log.

1. Bắt đầu từ mục tiến độ trong plan. Nhận kết quả C3d.4, điền bảng đối chứng, CI theo nguồn và các guard vượt ngưỡng.
2. Với C3d.6, trước hết tái tạo và so A0 trên tám clip thử. Ghi cấu hình, sai số và dữ liệu còn thiếu. Chỉ mở phép đo 560 clip khi đáp ứng điều kiện đã ghi trong plan.
3. Chốt nhánh tiếp theo trong `c3d/decision.json`. Hai oracle O1/O2 đã thử chưa đạt ngưỡng mở C3e. Nếu có bằng chứng mới, cập nhật quyết định cùng đối chứng và chi phí. Khi chạy xác nhận, dùng nguồn chưa tham gia chọn phương pháp và giữ khóa C4 đến khi đạt các điều kiện quy định.

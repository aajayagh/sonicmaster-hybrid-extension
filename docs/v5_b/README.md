# V5 B · Chạy lại từ X và SonicMaster A0

**B = B0 gốc γ = 1 → EnvA0 matched 24 dải κ = 0,5 → BP1 wide ±3 hop.** Mã chính là [v5_b.py](../../scripts/extension/v5_b.py). B dùng một [checkpoint c4_v3_learned epoch 20](../../artifacts/10_extension/v5/clean_retrain/learned/out/c4_v3_learned/best.pt) đã có trong Git. Không cần tải Radar, E5 hay F8. Bản `v5_envbp_fusion.py` cung cấp các hàm dùng chung, chạy trực tiếp module cũ sẽ dùng BP1 gốc.

## 1. Lấy mã và kiểm thử

Chạy các lệnh từ thư mục gốc của repo. Môi trường đã thử là Python 3.11.9, PyTorch 2.6.0+cu124, NumPy 1.26.4, SciPy 1.17.1 và SoundFile 0.14.0. Dùng môi trường ảo riêng. Trên Kaggle có thể giữ PyTorch đã cài sẵn và chạy kiểm thử trước.

```bash
git clone --depth 1 --branch main https://github.com/aajayagh/sonicmaster-hybrid-extension.git
cd sonicmaster-hybrid-extension
python -m pip install -r docs/v5_b/requirements.txt
python -m unittest -v scripts.extension.tests.test_v5_b
```

Bài test CPU tự tạo audio, kiểm tra BP1 wide, đọc ZIP theo manifest, nạp checkpoint, chạy đủ 9 cửa sổ và đọc lại FLAC PCM24. Không cần tài khoản Kaggle. Khi nạp, mã kiểm SHA-256 `452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50` và nạp đúng toàn bộ trọng số.

## 2. Chạy một clip

```bash
python -m scripts.extension.v5_b pair input.flac A0.flac out/B.flac --benchmark
```

- X là bản suy hao. A0 là output SonicMaster gốc của **chính X**, trước căn chỉnh. CLI tự căn thời gian một lần. P được tính trong B0. Không cần clean, nhãn hay file DSP riêng.
- Dùng WAV/FLAC 44.100 Hz. Mono được nhân đôi. Chế độ `--benchmark` đọc đúng 1.320.960 mẫu/kênh như Val và Confirm. Bỏ cờ để dùng toàn đoạn cùng độ dài từ 1 giây trở lên. Kết quả kiểm chứng ở đây chỉ áp dụng cho độ dài benchmark.
- Tự chọn CUDA nếu có. Ép CPU bằng `python -m scripts.extension.v5_b --device cpu pair input.wav A0.wav out/B.wav`. Đầu ra PCM24, không ghi đè. Để khớp quy trình chấm hãy chọn FLAC.
- Nếu chưa có A0, cần chạy SonicMaster gốc hoặc lấy đúng cache A0 mà nhóm đã tạo. Checkpoint B0 chỉ phụ trách fusion. Dùng bản SonicMaster khác có thể thay đổi kết quả.

## 3. Chạy Confirm trên Kaggle

Gắn dataset riêng tư `tietietie/sonicmaster-v5-confirm-1960-inputs` bằng tài khoản có quyền. Nếu notebook tắt Internet, tạo gói nhỏ bằng lệnh sau trên máy đã clone, tải ZIP lên Kaggle Private rồi giải nén vào thư mục làm việc. Gói gồm toàn bộ mã chạy B, test và checkpoint.

```bash
git archive --format=zip -o v5-b.zip HEAD docs/v5_b scripts/extension/__init__.py scripts/extension/branch_r.py scripts/extension/v4_alignment.py scripts/extension/v4_models.py scripts/extension/v4_8_phase_utility.py scripts/extension/v5_core.py scripts/extension/v5_3_core.py scripts/extension/v5_envbp_fusion.py scripts/extension/v5_b.py scripts/extension/tests/test_v5_b.py artifacts/10_extension/v5/clean_retrain/learned/out/c4_v3_learned/best.pt
```

Ví dụ trong notebook khi đã gắn ZIP. Thử một clip trước.

```python
from pathlib import Path
import subprocess, sys, zipfile

inputs = Path("/kaggle/input")
kit, = inputs.rglob("v5-b.zip")
manifest, = inputs.rglob("kaggle_manifest.json")
repo = Path("/kaggle/working/v5-b")
with zipfile.ZipFile(kit) as z:
    z.extractall(repo)
cmd = [sys.executable, "-m", "scripts.extension.v5_b", "confirm", str(manifest)]
subprocess.run(cmd + ["/kaggle/working/smoke", "--shard", "0", "--limit", "1"],
               cwd=repo, check=True)
```

Dùng mỗi notebook cho một shard khác nhau, đặt `lane` lần lượt từ 0 đến 3. Mỗi shard có 490 clip. Bỏ `--shard` để dựng cả 1.960 clip nếu đủ dung lượng. Chọn thư mục đầu ra mới khi chạy lại.

```python
lane = 0
subprocess.run(cmd + [f"/kaggle/working/B-{lane}", "--shard", str(lane)],
               cwd=repo, check=True)
```

Mã xác minh SHA-256 của manifest gốc và từng input/A0. Giữ nguyên layout `audio-0.zip` … `audio-3.zip` hoặc các thư mục đã giải nén cạnh manifest. Shard được chia theo thứ tự source ID đã sắp xếp, lấy chỉ số modulo 4. Chạy riêng B chỉ xuất waveform. Để chấm lại PQ, FAD và guard cần bộ chấm, clean và các quyền dữ liệu của nhóm.

## 4. Kiểm chứng và mốc đối chiếu

So sánh trên cùng GPU với nhánh B của mã đã đóng gói trong job Confirm bốn cấu hình, dùng hai ca Val đủ thời lượng. Cả hai có 9 cửa sổ Hann dài 8 giây, bước 4 giây. Sau ghép cửa sổ, khớp RMS với S, áp EnvA0 trên phổ Mid/Side toàn đoạn, khớp RMS lần nữa, giới hạn biên độ rồi áp BP1 wide.

| Clip Val | Max sai số float trước PCM24 | RMS đầu ra B | Max chênh B với BP1 gốc |
|---|---:|---:|---:|
| 1458848_deg7 | 0 | 0,18983521 | 0,00769029 |
| 1466090_deg4 | 0 | 0,33669888 | 0 |

Đây là đối chiếu cục bộ với mã tham chiếu của job, chưa chạy lại toàn bộ benchmark bằng CLI mới. Khác phần cứng, phiên bản thư viện hoặc codec có thể gây sai số số học. Các bảng dưới đây lấy từ lượt Kaggle đã chấm trước đó.

| Tập | PQ ↑ | Mel-SSIM ↑ | KL×1000 ↓ | FAD-CLAP ↓ | Guard tổng | Guard đơn đủ mẫu |
|---|---:|---:|---:|---:|---:|---:|
| Val 560 | 7,600791 | 0,790423 | 0,727591 | 0,078219 | 15/15 | 12/12 |
| Confirm 1.960 | 7,658890 | 0,801692 | 0,763145 | 0,040735 | 15/15 | 15/15 |

Chọn B để giữ kiến trúc gọn. Trên Confirm, B thấp hơn N1 0,02089 PQ và thấp hơn A0 0,04923 PQ. Airy tổng 0,0499653 sát ngưỡng 0,05. Chưa dùng Final 1.700.

[Khóa B/D](results/bd_lock.json) · [Val](results/val.csv) · [Confirm](results/groups.csv) · [Guard](results/guards.csv) · [CI theo bài](results/ci.json) · [19 suy hao với A0](results/bd_vs_A0_19.csv) · [19 suy hao với N1](results/bd_compare19.csv)

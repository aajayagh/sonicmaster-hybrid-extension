# Hướng dẫn tích hợp cho cộng tác viên

## 1. Chọn điểm bắt đầu

Nếu bạn đang có một pipeline restoration khác, hãy thử EQ_M2 trước vì có hai checkpoint thực và không phụ thuộc base model SM. Nếu nghiên cứu WRP, cần dùng bốn adapter gốc cùng codec/nguồn waveform đúng checkpoint. Nếu nghiên cứu IFM/TRACE, đọc protocol riêng trước khi dùng output; những nhánh này không phải phiên bản nâng cấp đã thắng D028.

### Hợp đồng waveform

- Sample rate 44100 Hz, hai kênh stereo thật. Interface numpy float32, shape (2, N). Không tự downmix hoặc tạo stereo giả.
- Nếu đầu vào khác sample rate, resample có ghi lại thuật toán, độ dài/latency; không thay đổi reference khi so benchmark.
- Không cắt peak âm thầm, không chuẩn hóa riêng mỗi output để làm số đẹp. Dùng FLOAT WAV cho chẩn đoán; test true peak/loudness khi xuất delivery.
- Preserve chiều dài, thứ tự kênh và timebase. Nếu ghép những module có latency, đo alignment trước khi tính residual hoặc blend.
- API configure là global state; cấu hình một lần mỗi process và không đổi device/weights đồng thời trong nhiều thread. Hai GPU sử dụng hai process độc lập trong benchmark.

### Chạy thử kỹ thuật

Sau cài requirements và chạy verify_release.py, kiểm tra bằng WAV stereo hợp lệ hoặc 1 giây synthetic stereo (không thay cho kiểm định âm nhạc):

```python
import numpy as np
from src import eq_m2
sr = 44100
t = np.arange(sr, dtype=np.float32) / sr
x = np.stack([0.1 * np.sin(2*np.pi*220*t),
              0.1 * np.sin(2*np.pi*440*t)]).astype(np.float32)
eq_m2.configure("cpu")
for name in ["EQ32","EQ_TF32","M2","EQ_BLEND","EQ_M2_FULLTRACK","EQ_M2_HALF_FULLTRACK"]:
    y = eq_m2.restore(x, name, sr)
    assert y.shape == x.shape and np.isfinite(y).all(), name
    print(name, y.shape, float(np.max(np.abs(y))))
```

Đây là kiểm tra đề xuất chạy tại máy collaborator, chưa phải kết quả đã chạy trong snapshot. Kiểm chứng parity: dùng PCM float giống nhau, weights hash giống, cùng device/dtype/seed và cùng đoạn input trong worker gốc; đối chiếu sai số waveform trước khi thay thế worker.

## 2. Từng thành phần

| Thành phần | Source | Cách dùng |
|---|---|---|
| EQ32, EQ_TF32 | src/eq_m2.py; D025EQ1 notebook | 32 log-frequency bins, FFT4096/hop1024; mạng học bù phổ, global so với điều chỉnh đặc trưng biến đổi thời gian. |
| M2 learned controls | src/eq_m2.py; D025M1 notebook | MasterNet nhận 99 đặc trưng waveform, dự đoán gain, envelope, transient, side và low/mid/high. D028 gọi M2 nhưng weight từ D025M1, không phải D026 router. |
| EQ_M2, EQ_M2_HALF | src/eq_m2.py; D028 workers | Blend output EQ32 và EQ_TF32 50/50, đưa qua M2; HALF giảm mức can thiệp. FULLTRACK áp dụng trực tiếp trên cả waveform thay vì cửa sổ. |
| WRP | workers/D028E_worker.py; D013C/C2/C4, D014A | Waveform residual preservation; giữ thành phần gốc phù hợp, lấy residual từ codec adapter. Cần đúng KVAE/Oobleck và donor. |
| DSP | D018D1, các worker D025/D028 | Bộ lọc và hiệu chỉnh tín hiệu; phục hồi đặc tính xác định được (EQ, amplitude, stereo). Không thể chắc chắn tái tạo thông tin đã mất. |
| Clipping/Room | workers/D028E_worker.py; D025CL1/R1 | MASKED_TCN và WPE_LONG; cần expert binary + metadata gốc để xác nhận bundle. |
| HYBRID / HYBRID_SPE | D025A19/C0 notebooks | Ghép output SM generic/specific với correction waveform và expert, có các strength, padding, mastering; xem hồ sơ lịch sử và code để chọn đúng variant. |
| Learned selection | D025B19/B20, D026 | Chọn utility/risk theo waveform, có thể bảo thủ thành input-like; không phải đích cuối. |
| IFM / TRACE | branches/ | Mô hình thống nhất (flow, latent, projection, distribution); chưa vượt baseline ổn định. |

## 3. Tích hợp phương án mới, không phá benchmark

Tạo module riêng và prototype theo cùng interface, giữ x gốc:

```python
from src import eq_m2

def integrate_candidate(x, sample_rate, donor_restore, alpha):
    # Prototype: một phép thử residual cố định, CHƯA được benchmark.
    # donor_restore nhận ndarray stereo 44.1 kHz, trả về cùng shape.
    base = eq_m2.restore(x, "EQ_M2_FULLTRACK", sample_rate)
    donor = donor_restore(x, sample_rate)
    import numpy as np
    assert donor.shape == x.shape and np.isfinite(donor).all()
    return base + alpha * (donor - x)
```

Cần đo latency, phase, mức âm và overlap trước khi thử. Không cộng hai output restoration hoàn chỉnh một cách tùy ý. Các phép thử nên tách: EQ rồi donor, donor rồi EQ, residual, M2 cuối, continuous fusion, distillation. Đối chứng component đơn lẻ và matched budget. Chỉ khóa alpha bằng calibration, không chọn theo GT hoặc test của từng file.

## 4. Benchmark Kaggle

1. Bắt đầu từ notebook D028 tương ứng và đọc runbook gốc: [D028A](runbooks/D028A_ORIGINAL.md), [B–F](runbooks/D028B_F_ORIGINAL.md).
2. Chuẩn bị Restoration64, ResearchBank COMPLETE, pretrained/pinned revisions và báo cáo/policy B19/B20 theo code. Cần bộ clip/room gốc, AIR v1.4, WRP đúng hash. Không lấy mẫu có bản quyền để phát hành lại.
3. Kiểm tra Internet nếu thiếu artifact, dependency import (pyloudnorm...), dung lượng, RAM, CUDA, 2 T4. Các notebook lịch sử không mặc định đều dùng dual-GPU; với thí nghiệm mới cần sử dụng hai GPU thực đồng thời.
4. Notebook full mặc định. A có năm shard và merger. B/C/D bản output-resume yêu cầu output trước nếu REQUIRE_OUTPUT_RESUME bật; chỉ tắt khi chủ động chạy mới. E/F stable launcher cho phép fresh run. Không sửa protocol/seed/checkpoint giữa lần chạy và resume.
5. Resume: xác nhận worker đã ghi file atomic; dừng launcher sạch; giữ run identity, case manifest và SHA. Nếu /kaggle/working còn nguyên có thể đọc lại output đã xác minh; session mất toàn bộ disk thì cần backup ngoài session. Không buộc commit HF; sử dụng output/dataset riêng có quyền nếu cần durable backup.
6. Đợi hai worker rc=0 và FINAL_STATUS phù hợp, đủ expected cases/methods, không thiếu scoring. File resume chưa hoàn chỉnh không phải report cuối.
7. Không dành lại validation đã xem làm test kín. Khi có model lock mới, thu cohort độc lập và chạy cùng matched SM Generic, SM Specific có prompt đúng, DSP, Input (đối chứng, không candidate).

## 5. Giao thức đánh giá

- 19 task-error proxy được định nghĩa trong worker (EQ 10, reverb 4, dynamics 2, amplitude 2, stereo 1). Không tuyên bố thay thế chính xác metric gốc nếu chưa tái tạo official estimator. D028 theo độ giảm lỗi: 100*(error_input-error_method)/error_input; xem cách aggregate thực trong CSV.
- Metrics waveform và phổ: NMSE, MR-STFT, LSD, Mel-SSIM, SI-SDR khi protocol có đo; score perceptual như PQ/FAD-CLAP phải cùng model, sample rate, duration, cohort.
- Clean identity, harm/worst-case, loudness/true peak, stereo/pha, seam, 90s fulltrack, held-out/mixed. Với D028E, perceptual scoring là đoạn 10s giữa bài; không gọi đó là score perceptual toàn bài.
- Nghe có nhãn để chẩn đoán lỗi, không dùng làm bằng chứng listening test mù. Trước công bố cần randomized/blind, loudness-consistent listening và đánh giá độc lập.
- Đừng so số từ D026 proxy, TRACE 16k, IFM clip ngắn với D028 như cùng bảng xếp hạng.

## 6. Bàn giao nhánh và Git

Mỗi cộng tác viên tạo branch riêng (ví dụ feature/donor-restoration). Ghi nguồn checkpoint, license, version, hash, input/output, commit ID, config, seed, split, số GPU, case coverage, metric direction, cả kết quả âm và log lỗi. Lưu report aggregate vào thư mục riêng (không ghi đè số gốc). Tạo pull request và review phương pháp, dependency, dữ liệu trước merge. Giữ snapshot SHA256SUMS.json làm chứng từ gốc; nếu tạo release mới, tái tạo manifest và lưu version mới.

## 7. Tài liệu còn cần lấy từ chủ nghiên cứu

- Checkpoints_2: D025CL1_FULL_Checkpoints, D025R1_FULL_Checkpoints có expert_weights.pt và đủ 4 file metadata theo loader (expert_lock, training_protocol, split_protocol, data_identity).
- ResearchBank, Restoration64, Longform32, dataset J/M19 và artifacts TRACE phù hợp từng release. Không ghép checkpoint chỉ dựa vào basename.
- B19/B20 locked policies, đầy đủ báo cáo/raw metrics nếu cần audit từng case.
- Trọng số IFM/TRACE, checkpoint của các nghiên cứu cũ chưa nằm trong sáu file recovered. Xin đúng archive gốc, không train hoặc thay thế ngầm.
- Quyền truy cập model upstream và quyền chia sẻ dữ liệu. Không bao gồm token hoặc dữ liệu có bản quyền trong repo.

Có thể bắt đầu inference EQ/M2 ngay sau khi cài dependencies; những nhánh còn thiếu artifact phải bổ sung trước khi chạy đúng benchmark.

# SonicMaster Research — D01–D028

Bộ bàn giao nghiên cứu cho cộng tác viên, chốt ngày **19/12/2026**. Mục tiêu: một hệ thống khôi phục và mastering âm nhạc full-band, bảo toàn nội dung, xử lý lỗi chưa gặp/nhiều lỗi cùng lúc, không phụ thuộc nhãn degradation hay việc chọn bản COPY.

> Đây là snapshot nghiên cứu, chưa phải model production, và không phải bản phát hành chính thức của SonicMaster. Chưa có kết quả test dành riêng xác nhận phương án D028 thắng toàn diện SonicMaster.

## Bắt đầu từ đâu?

| Tài liệu | Nội dung |
|---|---|
| [Báo cáo chính D01–D028](docs/RESEARCH_REPORT_D01_D028.md) | Tiến trình theo từng D, điểm mạnh/yếu, 19 degradation, xếp hạng D028, longform, prompt và hướng D029. |
| [Hồ sơ chi tiết D01–D025](docs/HISTORY_D01_D025.md) | Lịch sử giả thuyết, thuật toán, phương pháp, kết quả và lựa chọn khoa học. |
| [D026, D027/IFM và TRACE](docs/D026_D027_TRACE.md) | Router, flow matching, oracle, codec, recoverability, các kết quả âm và giới hạn. |
| [Hướng dẫn tích hợp](docs/INTEGRATION_GUIDE.md) | Cài đặt, chạy inference, thêm phương pháp mới, benchmark, checkpoint, chia việc Git. |
| [Model card](docs/MODEL_CARD.md) | Nguồn gốc checkpoint, phạm vi sử dụng, giới hạn và các tài nguyên còn thiếu. |
| [Danh mục 157 notebook](docs/NOTEBOOK_CATALOG.csv) | Tên file, vị trí, tiêu đề, SHA-256, trạng thái output. |
| [English quick start (D028 snapshot)](docs/README_EN_ORIGINAL.md) | Hướng dẫn và thuật toán tiếng Anh gốc. |
| [Contribution rules](CONTRIBUTING.md) | Quy tắc cộng tác và kiểm chứng. |

## Ứng viên mạnh nhất để tích hợp ngay

**EQ_M2** = EQ32 + EQ_TF32 (trộn đều waveform), sau đó learned mastering M2. D028 short validation: gain trung bình macro **17,05%**, median 13,35%; tốt hơn Input 13/19, SM Generic 10/19 trên proxy theo degradation. D028E: dùng EQ_M2_FULLTRACK cho nhạc 90s. Đây không phải mức cải thiện đồng nhất ở mọi lỗi. Chọn khoa học theo calibration của D028A/B/D là EQ_M2_HALF; không thay đổi lock dựa vào validation.

Thiết lập môi trường riêng (Python 3.11+, chọn PyTorch phù hợp CPU/CUDA):

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-inference.txt
python verify_release.py
```

Từ thư mục repository, chạy Python:

```python
import soundfile as sf
from src import eq_m2

x, sr = sf.read("input.wav", dtype="float32", always_2d=True)
eq_m2.configure(device="cpu")  # hoặc cuda:0
y = eq_m2.restore(x.T, method="EQ_M2_FULLTRACK", sample_rate=sr)
sf.write("restored.wav", y.T, sr, subtype="FLOAT")
```

Input thực stereo 44,1 kHz, dài tối thiểu 1 giây, không NaN/Inf. Giữ nguyên số mẫu và hai kênh; FLOAT WAV không tự ép peak. Có thể chọn EQ32, EQ_TF32, EQ_BLEND, M2, EQ_M2, EQ_M2_HALF, EQ_M2_FULLTRACK, EQ_M2_HALF_FULLTRACK. API không có prompt, không cần SM để chạy. Adapter được tách từ worker gốc; chưa kiểm thử end-to-end PyTorch hoặc waveform parity trong môi trường bàn giao. Mục tiêu của đoạn mã là khởi đầu tích hợp, không phải chứng minh số benchmark trên mọi input.

## Cấu trúc repository

| Vị trí | Vai trò |
|---|---|
| src/ | API inference EQ/M2 dùng checkpoint gốc. |
| weights/ | 6 file checkpoint gốc, manifest SHA-256, frozen WRP, metadata expert còn thiếu. |
| workers/ | Source worker D028A–F, giữ nguyên logic nghiên cứu. |
| notebooks/D028A/ | 5 shard và merger. |
| notebooks/D028BCD/ và notebooks/D028EF/ | B–D output resume; E/F stable launch. |
| notebooks/training_and_prior/ và notebooks/historical/ | Notebook D0–D026 hiện có. |
| branches/ | IFM và các release TRACE từ A đến K3/C2A. Có README giao thức gốc. |
| reports/ | Bảng aggregate D028 và hồ sơ lịch sử/TRACE đã chọn. Không có raw dataset hay audio. |
| docs/ | Báo cáo tổng hợp, danh mục file, nguồn dữ liệu, runbook. |
| patches/, plans/ | Hotfix, resume và kế hoạch benchmark. |

Không phải tất cả biến thể lịch sử đều đủ code, checkpoint và report để tái chạy. Danh mục nguồn: [historical archives](docs/HISTORICAL_REPORT_INDEX.json), [TRACE source releases](docs/TRACE_SOURCE_RELEASES.json), [TRACE report archives](docs/TRACE_REPORT_INDEX.json). 90 archive lịch sử và 7 archive TRACE được kiểm kê; chỉ tập con phù hợp được đưa vào reports, không phải bản sao đầy đủ của mọi archive.

## GitHub

Tạo repository **private** mới, giải nén ZIP, đọc hướng dẫn và kiểm tra quyền chia sẻ code/dữ liệu/trọng số. Không commit token, Kaggle API key, dataset nhạc, base model gated, hay output chứa audio. Trong thư mục giải nén, dùng GitHub Desktop hoặc:

```bash
git init -b main
git add .
git status
git commit -m "Add SonicMaster D01-D028 research collaboration snapshot"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Thay URL bằng repository của bạn, xác thực qua luồng GitHub đáng tin cậy, thêm quyền cho collaborator. ZIP chưa được push lên GitHub. Nếu repo đích đã có code, clone repo chính và tạo branch nhập snapshot thay vì ghi đè main.

## Tình trạng

- 6 checkpoint được đối chiếu hash nguồn; thiếu D025CL1/R1 binary, nhiều checkpoint lịch sử/IFM/TRACE; cần lấy đúng artifact gốc.
- Các báo cáo đã kiểm tra archive và nguồn; số liệu giữa protocol không được xếp hạng trực tiếp.
- Chưa chạy lại toàn bộ lịch sử, chưa kiểm chứng license phân phối lại, chưa có test mới. Đánh giá listening có nhãn của người nghiên cứu không phải listening test mù.
- Hướng D029 mới là đề xuất; tập trung tích hợp có kiểm soát và đánh giá khóa trước test.

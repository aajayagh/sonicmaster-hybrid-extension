# Báo cáo V36

## C1 — Manifest val

Val có đủ 500 nguồn và 3.500 clip, giao theo source_id với train và test đều rỗng. Kernel CPU private R2 tải metadata theo khoảng, đối chiếu SHA-256 của toàn bộ JSONL với Git LFS và xuất CSV từ đúng split. [Audit](../../artifacts/v36/val/clean_splits_audit.json) · [Manifest](../../artifacts/v36/val/val_manifest.csv)

| Đại lượng đo mới | Nguồn | Clip | CI95 | So với ngưỡng −0,05 PQ |
|---|---:|---:|---|---|
| Val chính thức | 500 | 3.500 | Đếm toàn bộ | Chưa có PQ |
| Giao val ∩ train | 0 | — | Đếm toàn bộ | — |
| Giao val ∩ test | 0 | — | Đếm toàn bộ | — |
| IAD cũ có mặt trong val | 275 | — | Đếm toàn bộ | — |
| Mỗi shard trong 5 shard | 100 | 700 | Đếm toàn bộ | — |

SHA-256 của CSV là `ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b`. Bản FLAC A0 prompt gốc và bản tùy chọn prompt chung chưa có kết quả kiểm đếm.

Ba shard 0, 2, 4 có đủ 2.100 input thuộc 300 nguồn. Hai shard còn lại đang thu input. Riêng shard 3 đã bảo toàn 47 FLAC từ lần tải bị ngắt HTTP 504. [Shard 0](../../artifacts/v36/val/ready_s0.json) · [Shard 2](../../artifacts/v36/val/ready_s2.json) · [Shard 4](../../artifacts/v36/val/ready_s4.json)

## Parity, W4 và MedleyDB

Hai checkpoint khớp SHA-256. Danh sách 10 clip và giao thức W4 đã khóa trước khi dùng GPU. Các phép so sánh W4 và γ còn phải đo trên toàn bộ Dev. [Chọn clip](../../artifacts/v36/parity/selection.json) · [Giao thức W4](../../artifacts/v36/blind_prompt/protocol.json)

Đã xác thực WAV clean và input cho 40 nguồn/280 clip, cùng 280 WAV A0 gốc. Hai bài MedleyDB Sample có đủ 16 clip trên tám CASES. Đây là kiểm dữ liệu đầu vào, điểm so sánh đang phụ thuộc phép chạy parity và scorer. [Manifest Sample](../../artifacts/v36/medley/sample_manifest.json)

### Kiểm tra scorer trên WAV A0 lưu trữ

Trên 10 clip đầu của hai nguồn Dev, sai khác PQ tuyệt đối lớn nhất giữa lần chấm mới và cột `pq_A0` là 0,0000047684. Cả 10 clip đều nằm trong biên ±0,01. Phép kiểm này dùng WAV A0 gốc đã xác minh byte. Parity của A0 tái sinh và v3 sẽ được ghi từ receipt GPU riêng. [10 hiệu PQ theo ID](../../artifacts/v36/parity/archived_a0_pq.json)

| Phép đo mới | Nguồn | Clip | Sai khác tối đa | So với ngưỡng −0,05 PQ |
|---|---:|---:|---:|---|
| Chấm lại WAV A0 lưu trữ trên Kaggle CPU | 2 | 10 | 0,0000047684 | Biên 0,05 lớn gấp 10.486 lần sai khác scorer |

Checkpoint PQ thực chấm có SHA-256 `a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32`. Cùng bộ tài nguyên này đã khóa hash CLAP và cấu hình RoBERTa. [Provenance scorer](../../artifacts/v36/blind_prompt/scorer_assets.json)

Trên `1029127_deg1`, CLAP đã xuất một embedding hữu hạn gồm 512 giá trị từ cửa sổ 441.000 frame, bắt đầu ở frame 439.980. [Receipt CLAP](../../artifacts/v36/blind_prompt/clap_check.json)

### Đối chiếu scorer phổ trên input và A0 lưu trữ

Trên 10 clip của hai nguồn, scorer phổ dùng cho W4 tái lập Mel-SSIM lịch sử với sai khác tuyệt đối tối đa 3,38 × 10⁻⁸. Bảy guard xuất hiện ở cùng các hàng như lần chấm cũ. Bảng dùng toàn bộ hàng trong tập parity cố định. Ngưỡng −0,05 PQ và CI so sánh hệ áp dụng ở phép đo W4 trên 40 nguồn. [Đối chiếu với bản lưu](../../artifacts/v36/parity/spectral_check/comparison.json) · [Điểm đo mới theo clip và arm](../../artifacts/v36/parity/spectral_check/spectral.json)

| Đại lượng | Số cặp đo mới / lưu trữ | Sai khác tuyệt đối lớn nhất |
|---|---:|---:|
| Mel-SSIM | 20 | 3,38 × 10⁻⁸ |
| Mel-KL×1000 | 20 | 0,00013871 |
| Reverb MSD | 10 | 0 |
| Sai số thuộc tính của 7 guard hiện diện | 18 | 8,67 × 10⁻⁸ |

### Parity v3 trên CPU Kaggle

Trên clip 1029127_deg1, hai đường suy luận cho cùng một chunk 8 s trùng nhau đến max abs bằng 0. Với cả đoạn đã căn teacher và xuất PCM16, Mel-SSIM bằng 0,76003850, chênh −0,000000089 so với điểm v3 đã lưu. Đây là phép kiểm kỹ thuật trên một clip và một nguồn. Biên chấp nhận cho chunk là 0,0001. [Receipt CPU](../../artifacts/v36/parity/v3_cpu_check.json)

Kiểm toán thống kê trên dữ liệu tổng hợp, B = 2.000, cho sai khác lớn nhất giữa hai cận BCa và SciPy là 5,55 × 10⁻¹⁶. FAD tính từ số lần nguồn được rút và từ danh sách embedding có lặp khác nhau 3,38 × 10⁻¹⁴. [Kiểm tra phương pháp](../../artifacts/v36/blind_prompt/statistics_check.json)

## MedleyDB — Mốc nhóm báo ngày 30/11

Bảng tham khảo dưới đây dùng số Bảo cung cấp cho bộ cũ gồm 5 bài và 40 clip. Hàng A1 thấp hơn A0 0,0469 PQ trên toàn bộ bộ cũ. Các phép đo V36 sẽ dùng scorer mới chạy trên cùng danh sách arm.

| Arm cũ | Nguồn / clip | All PQ | All Mel-SSIM | ΔPQ so với A0 cũ |
|---|---:|---:|---:|---:|
| A0 | 5 / 40 | 7,6707 | — | — |
| A1 | 5 / 40 | 7,6238 | 0,8625 | −0,0469 |

Bản ghi tóm tắt Bảo cung cấp chưa cho số V3 cũ. Scorer dùng Mel mono và chuẩn hóa theo đỉnh. Vì vậy input của hai trường hợp volume và stereo đã có thể gần 1 Mel-SSIM.

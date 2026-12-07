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

## Parity, W4 và MedleyDB

Hai checkpoint khớp SHA-256. Danh sách 10 clip và giao thức W4 đã khóa trước khi dùng GPU. Chưa có số đo PQ, FAD, Mel hoặc gamma mới. [Chọn clip](../../artifacts/v36/parity/selection.json) · [Giao thức W4](../../artifacts/v36/blind_prompt/protocol.json)

# Bản đồ code

- [Notebook Kaggle](../kaggle_pipeline/) và [tạo manifest](generate_manifests.py).
- [Khảo sát](research_pilots/) và [kiểm tra âm thanh](audio_triage/).
- [Phương pháp](../docs/methods/README.md) dùng các module trong [extension](extension/). Giữ nguyên tên package vì notebook và các script đóng gói import trực tiếp.
- [Chấm thuộc tính](extension/eval_tables123.py), [PQ và FAD](extension/compute_confirm_pq_fad.py), [chấm V5](extension/v5_confirm_score.py).
- [Thử nghiệm V36](v36/) và [V37](v37/).

Chạy `python scripts/build_local_index.py` từ gốc để xem danh sách phân theo phiên bản. Các script cũ có thể đọc và ghi tệp ngay khi import. Xem nội dung trước khi chạy.

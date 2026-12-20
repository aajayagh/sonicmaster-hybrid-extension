# SonicMaster · Tái lập và phục hồi nhạc

Nhóm SC203 tái lập SonicMaster trên 7.000 mẫu, kiểm tra các lỗi còn lại và thử kết hợp bản nhạc đầu vào với kết quả của SonicMaster. [Báo cáo 7.000 mẫu](docs/reproduction/BAO_CAO_REPRODUCE_7000.md) là điểm bắt đầu để đọc kết quả gốc.

[Tải V4-8 A1 Replay](artifacts/10_extension/v4/confirm_1960_a1/v48_a1_replay_backup.zip) · [Hướng dẫn chạy và đối chiếu audio](docs/methods/v4_8/README.md)

[Final Test MUSDB18-HQ · 1.700 mẫu](datasets/final_test/README.md) · [Danh sách Single, Double và Triple](datasets/final_test/samples.csv). Chưa dùng để chọn mô hình.

## Tìm nhanh

| Muốn xem | Mở tại đây |
|---|---|
| Kết quả Tables 1–3 và cách chấm | [Tái lập](docs/reproduction/README.md) |
| Kiểm tra clipping, vùng nối và VRG | [Khảo sát](docs/investigations/README.md) |
| Kiến trúc, huấn luyện và thí nghiệm | [Các phương pháp](docs/methods/README.md) |
| Báo cáo, slide, tài liệu bàn giao | [Thư viện](docs/README.md) |
| Code dùng chung và Kaggle | [Hướng dẫn đọc code](scripts/README.md) |
| Quyết định và các hướng chưa thành công | [Nhật ký](SONICMASTER_DIARY.md) |
| Tìm lại đường dẫn cũ | [Bảng di chuyển](docs/MIGRATION.md) |

## Đọc kết quả

- **7.000 mẫu** dùng để tái lập SonicMaster. Không coi toàn bộ tập này là kiểm thử độc lập cho mô hình học thêm từ một phần trong đó.
- **Dev 280** dùng cho thử nghiệm ban đầu. **Val 560** dùng để lựa chọn cấu hình. **Confirm 1.960** là lần đánh giá riêng của các phiên bản được nêu trong từng báo cáo.
- V5-BlindRoute v3 và B0 dùng cấu hình khác nhau. Xem [ghi chú V5](docs/methods/v5/README.md) trước khi so điểm.

## Làm việc trên máy

Chạy các lệnh sau từ thư mục gốc. Lệnh đầu chỉ cần Python 3.11 và thư viện chuẩn, tạo mục lục cục bộ tại `output/INDEX.md` cho cả code chưa commit, slide và kết quả có trên máy.

```powershell
python scripts/build_local_index.py
tools/extension-env/Scripts/python.exe -m pytest scripts -q
```

Lệnh thứ hai dùng môi trường nghiên cứu đã cài trên máy nhóm. Một số test cần checkpoint V4, PyArrow, Essentia hoặc môi trường Linux có fcntl. Với máy mới, xem [phiên bản thư viện](environment-lock.txt), [nguồn mô hình](source-lock.json) và [hướng dẫn V5](docs/V5_C3_REPRODUCE.md). Từng thí nghiệm có thể cần dữ liệu, checkpoint hoặc quyền Kaggle riêng.

Git lưu code, tài liệu, cấu hình và các kết quả nhỏ được chọn. Dữ liệu âm thanh, khóa truy cập, môi trường và bản xuất cục bộ nằm ngoài Git. Không chạy script gửi job nếu chỉ cần đọc số liệu.

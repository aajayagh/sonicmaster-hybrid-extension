# V4-8 A1

[Phân tích pha](../../../scripts/extension/v4_8_phase_utility.py) → [huấn luyện](../../../scripts/extension/v4_8_step2_kaggle_train.py) → [thăm dò Val](../../../scripts/extension/v4_8_a1_pilot_val_probe.py) → [suy luận Dev](../../../scripts/extension/v4_8_a1_infer_dev_gpu.py).

Trên máy nhóm, báo cáo nằm ở `output/Report V4-8.md`. Điểm Confirm nằm trong `artifacts/10_extension/v4/confirm_1960_a1/`. Đọc bảng tổng hợp trước khi đối chiếu từng clip. Giữ riêng kết quả của 1.120 clip một suy hao.

## Chạy lại một clip Confirm

[Tải V4-8 A1 Replay](../../../artifacts/10_extension/v4/confirm_1960_a1/v48_a1_replay_backup.zip) · 20.747.455 byte. Đây là gói công khai trong repo, thay cho ghi chú lưu nội bộ ở cuối README ban đầu trong ZIP.

Gói chứa trọng số V4-7c và Local Head, mã suy luận, danh sách ID và hash của 1.960 trường hợp. Chỉ một bộ audio mẫu được đóng gói. Không cần huấn luyện lại hoặc tải trọng số V4-5p và V4-6.

Giải nén vào thư mục trống. Trong môi trường Python 3.11 có PyTorch 2.6.0 phù hợp với thiết bị, chạy từ thư mục vừa giải nén.

```powershell
cd v48_a1_replay
python -m pip install -r requirements.txt
python replay.py --out check.flac
```

Với cặp mới, dùng `python replay.py --input X.wav --a0 S.wav --out result.flac`. Cần cả đầu vào lỗi X và bản SonicMaster S của cùng đoạn, stereo 44.100 Hz. Chọn tên đầu ra chưa tồn tại.

Mẫu [SonicMasterDataset của AMAAI Lab](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/tree/04cc0dd51ff748b41373308d9ee152796c840233) có ID `1027669_deg1`, trích từ [Тянется нить](https://www.jamendo.com/track/1027669), giây 126–156 theo metadata. Gói kèm đầu vào suy hao EQ, bản SonicMaster và bản A1 để đối chiếu. Xem [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) cho nguồn dữ liệu.

Khi thử trên GTX 1650 với PyTorch 2.6.0+cu124, FLAC trùng từng byte với bản tham chiếu. Trên thiết bị khác, xem thêm `different_values` và `max_pcm_delta` để kiểm tra sai khác PCM.

SHA-256 của ZIP là `4d4774bcdc718f2a5a88e81bc80b201d1db2cdbe81009a2e78c40ad231bd4c5a`.

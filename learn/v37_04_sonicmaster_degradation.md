# T6 · Tái lập suy hao SonicMaster đến đâu?

**Trước khi thử.** Có mã sinh công khai. Ưu tiên code của bản A0 khóa khi khác bảng 6, ghi rõ khác biệt. Không mặc định có đúng thư viện IR. Mỗi bài chọn 7 biến thể và kiểm phân bố loại, số suy hao, mức độ cùng hidden clipping trên Val. Nhãn chỉ dùng để tạo bộ đánh giá và phân tích.

| Nhóm | Cách làm ở bản mã đã đọc |
|---|---|
| EQ | xband gồm 8–12 tâm log 40–16000 Hz, −6…+6 dB. mic chọn 1 trong 20 IR. bright và dark dùng high shelf 6 kHz, lần lượt − và +6…15 dB. airy giảm 10–20 dB ở 10 kHz. boom giảm 10–20 dB ở 120 Hz. warm giảm 6–20 dB ở 400 Hz. |
| EQ tiếp | clarity dùng Butterworth bậc 3–5, 4 kHz trong code, 2 kHz trong paper. mud lấy đầu ra Chebyshev II bandpass 200–500 Hz bậc 2, tham số 6–15 dB. vocal dùng bandstop 350–3500 Hz bậc 2, 6–20 dB. |
| Dynamics | comp ngưỡng −45…−38 dB, ratio 6–45, attack 3–150 ms theo code (paper tới 80), release 80–250 ms, bù 16–25 dB. punch dùng attack 3 ms, release 150 ms, nhìn trước 10 ms, ngưỡng thích nghi, giảm 8–15 dB. |
| Reverb | small 3–7 × 3–9 × 2,5–4 m, big 7–15 × 8–18 × 4–14 m, hấp thụ 0,05–0,30. mix 4–8 × 4–7 × 2,5–3,5 m, 1–2 tường hút âm. real dùng IR thực, 12 bản theo paper. |
| Biên độ và stereo | clip chuẩn hóa peak rồi nhân 2, 3 hoặc 5 và kẹp. volume đặt peak 0,001 / 0,003 / 0,01 / 0,05. stereo chép L+R vào cả hai kênh. |

**Quyết định.** Đối chiếu đúng file mic và RIR gốc trước khi tuyên bố tái lập. Mã có đường dẫn ngoài repo. Tập có IR thay thế phải báo rõ. Phép thử đối chiếu phân bố và fingerprint vẫn cần chạy.

[Paper, bảng 6](https://arxiv.org/pdf/2508.03448) · [Dataset card](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset) · [Lấy mẫu](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/dataset_scripts/degrade_final_chunks.py) · [Bộ lọc](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/dataset_scripts/deg_functions.py)

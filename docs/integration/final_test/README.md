# Final Test trên 50 bài MUSDB18-HQ

Nhóm chốt bảy hệ trước khi chạy. Hai lô Kaggle Tesla T4, mỗi lô 850 đoạn, tạo đủ 11.900 kết quả cho 1.700 mã đoạn. Mỗi bài có một đoạn chung dài 30 giây từ giây 15 đến trước giây 45. Mỗi đoạn gốc có 19 biến thể Single, 10 Double và 5 Triple. Mọi ca nhiều lỗi đều có một lỗi EQ. Giữ toàn bộ 50 bài trong mỗi nhóm. Không dùng điểm Final Test để đổi cấu hình hay loại mẫu.

- [Đặc tả và mã dựng tập](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/85bb7c7e1ff5345298fa26a3ba467fe03fbdee22/datasets/final_test) dùng [MUSDB18-HQ](https://doi.org/10.5281/zenodo.3338373) và các [phép tạo lỗi của SonicMaster](https://github.com/AMAAI-Lab/SonicMaster/tree/ab32b2d456e461b6bbc188d666caf2eabefa2f31/dataset_scripts).
- [Quy trình đã khóa](Provenance.json) ghi phiên bản, mã băm và cách chấm. SonicMaster A0 dùng prompt đã chốt cho từng đoạn. Chỉ dùng tham chiếu sạch để kiểm tra dữ liệu và chấm điểm. [V3 Blind E1-tight và V4-8 A1](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/4044f42cdd60e6bd82569644d7e8bb8e809b5d06/scripts/hybrid_bridge) cùng dùng A0 của đoạn đó. Từ “Blind” mô tả quyết định chuyển nhánh của V3.
- Cả hai [trọng số D032](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/58cb4931d434e0e36133cd91b0337f6e5d5de82e/D032_and_best_friends/D032_HANDOFF) nhận cùng đầu ra V4 tại cả hai đầu vào, bỏ EQ/M2, đệm phản chiếu bên ngoài và lặp khung cuối cho 2.040 khung thiếu bên trong lưới. [V5 B gốc](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/10f165adc8fb9a5f92091efa1c71b83d2d7027d1/docs/v5_b/README.md) là một hệ riêng. Giữ nguyên các bước giới hạn biên độ bên trong mỗi hệ.

## Tra cứu số liệu

| Tệp | Nội dung |
|---|---|
| [Four-Metrics.csv](Four-Metrics.csv) | 28 hàng cho 7 hệ và 4 nhóm. Overall gộp 950 Single, 500 Double và 250 Triple. |
| [Results-11900.csv](Results-11900.csv) | Khóa duy nhất là cặp `sample_id` và `method`. Một dòng cho mỗi đoạn và hệ. |
| [By-song-primary.csv](By-song-primary.csv) | 1.400 điểm trung bình theo bài, nhóm và hệ. Lọc theo nhóm trước khi tổng hợp. |
| [Paired-Four.csv](Paired-Four.csv) | 192 chênh lệch với mốc A0 hoặc V4, lấy hệ đang xét trừ mốc. Cột `ci_low` và `ci_high` là hai đầu khoảng 95%. |
| [Stability.csv](Stability.csv) | Khoảng biến thiên khi bỏ lần lượt từng bài. |
| [Levels.csv](Levels.csv) | Số đoạn và số mẫu vượt ±1 ở dạng float, số lần chạm biên PCM24 và sai lệch RMS. |
| [Single-by-effect.csv](Single-by-effect.csv) · [Guards.csv](Guards.csv) · [Sensitivity.csv](Sensitivity.csv) | 19 loại lỗi đơn, các cảnh báo và kiểm tra độ nhạy. |
| [V3-routing.json](V3-routing.json) · [Bridge-check.json](Bridge-check.json) | Phân tuyến V3 và kiểm chứng đầu vào chung của D032. |
| [Replay-350.csv](Replay-350.csv) · [Verification.json](Verification.json) · [Independent-Four.json](Independent-Four.json) | Một đoạn mỗi bài chạy lại trên cả bảy hệ. Các lượt chạy lặp chỉ dùng để kiểm chứng. |
| [Mac-audit.json](Mac-audit.json) | Đối chiếu riêng 667 đoạn chung. V3 chọn nhánh khác nhau ở ba đoạn. Điểm chính chỉ dùng kết quả Kaggle. |

**Cách đọc.** Mel-SSIM và PQ càng cao càng tốt. Mel-KL đã nhân 1.000 theo chiều từ bản sạch tới đầu ra và FAD-CLAP càng thấp càng tốt. Ba chỉ số đầu dùng 1.320.960 khung đầu của mỗi đoạn, stereo 44,1 kHz. Phổ Mel dùng tín hiệu trộn mono. PQ do Audiobox Aesthetics dự đoán, chưa có đánh giá nghe mù.

**FAD-CLAP.** Trích đặc trưng CLAP 512 chiều từ 10 giây giữa của tín hiệu chấm, trộn mono và đổi sang 48 kHz. Tính khoảng cách Fréchet cho từng nhóm với một vector tham chiếu lặp theo số biến thể của từng bài. Tính lại Overall trên đủ 1.700 cặp. Không có FAD từng đoạn hay từng bài. Khi nhóm khác nhau, nên đối chiếu các hệ trong từng nhóm.

**Khoảng tin cậy.** Lấy mẫu lại 50 bài có hoàn lại 10.000 lần với seed 203. Mỗi lượt giữ toàn bộ biến thể và hệ cùng nhau, tính lại FAD trên tập gộp rồi lấy hiệu. Dùng phân vị 2,5% và 97,5% của từng hiệu số, chưa hiệu chỉnh cho nhiều phép thử. Khoảng chứa 0 chưa cho phép kết luận hai hệ tương đương.

**Kiểm tra ngoại tuyến.** Chạy các lệnh sau từ thư mục gốc với thư viện trong `scripts/hybrid_bridge/requirements.txt`.

```sh
python -m pytest -q scripts/hybrid_bridge/test_final_report.py
python -m scripts.hybrid_bridge.final_report --out output/final-test
```

Tệp LaTeX và hình PDF dựng lại từ bảng điểm và bảng ghép cặp. Kiểm thử tính lại trung bình từng bài, từng nhóm và 144 khoảng của ba chỉ số từng đoạn. Với FAD, kiểm thử đối chiếu hiệu số với bảng gộp và biên bản kiểm tra độc lập. Muốn tính lại từ đầu 28 điểm FAD và 48 khoảng của FAD cần các vector CLAP lưu riêng. Bản lưu trong Git chỉ gồm số liệu, mô tả và thông tin kiểm chứng.

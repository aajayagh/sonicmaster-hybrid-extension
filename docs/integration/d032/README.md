# D032 trên SonicMaster Dev

[Bảng 5](../../report_sc203/tables/d032.tex) dùng sáu tổ hợp mới và hai bản phục hồi gốc. [Hình 6](../../report_sc203/figures/d032.pdf) cho biết thay đổi khi so với D032 cũ ở phần A và khi so với bản phục hồi gốc ở phần B. Các điểm và khoảng tin cậy là kết quả thăm dò trên 40 bài Dev.

## Dữ liệu

| Tệp | Nội dung |
|---|---|
| [eq_repeat.csv](eq_repeat.csv) | 1.680 điểm D032 cũ, có EQ/M2 và lặp mẫu biên phía ngoài |
| [noeq_reflect.csv](noeq_reflect.csv) | 1.680 điểm mới, bỏ EQ/M2 và phản chiếu ở hai đầu ngoài lưới |
| [means.csv](means.csv) | 47 điều kiện × 280 đoạn. Mỗi hàng gồm ba trung bình, số đoạn vượt ±1 và tổng số mẫu vượt trên hai kênh |
| [comparisons.csv](comparisons.csv) | 6 tổ hợp × 2 đối chứng × 3 chỉ số, gồm chênh lệch, khoảng 95% và hai cực trị khi bỏ từng bài |
| [eq_reflect_subset.csv](eq_reflect_subset.csv) | Đối chứng riêng dùng EQ/M2 và đệm phản chiếu trên 40 đoạn, một đoạn mỗi bài, sáu cấu hình. Bảng chính không tính thêm 240 dòng này |

Ghép [9.240 dòng cũ](../four/paired.csv), [560 dòng WRP](../wrp/scores.csv), rồi hai tệp D032 theo thứ tự trên. SHA-256 của bảng 13.160 dòng, một tiêu đề, xuống dòng CRLF, là `5d172f1895c1e5c0f1c03c3c8b4379f4835a6321e1f82caa9e09e047d90c1e0f`. Khoá ghép gồm mã đoạn và phương pháp. Mỗi phương pháp có đủ bảy đoạn của từng bài.

## Giao thức

Dùng [bản bàn giao D032](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/58cb4931d434e0e36133cd91b0337f6e5d5de82e/D032_and_best_friends/D032_HANDOFF/README.md) của Nhật và bản phục hồi ở phiên bản SC203 `83458c4`. Các bộ trọng số C, A và B ở bước 3.000 được nạp riêng, cùng kiến trúc Inverse31. Theo [mã chạy D032](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/58cb4931d434e0e36133cd91b0337f6e5d5de82e/D032_and_best_friends/D032_HANDOFF/D032_RUNTIME/worker32.py), đối số `'C'` của hàm dựng mạng và hàm dự đoán chọn kiến trúc chung. Tệp trọng số quyết định biến thể thực tế.

Bản bàn giao mô tả đầu vào thứ hai có EQ/M2. Nhóm tự triển khai bước ghép đoạn vì bản Git này thiếu `tools/restore_audio.py`. Sáu tổ hợp mới là biến thể thử nghiệm. Cả hai cổng nhận cùng đoạn V3 hoặc V4 và vẫn dùng tám đặc trưng ngữ cảnh. Không dùng bản sạch hay nhãn suy hao để suy luận, ghép hoặc chọn kết quả.

- Mở rộng 1.320.960 khung thành lưới 30 giây bằng cách lặp khung cuối thêm 2.040 lần. Phản chiếu 441.000 khung thật ở mỗi đầu ngoài lưới, bỏ qua khung biên. Cắt 2.040 khung bù sau khi ghép.
- Mỗi cửa sổ 30 giây sinh 10 giây giữa. Ghép năm phần với bước 5 giây và trọng số nửa cosin bù nhau. Chấm toàn đoạn float32 stereo 44,1 kHz trước khi giới hạn đỉnh. Trên CPU với PyTorch 2.11, nhóm đã chấm lại 1.680 đầu ra và kiểm tra 8.400 phần dự đoán. 120 đầu ra chạy lại trên đủ 40 bài khớp từng mẫu.
- Dùng Mel-SSIM, Mel-KL × 1.000 theo chiều sạch đến đầu ra và sai số RMS tuyệt đối theo dB. Lấy hiệu bản mới trừ đối chứng theo đoạn rồi lấy trung bình bảy đoạn mỗi bài. Lấy mẫu lại 40 bài có hoàn lại 10.000 lần, PCG64, hạt giống 203. Khoảng 95% dùng phân vị 2,5 và 97,5, chưa hiệu chỉnh nhiều phép so sánh.
- Đối chứng 40 đoạn sử dụng biến thể `deg(1 + i % 7)` cho bài thứ i, bắt đầu từ 0, sau khi sắp xếp mã bài dạng chuỗi. Giữ nguyên cách đệm, so từng đầu ra với đúng đoạn và bộ trọng số. Mức giảm Mel-KL khi bỏ EQ/M2 trên tập con này chỉ áp dụng cho 40 đoạn.

## Dựng lại báo cáo từ điểm đã lưu

Tại gốc kho mã, dùng Python 3.11 với các phiên bản trong [requirements.txt](../../../scripts/hybrid_bridge/requirements.txt).

```bash
python -m scripts.hybrid_bridge.d032_report --out output/d032
python -m pytest -q scripts/hybrid_bridge/test_d032_report.py
```

Lệnh đầu dựng hai bảng CSV tổng hợp, bảng LaTeX `d032.tex` và hình `d032.pdf`. Kiểm thử đối chiếu số liệu, hai mốc so sánh, phép kiểm tra 40 đoạn và nội dung Bảng 5. Các lệnh chỉ cần điểm đã lưu để dựng lại thống kê. Tệp âm thanh, mô hình và bộ nhớ đệm nằm ngoài gói báo cáo.

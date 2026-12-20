# Final Test · MUSDB18-HQ-1700 v1

Tập kiểm tra ngoài dành cho phục hồi nhạc. Nhóm đã sinh tín hiệu, kiểm tra tệp và khóa danh sách ca. **Chưa chạy mô hình, nghe để chọn cấu hình hay chấm điểm trên tập này.** Chỉ mở sau khi nhóm chốt checkpoint, cách dùng prompt, cấu hình hậu xử lý và quy tắc đánh giá. Không dùng bộ này để chọn ô trong ma trận.

[Tải danh sách 1.700 ca](samples.csv) · [Tham số và prompt](manifest.jsonl) · [50 bài nguồn](sources.json) · [Kết quả kiểm tra](audit.json) · [Kiểm tra trùng nguồn](OVERLAP.md)

| Nhóm | Mỗi bài | Tổng |
|---|---:|---:|
| Single | 19 | 950 |
| Double | 10 | 500 |
| Triple | 5 | 250 |
| Tổng | 34 | 1.700 |

Có 50 đoạn tham chiếu và 1.700 đầu vào suy hao. Mỗi đoạn lấy giây 15 đến trước giây 45 của `test/<artist - track>/mixture.wav`, stereo 44.100 Hz, 1.323.000 khung, FLAC PCM16. Một bài chỉ đóng góp **một đoạn chung** cho cả 34 ca. Bản phối gốc là tham chiếu, không đảm bảo là bản master hoàn hảo.

## Cách sử dụng

Git lưu đặc tả, ID, tham số và hash. Audio được dựng riêng trên máy từ nguồn chính thức. Dùng Python 3.11, curl hỗ trợ HTTP Range, mạng tới Zenodo và GitHub, khoảng 9 GB trống. Từ thư mục gốc repo, chạy trong môi trường Python riêng.

```bash
python -m pip install -r datasets/final_test/requirements.txt
python datasets/final_test/verify.py
python datasets/final_test/fetch.py data/hq1700/cache
python datasets/final_test/build.py data/hq1700/cache data/hq1700/audio --jobs 3
python datasets/final_test/verify.py data/hq1700/audio --index data/hq1700/local_index.csv
```

- Dòng kiểm tra đầu xác nhận đặc tả, không cần audio. Script tải đọc phần đầu các tệp nén qua HTTP Range, kiểm tra PCM của đoạn trích với hash đã khóa. Không kiểm MD5 toàn bộ ZIP 22,7 GB. Không dùng bản MUSDB18 nén AAC thay cho HQ.
- Script dựng tải bốn tệp nguồn từ commit SonicMaster đã ghim, kiểm SHA-256 trước khi thực thi. Dùng thư mục cache riêng. Không chạy Python với tùy chọn `-O`. Không tự bỏ kiểm tra khi môi trường khác tạo hash khác.
- Tách theo bài bằng `--first 1 --last 20` và `--first 21 --last 50` nếu cần. Dòng cuối nhận nhiều thư mục audio, mỗi ID chỉ được xuất hiện một lần. Thư mục có `records.json` đã hoàn tất sẽ được bảo vệ khỏi ghi đè. Có thể kiểm tra một ca tạo lại bằng cách chạy `--first 1 --last 1` vào một thư mục khác.
- Các hash audio tính trên PCM int16 little-endian, thứ tự khung rồi kênh, không gồm header FLAC. Trên máy nhóm đã tạo lại riêng HQ01 và đối chiếu 34/34 ca. Mỗi hàng CSV có đường dẫn tương đối tới input và clean. JSONL ghi cả prompt thay thế, tham số từng nhóm và số giá trị vượt dải trước khi ghi PCM.

## Giao thức suy hao

Dùng các phép biến đổi, khoảng tham số và câu lệnh từ [SonicMaster ab32b2d](https://github.com/AMAAI-Lab/SonicMaster/tree/ab32b2d456e461b6bbc188d666caf2eabefa2f31/dataset_scripts). Mỗi ca có seed riêng. Thứ tự xử lý là Dynamics → EQ → Reverb → Stereo → Amplitude, bỏ qua nhóm không có trong ca. Mỗi ca có tối đa một lỗi mỗi nhóm.

| Nhóm | Nhãn |
|---|---|
| Dynamics | comp, punch |
| EQ | xband, mic, bright, dark, airy, boom, clarity, mud, warm, vocal |
| Reverb | small, big, mix, real |
| Stereo | stereo |
| Amplitude | clip, volume |

Đây là **bài kiểm tra riêng**, không phải bản sao phân phối của 7.000 mẫu SonicMaster.

- Single áp từng lỗi cho cả 50 bài. Double lấy mỗi nhãn EQ một lần trên mỗi bài và ghép với một nhãn khác nhóm. Triple xoay vòng năm nhãn EQ và ghép hai nhãn thuộc hai nhóm khác nhau. Mọi ca nhiều lỗi đều có EQ, không đại diện cho tổ hợp thiếu EQ. Số lượt từng nhãn trong từng nhóm có trong audit.json.
- Tắt bước thêm clipping ngẫu nhiên ẩn để giữ số thao tác đã khai báo. Xuất PCM16 vẫn có thể giới hạn biên độ. Xem trường `peak_overflows` và phân tích riêng khi cần.
- Áp dụng đủ 19 nhãn thay vì lọc bài theo cường độ stereo hoặc giọng. `vocal` là lọc 350–3.500 Hz theo code gốc, không dùng stem hát. `stereo` cộng hai kênh và sao ra trái/phải. Với nguồn ít khác biệt hai kênh, lỗi này có thể nhẹ. `low_side_sources` liệt kê bài có độ lệch chuẩn L−R ≤ 0,08, nên báo thêm kiểm tra độ nhạy.
- Cố định thứ tự IR, dùng [POLIPHONE](https://zenodo.org/records/13903412) cho mic và [DetmoldSRIR](https://zenodo.org/records/4116247) cho real. [Danh sách IR](ir.json) nêu tệp nguồn và hash. Với pyroomacoustics 0.11.0, chuyển absorption cũ sang hệ số năng lượng 1 − (1 − a)². Cắt đuôi sau 30 giây.

## Khi báo cáo

Đánh giá Single, Double, Triple, All riêng. Báo cả 19 chỉ số thuộc tính trên Single, số ca hợp lệ, guard và độ nhạy khi mẫu có nhiều lỗi. So sánh ghép cặp trên đúng ID. Lấy mẫu lại theo **50 bài**, giữ 34 biến thể cùng nhau. Không coi 1.700 dòng là 1.700 nguồn độc lập. Các bài có thể cùng nghệ sĩ. Khóa mọi phương pháp trước khi đánh giá, không đổi cấu hình sau khi thấy kết quả. Phân biệt kết quả dùng prompt theo nhãn và kết quả chạy mù.

## Nguồn

Z. Rafii, A. Liutkus, F.-R. Stöter, S. I. Mimilakis và R. Bittner, [MUSDB18-HQ, Zenodo 3338373](https://doi.org/10.5281/zenodo.3338373). Dùng cho mục đích giáo dục, tuân thủ điều khoản của chủ sở hữu bản ghi. Repo không phát hành lại audio hoặc IR. Xem thêm [bộ sinh và bài báo SonicMaster](https://github.com/AMAAI-Lab/SonicMaster).

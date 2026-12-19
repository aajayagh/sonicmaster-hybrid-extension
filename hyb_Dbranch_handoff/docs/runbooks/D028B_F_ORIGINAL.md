# D028B–F: năm benchmark song song (5 notebook T4 x2)

Mục tiêu: tiếp tục D028A, khai thác EQ32/EQ_TF32/M2, WRP_FREQ, KVAE, residual, ROOM/WPE và kiểm chứng 90 giây/prompt. Không huấn luyện mới một mô hình end-to-end ở giai đoạn này. Tất cả cấu hình mới cố định, chỉ nhận waveform đầu vào; F dùng nhãn **chỉ để cung cấp prompt cho baseline SM**. COPY/Input và GT chỉ là đối chứng.

## 1. Cách chạy
Import 5 notebook riêng, mỗi notebook chọn GPU T4 x2 và Internet ON, chạy **Save Version → Save & Run All**. FULL mặc định, không đổi cấu hình nghiên cứu, dùng đồng thời hai GPU độc lập. Chỉ sử dụng các phiên/tài khoản được phép theo điều khoản và hạn mức Kaggle. Không phải chờ notebook khác hoặc chạy merger riêng.

Gắn đúng các dataset đã dùng thành công cho D028A ở cả 5:
1. Restoration64 (manifest, generator, metadata, GT).
2. ResearchBank FULL (cùng phiên bản B20/D028A, bao gồm repo và cache).
3. Checkpoints_2 chứa D025CL1 và D025R1.
4. D013C2_FULL32_Checkpoints (R3_WAVE + KVAE_ONLY_ADAPTER); nếu trước đây dùng D028A_WRP_REQUIRED_CHECKPOINTS thì dùng lại dataset đó.
5. D025B19_FULL_Reports và D025B20_FULL_Reports (đúng policy SHA).
6. AIR v1.4: tái dùng archive/thư mục MAT hoặc tải tự động. EQ32/EQ_TF32/M2 đã được nhúng. Không cần đính kèm 5 ZIP P01–P05 của D028A, không cần D028A_FULL_Reports để chạy.
   Lưu ý: dùng cùng dataset, package và AIR đã chạy D028A; nếu có nhiều bản trùng tên cần override đúng đường dẫn. Kaggle giải nén ZIP thành thư mục là bình thường.

| Benchmark | Tổng ca | Ca / GPU | Phương pháp/ca (gồm đối chứng) | Dòng | Ca PQ/CLAP |
|---|---:|---:|---:|---:|---:|
| B | 612 | 306 | 13 | 7956 | 88 |
| C | 612 | 306 | 14 | 8568 | 88 |
| D | 612 | 306 | 15 | 9180 | 88 |
| E | 48 × 90 s | 24 | 9 | 432 | 48 |
| F | 76 | 38 | 8 | 608 | 76 |

B/C/D: dùng lại đúng 150 calibration + 462 validation, giữ audit waveform và cùng bộ 19 degradation; không tính lại 450 fit cases. B: tách strength EQ/M2, LEVEL_DYN, loại bỏ shelf trùng lặp, đảo thứ tự. C: residual WRP/KVAE theo Mid, Side, envelope, RESIDUAL25. D: room/clip residual trước/sau EQ, preserve side, WPE. Không chọn expert theo nhãn.
E: 12 validation tracks × 4 chế độ predeclared (clean, muddiness+compression, volume+destereo+clipping, big_room+vocals), 90 giây liên tục. So sánh SM 30s context/10s core OLA, D028 full/half OLA, EQ/M2 toàn track, EQ theo OLA rồi M2 toàn track, seam, stereo, dynamics. Đây là ca mới trên các bài validation đã dùng, không phải tập test track mới.
F: 19 degradation × 4 ca đã có trong cohort PQ/CLAP trước, đúng cùng input và 30s context / 10s core. SM: generic, chuỗi prompt rỗng, prompt đúng (ResearchBank; fallback câu chỉ dẫn reverb cho real RIR), prompt sai (volume thay cho tác vụ khác / reverb thay cho volume). D028 không dùng văn bản, chỉ chạy một lần mỗi cấu hình. Prompt cụ thể xuất vào routes_and_prompts.csv. Không khẳng định parity chính thức hoặc mọi kiểu prompt sai.

## 2. Checkpoint
- Worker ghi JSON nguyên tử mỗi ca, hash audio, ghi CLAP/PQ từng file.
- ZIP checkpoint nội bộ tự tạo sau ~2 phút nếu có tiến độ, mỗi 10 phút, khi lỗi/kết thúc. Không HF commit, không commit dataset, không upload off-session.
- Worker lỗi tự retry 1 lần; GPU còn lại tiếp tục. Nếu thiếu worker: INCOMPLETE, không xuất FULL_Reports.
- Đính kèm CHECKPOINT.zip đúng nghiên cứu (hoặc thư mục giải nén) vào notebook tương ứng, giữ LOCAL_TAG và code; RESTORE_FROM tự tìm. Chỉ đơn vị thiếu/hỏng chạy lại. Nếu toàn bộ /kaggle/working mất và không lưu được ZIP thì không thể resume.
- Cần đủ thời gian quota cho worker. C (4s codec nhiều lần), D (WPE) và E (11 cửa sổ SM trên 90s) có thể chạy lâu; không có phép đo T4 thực tế cho phiên bản này.

## 3. Gửi kết quả
Mỗi notebook tự xuất D028X_FULL_Reports.zip khi hoàn tất. Gửi lại cả 5 file FULL_Reports, hoặc nếu lỗi gửi STATUS + log và checkpoint tương ứng. FULL_Part là bản kiểm chứng hai worker, giữ nếu muốn audit; CHECKPOINT dùng resume.
Báo cáo chứa metrics mỗi ca, 19 degradation/cross-attribute, overall, bootstrap paired theo track, PQ, FAD-CLAP, prompt logs, manifest listening, FINAL_STATUS với hash. Stereo FLAC có tên phương pháp được xuất riêng vào D028X_LISTENING.zip để file metrics nhỏ hơn.
Listening chỉ giảm gain chung cho tất cả phương pháp trong cùng ca để tránh clip; giữ tương quan âm lượng, không loudness-match từng phương pháp. B/C/D xuất tập con cố định từ 88 ca; E/F xuất toàn cohort (E đoạn 35–55 giây, F 10s center). Không blind.
B/C/D khóa một cấu hình toàn cục bằng objective D028A trên calibration trước khi đọc bảng validation; COPY là đối chứng zero objective, không ứng viên. Báo cáo không coi winner có objective âm là an toàn. E/F chỉ so sánh cấu hình định sẵn, không chọn bằng validation.
Không đụng tập 12 test_reserved. Metric dựa trên Appendix A.5, không phải evaluator chính thức bitwise. Các kết quả validation liên tiếp là nghiên cứu phát triển, không được tuyên bố độc lập cuối cùng.

## 4. QA
Tái sử dụng preflight/dependencies, loader/checkpoint/hash và code inference D028A đã chạy thành công trên 10 GPU. Tất cả Python cell và worker đã compile, plan exact hash, kiểm thử luồng candidate bằng mock và aggregation bằng fixture (không phải kết quả nghiên cứu). Chưa thực thi inference mới trên T4, không thể bảo đảm không có lỗi Kaggle. Canaries runtime, dependency và model asset checks giữ nguyên.

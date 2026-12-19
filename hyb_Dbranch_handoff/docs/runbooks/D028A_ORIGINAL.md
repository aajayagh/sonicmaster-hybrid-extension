# D028A — 5 notebook T4×2 + CPU merge

## 1. Khởi chạy
- Chỉ sử dụng các phiên/tài khoản mà điều khoản và hạn mức Kaggle cho phép.
- Import P01, P02, P03, P04, P05 vào năm notebook khác nhau. Không chạy lặp / đổi SHARD_ID.
- Mỗi notebook chọn Accelerator GPU T4 x2, Internet ON, Save Version → Save & Run All.
- Chạy FULL mặc định. Mỗi notebook có hai worker độc lập; source worker giống hệt nhau.
- Đính kèm cho **tất cả 5 notebook**: Restoration64, ResearchBank FULL dùng B20, Checkpoints_2 (D025CL1/D025R1), D013C2_FULL32_Checkpoints (R3_WAVE + KVAE_ONLY_ADAPTER), D025B19_FULL_Reports, D025B20_FULL_Reports. AIR v1.4 tải tự động hoặc chỉ định thư mục MAT/ZIP gốc. EQ/M2 checkpoint đã nhúng.
- Kaggle thường giải nén dataset; notebook hỗ trợ dữ liệu giải nén. Nếu có nhiều phiên bản trùng tên, chọn đúng override, không thay đổi model/policy.

| Phần | GPU global | Ca | Dòng metrics | PQ/CLAP ca |
|---|---|---:|---:|---:|
| P01 | 0,1 | 213 | 8520 | 18 |
| P02 | 2,3 | 213 | 8520 | 18 |
| P03 | 4,5 | 212 | 8480 | 18 |
| P04 | 6,7 | 212 | 8480 | 17 |
| P05 | 8,9 | 212 | 8480 | 17 |
| Tổng | 10 GPU | 1062 | 42480 | 88 |

## 2. Checkpoint, lỗi và tự khôi phục
- Worker ghi nguyên tử sau mỗi ca; checkpoint perceptual sau mỗi tệp điểm.
- Parent tạo ZIP cục bộ đầu tiên sau khoảng 2 phút kể từ khi launch (nếu có tiến độ), sau đó mỗi 10 phút, khi phát hiện lỗi và khi dừng/kết thúc. Không upload, commit HF, commit Kaggle Dataset hay chờ mạng cho checkpoint.
- ZIP rolling được kiểm CRC, có manifest SHA256 mỗi file. File cũ không bị thay thế nếu tạo ZIP mới thất bại.
- Một worker lỗi sẽ thử lại một lần; worker kia vẫn chạy. Nếu còn lỗi, notebook kết thúc với STATUS.json = INCOMPLETE, checkpoint + log. Không xuất FULL_Part nếu thiếu worker.
- Nếu thất bại: giữ hoặc tải D028A_Pxx_CHECKPOINT.zip của đúng phần; đính kèm ZIP hoặc thư mục đã giải nén làm Kaggle input cho chính Pxx; giữ code, LOCAL_TAG và dataset cũ. Save & Run All. RESTORE_FROM mặc định tự tìm, có thể chỉ định nếu cần.
- Nếu worker hoàn chỉnh đã có archive hợp lệ, bỏ qua toàn bộ worker. Mọi ca chưa đầy đủ, lỗi hash hoặc thiếu audio cần thiết sẽ được chạy lại.
- Nếu timeout/hard kill làm mất /kaggle/working trước khi Kaggle giữ output, checkpoint cục bộ cũng có thể mất. Không có cách đảm bảo tồn tại ngoài phiên mà không lưu ở nơi bền vững. Hãy tải checkpoint từ phiên đang chạy nếu giao diện cho phép, hoặc lưu output khi có thể. Không cam kết thời gian chạy hoặc 100% không lỗi GPU.

## 3. Kết quả
Mỗi phần thành công tạo:
- D028A_Pxx_FULL_Part.zip (kết quả để ghép, chỉ khi cả hai worker hoàn tất)
- D028A_Pxx_CHECKPOINT.zip (khôi phục, có thể lớn)
- D028A_Pxx_STATUS.json (COMPLETE / INCOMPLETE)
- D028A_Pxx_Wxx_attemptN.log

Khi có đủ 5 FULL_Part, tạo Kaggle input từ các file đó (hoặc thư mục đã giải nén), đính kèm thêm hai báo cáo B19/B20, import D028A_MERGE_FULL_CPU.ipynb, Accelerator None, Save & Run All. Không cần GPU. Merger khóa một cấu hình trên 150 calibration cases trước đọc kết quả 462 validation cases, xuất D028A_FULL_Reports.zip. Không ghép CHECKPOINT.zip. Không dùng kết quả partial để ra kết luận.

## 4. QA trước giao
- Biên dịch tất cả cell Python và worker source; mã worker giống 100% giữa 5 phần.
- Xác minh trên plan B20 thật: 1062 case ID không trùng, 88 ca PQ/CLAP đúng cohort, số ca theo bảng.
- Mô phỏng ghi ZIP, xóa thư mục và phục hồi từ ZIP lẫn thư mục giải nén; từ chối checkpoint không đúng shard.
- Mô phỏng một worker lỗi rồi retry thành công, lỗi vĩnh viễn dẫn tới INCOMPLETE, worker còn lại không bị hủy.
- Thử toàn bộ CPU merge với provenance B20 thật nhưng giá trị metrics lặp giả lập: 10 archive, 42480 dòng, 3520 dòng PQ, global lock và báo cáo hoàn chỉnh; không phải kết quả nghiên cứu.
- Chưa chạy full inference trên Kaggle/T4 thật. Preflight tiếp tục kiểm tra dependency, model/weight, policy, split, AIR và hash waveform tại runtime.

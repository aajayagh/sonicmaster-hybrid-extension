# Đối soát SC203 ngày 14/12/2026

Đọc hai bảng tại main 4e46d77 và đối chiếu với nhánh cbc3f56, đĩa và API. Chỉ đọc mô tả lịch sử của tập khóa từ plan. Repo chính đã gộp vào codex/v5-plan tại 15dcbfc. Mọi liên kết tương đối đi từ gốc repo nếu không ghi khác.

## Plan sau C3b §0

| Dòng | Trạng thái thực và bằng chứng |
|---|---|
| C3b | DONE. Kaggle sc203-v5-c3-score-r1 COMPLETE. [Bản sao summary](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json), spectral, pq. |
| Thăm dò | Đã ghi 54 phép đo trong plan. Thiếu edge_cases.json riêng. |
| C3c.1 | DONE. Thiếu r01 gốc, [tái lập](../../artifacts/10_extension/v5/post_c3b/r05/r01_replay/protocol.json) từ 45 guard đã kiểm. |
| C3c.2 | Đã chạy theo §7. Kaggle c3c-r04-a-v1 và b-v1 có telemetry 7 shard. Thiếu parity gộp. |
| C3c.3 | [Hai guard gộp](../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json) có trong Git. Thiếu export.csv toàn bộ. |
| C3d.1 | Plan xác nhận đủ. local100, last280, recover-local v1 có các file từng phần. Thiếu protocol gộp. |
| C3d.2 | Có factorial_fad.json trong r04. effects.csv, interaction_ci.json chỉ thấy trên từng phần. |
| C3d.3 | DONE O1/O2. oracle_screen.json, decision.json trong r04. O3 riêng trong T5. |
| C3d.4 | DONE. Cả hai v2 COMPLETE, đủ 560, [tổng hợp](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json). |
| C3d.5 | Có strength_summary.json trong Git, thiếu strength.csv toàn bộ. |
| C3d.6 | Chưa chạy, cần parity A0 float. |
| C3e | Không có bằng chứng đã chạy. Chẩn đoán r05 theo yêu cầu mới. |
| M | Có M0 và quét MR-STFT. Chưa có so khớp PQ. |
| Xác nhận | Đã đăng ký, chưa chấm. |
| C4 | ĐÓNG. Không có quyết định qua gate. |

## Bảng đầu plan cuối

| Dòng | Đối chiếu |
|---|---|
| P0.1 A | DONE theo bảng và diary. Không mở lại Locked Confirm. |
| P0.2 B1 | DONE. v3_action_audit/extended, plan_followup/b1_replay.json trong Git. |
| P0.3 B2, E1–E5 | DONE. oracle_b2_dev280/results_table.md trong Git. |
| P0 W1–W5 | DONE phần có dữ liệu. plan_followup, docs/v5_plan/REPORT.md, docs/v36/REPORT_V36.md và artifacts/v36/medley. Ba bản đầy đủ còn thiếu. |
| P1.1–P1.4 B3, B4, B5, W4 | DONE. plan_followup/b3,b4,b5 và artifacts/v36/blind_prompt. |
| P1.5 B6 | DONE trên Kaggle dù bảng cũ ghi chưa chạy. Hai Stage 2 r1, score-r2 và [tính lại CI](../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json). |
| C rồi D | C1, C2, C3-data đã có receipts. C3 có 4 SHA và split. C3b không chọn được cấu hình. C4, C5, D chưa có kết quả mới. |

## Đĩa và Git từ 10/12

- sc203-hybrid-v36 ở bao/v5-blindprompt-ext-valgen aac5149 sạch trước khi liên kết docs/v37. Worktree codex/v5-plan sạch tại cbc3f56 trùng origin trước merge. Không có commit V37 cũ. Chỉ mở rộng sparse checkout cho các đường cần thiết.
- sc203 ở master chưa có commit. Có bản cục bộ deliverables/V5-nghien-cuu-gamma-20261210.zip và ba thư mục v5-gamma-dev-20261210, v5-gamma-followup-20261210, v5-tone-width-20261210. Không dùng làm điểm C3. Không thấy tệp mới tương ứng ở sc203-ag-v26, sc203-ag-v34, sc203-lanes. Không có CLAUDE_REVIEW_20261213.md trong các thư mục đã kiểm. Không mở nội dung dữ liệu khóa.
- Dùng docs/KAGGLE_POOL.md tại sc203/.worktrees/research-v5-panel và SDK cũ trong .git/v36-runtime. Cache riêng .git/v37. Chưa cấp quyền tạm. [Lịch sử submit](LEASE.md).

## Kiểm tra lại ngày 14/12, 09:45 VN

Đã phục hồi [640 file tham chiếu](../../artifacts/10_extension/v5/post_c3b/r05/reference_receipt.json) qua sc203-v37-ref-r1, khớp cả danh sách SHA ban đầu. [External](../../artifacts/10_extension/v5/post_c3b/r05/external) có đủ 420 trường hợp độc lập và 50 mẫu C5. V37 đã cấp **READER tạm thời** cho hai tài khoản của pool để chạy các fold chẩn đoán. Biên nhận [ACCESS](ACCESS.jsonl) ghi từng thay đổi và [LEASE](LEASE.md) ghi từng phiên. Chưa chấm ứng viên và không dùng kết quả ngoài cho chọn cấu hình.

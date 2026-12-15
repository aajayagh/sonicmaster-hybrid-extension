# Đối soát SC203 ngày 14/12/2026

Đọc hai bảng tại main 4e46d77 và đối chiếu với nhánh cbc3f56, đĩa và API. Chỉ đọc mô tả lịch sử của tập khóa từ plan. Repo chính đã gộp vào codex/v5-plan tại 15dcbfc. Mọi liên kết tương đối đi từ gốc repo nếu không ghi khác.

## Plan sau C3b §0

| Dòng | Trạng thái thực và bằng chứng |
|---|---|
| C3b | DONE. Kaggle sc203-v5-c3-score-r1 COMPLETE. [Bản sao summary](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json), spectral, pq. |
| Thăm dò | Đã ghi 54 phép đo trong plan. Thiếu edge_cases.json riêng. |
| C3c.1 | DONE. Thiếu r01 gốc, [tái lập](../../artifacts/10_extension/v5/post_c3b/r05/r01_replay/protocol.json) từ 45 guard đã kiểm. |
| C3c.2 | Đã nhận [parity toàn Val](../../artifacts/10_extension/v5/post_c3b/r04/c3c/parity.json) từ main a4f6e72. |
| C3c.3 | Đã kiểm [4.480 dòng](../../artifacts/10_extension/v5/post_c3b/r04/c3c/export.csv), tám cách xuất trên cùng 560 ID. |
| C3d.1 | [Giao thức gộp](../../artifacts/10_extension/v5/post_c3b/r04/c3d/protocol.json) khớp checkpoint và danh sách đã đăng ký. |
| C3d.2 | Đã nhận [effects.csv](../../artifacts/10_extension/v5/post_c3b/r04/c3d/effects.csv) và [CI tương tác](../../artifacts/10_extension/v5/post_c3b/r04/c3d/interaction_ci.json). Xem đối soát bên dưới. |
| C3d.3 | O1/O2 từ r04. [O3 đã đo trên 16 nguồn](../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json), không đạt 5%. |
| C3d.4 | DONE. Cả hai v2 COMPLETE, đủ 560, [tổng hợp](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json). |
| C3d.5 | Đã kiểm [2.800 dòng](../../artifacts/10_extension/v5/post_c3b/r04/c3d/strength.csv), năm mức trên đủ 560 ID. |
| C3d.6 | DONE. Đã xác minh [8 ca thử](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_parity.json) và 560 clip. [Tăng loss 22,78%](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json). |
| C3e | Đã đủ [2.940 đoạn ngoài fold](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json). Đã kiểm [chính sách M3 trên 560 clip](../../artifacts/10_extension/v5/post_c3b/r05/m3route0/policy.json). [PCM16](../../artifacts/10_extension/v5/post_c3b/r05/m30/result.json) và [PCM24](../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) đã xong. Không đạt ngưỡng giảm loss. |
| M | [M1, M2, M3 và EnvA0](../../artifacts/10_extension/v5/post_c3b/r05/methods/comparison.md) đã xong. [Cả hai κ dương đều ngoài miền PQ của M1](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json). |
| Xác nhận | [Độc lập T6.2](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) đã xong, trượt PQ và punch. [MedleyDB](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) mô tả hai bài. [Cả ba seed](../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv) đều đã chấm và gộp, không lượt nào đạt toàn bộ guard. |
| C4 | [ĐÓNG](NO_C4_REPORT.md). Trượt điều kiện Val và điều kiện độc lập. Chưa thực hiện hai phép kiểm notebook. |

## Bảng đầu plan cuối

| Dòng | Đối chiếu |
|---|---|
| P0.1 A | DONE theo bảng và diary. Không mở lại Locked Confirm. |
| P0.2 B1 | DONE. v3_action_audit/extended, plan_followup/b1_replay.json trong Git. |
| P0.3 B2, E1–E5 | DONE. oracle_b2_dev280/results_table.md trong Git. |
| P0 W1–W5 | DONE phần có dữ liệu. plan_followup, docs/v5_plan/REPORT.md, docs/v36/REPORT_V36.md và artifacts/v36/medley. Ba bản đầy đủ còn thiếu. |
| P1.1–P1.4 B3, B4, B5, W4 | DONE. plan_followup/b3,b4,b5 và artifacts/v36/blind_prompt. |
| P1.5 B6 | DONE trên Kaggle dù bảng cũ ghi chưa chạy. Hai Stage 2 r1, score-r2 và [tính lại CI](../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json). |
| C rồi D | C1, C2, C3-data đã có receipts. C3 có 4 SHA và split. C3b không chọn được cấu hình qua gate. C4 đóng. [C5](../../artifacts/10_extension/v5/post_c3b/r05/c5/paired.json) và [bài dài](../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) đã hoàn thành. [Gói nghe Val](LISTENING_PACK.md) đã kiểm, chưa thu phiếu. |

## Đĩa và Git từ 10/12

- sc203-hybrid-v36 ở bao/v5-blindprompt-ext-valgen aac5149 sạch trước khi liên kết docs/v37. Worktree codex/v5-plan sạch tại cbc3f56 trùng origin trước merge. Không có commit V37 cũ. Chỉ mở rộng sparse checkout cho các đường cần thiết.
- sc203 ở master chưa có commit. Có bản cục bộ deliverables/V5-nghien-cuu-gamma-20261210.zip và ba thư mục v5-gamma-dev-20261210, v5-gamma-followup-20261210, v5-tone-width-20261210. Không dùng làm điểm C3. Không thấy tệp mới tương ứng ở sc203-ag-v26, sc203-ag-v34, sc203-lanes. Không có CLAUDE_REVIEW_20261213.md trong các thư mục đã kiểm. Không mở nội dung dữ liệu khóa.
- Dùng docs/KAGGLE_POOL.md tại sc203/.worktrees/research-v5-panel và SDK cũ trong .git/v36-runtime. Cache riêng .git/v37. Chưa cấp quyền tạm. [Lịch sử submit](LEASE.md).

## Kiểm tra lại ngày 14/12, 09:45 VN

Đã phục hồi [640 file tham chiếu](../../artifacts/10_extension/v5/post_c3b/r05/reference_receipt.json) qua sc203-v37-ref-r1, khớp cả danh sách SHA ban đầu. [External](../../artifacts/10_extension/v5/post_c3b/r05/external) có đủ 420 trường hợp độc lập và 50 mẫu C5. V37 đã cấp **READER tạm thời** cho hai tài khoản của pool để chạy các fold chẩn đoán. Biên nhận [ACCESS](ACCESS.jsonl) ghi từng thay đổi và [LEASE](LEASE.md) ghi từng phiên. Chưa chấm ứng viên và không dùng kết quả ngoài cho chọn cấu hình.


## Bổ sung lúc 22:05 VN ngày 14/12

Đã gộp a4f6e72 vào codex/v5-plan ở 1d67874, chỉ thêm sáu tệp r04 của Thảo Anh. Các cặp ID và nguồn khớp Val 560. Bảng hiệu ứng gồm 3.014 hàng, trong đó MR-STFT PCM16, MR-STFT float, SSIM, KL và PQ có đủ 560 clip mỗi phép, MSD có 214 clip reverb trên 79 nguồn. Bảng parity ghi sai số overlap-add tối đa 4,77 × 10⁻⁷. Trường original_max_abs của r04 để trống. Kết quả tái lập PCM16 mới ở r05 được kiểm riêng. Hai quyền tạm với bộ crop đã thu hồi. Hai quyền Val560 khác còn phục vụ codec và thống kê M1, xem [nhật ký](ACCESS.jsonl).

## Cập nhật lúc 23:09 VN

Đã đối chiếu 560 ID của mỗi mức M1. Thu hồi quyền Val560 của hoangan269 sau M1, xác minh HTTP 403. Không thu hồi nhầm quyền crop dành cho hai seed hoặc quyền Val560 của doanemily còn phục vụ codec. Trên pool, nthkhanh chỉ nhận quyền xem tạm thời [năm nguồn xác nhận](../../artifacts/10_extension/v5/post_c3b/r05/external_route.json), kiểm từ cả hai phía bằng [biên nhận](ACCESS.jsonl).

## MedleyDB lúc 23:20 VN

Đã kiểm [ba đầu vào V36](../../artifacts/10_extension/v5/post_c3b/r05/medley_route.json) gồm 16 input, hai clean và A0 từ hai shard. Các nguồn và tệp khớp [manifest](../../artifacts/v36/medley/sample_manifest.json). Không đưa các bản phối vào gói xác nhận độc lập. [LEASE](LEASE.md) và [ACCESS](ACCESS.jsonl) tách riêng lượt chạy và quyền xem. Chưa có điểm của ứng viên trên MedleyDB.

## Đánh giá seed ngày 15/12, 00:45 VN

Đã đối chiếu [560 đầu ra PCM24 của 20261202](../../artifacts/10_extension/v5/post_c3b/r05/seedeval11/seeds_manifest.json) theo đúng thứ tự Val và 80 nguồn. Khớp SHA biên nhận huấn luyện, ứng viên gốc và giao thức. [Phiên CPU chấm điểm](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_1_package.json) được ràng buộc với manifest này. Hai quyền tạm của hoangan269 vẫn cần cho lượt huấn luyện 20261203 và chấm Val. Chưa chuyển điểm, âm thanh hay trọng số giữa hai tài khoản cho hai seed.

## Kiểm bổ sung MedleyDB ngày 15/12

Trong danh sách kernel SC203 của nthkhanh, phiên Medley duy nhất tìm được là medley-r1 của chính V37. Tìm theo SC203 trong dataset do tài khoản này sở hữu không trả thêm nguồn nào. Kiểm tên tệp mới trong thư mục dự án kể từ khi gửi Medley không thấy ba bản phối đầy đủ. [Danh sách còn thiếu](BLOCKED_FOR_BAO.md) giữ nguyên. Chỉ báo mô tả trên 16 đoạn thuộc hai bài khi có kết quả.

## C3d.6 và quyền truy cập ngày 15/12

Đã đối chiếu [bảng chi tiết](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec.csv) với 560 ID và 80 nguồn của Val. Mọi đầu ra PCM16 của A0 khớp từng mẫu. Sau khi lấy kết quả, tài khoản chủ thu hồi quyền Val560 của doanemily lúc 03:15 VN và giữ nguyên các quyền khác. Từ doanemily, yêu cầu đọc danh sách tệp trả HTTP 403. Hoangan269 vẫn có READER riêng cho T6.1. [Nhật ký truy cập](ACCESS.jsonl).

[Phiên CPU tính BCa](../../scripts/v37/codec_report.py) chỉ nhận bảng số, biên nhận gốc, mã và giao thức. Không gắn dữ liệu Kaggle hoặc mở Internet. Đã đối chiếu các SHA, ước lượng điểm và CI percentile trước khi báo [kết quả ghép cặp](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json).

## T6.3 ngày 15/12, 04:02 VN

Đã đối chiếu [kết quả V37](../../artifacts/10_extension/v5/post_c3b/r05/medley/result.json) với [danh sách V36](../../artifacts/v36/medley/sample_manifest.json), hai biên nhận A0 của V36 và SHA của ứng viên. Đủ tám biến thể mỗi bài. [Bản phân tích từng bài](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) tái lập bảng gộp trong sai số 10⁻⁶. Không lấy số của các mô hình Pilot V36 làm số của ứng viên clean V37. Không đủ ba bản phối còn lại để báo kết quả năm bài.

[Nhật ký](ACCESS.jsonl) ghi ba lần từ chối đọc riêng cho nguồn Medley sau thu hồi. Năm nguồn T6.2 vẫn giữ quyền đã cấp riêng trong thời gian xác nhận. Bản ghi điểm và embedding của lần đo duy nhất chỉ dùng để tổng hợp nội bộ. Git lưu kết quả gộp và mã băm.

## Đóng T6.2 ngày 15/12, 05:17 VN

Đã kiểm SHA của một lượt render, bốn cột đủ 420 ID và một lượt gộp. [Báo cáo gộp](../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json) khớp 60 nguồn và toàn bộ danh sách đầu ra. [Bảng quyết định](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) giữ SHA của từng biên nhận. Đã kiểm 24 dòng điểm, 75 dòng hiệu ghép và 30 dòng guard. Không có mẫu vocal ở cả hai hệ được kiểm guard.

Sau khi đối chiếu, chủ tài nguyên thu hồi năm quyền VIEWER cho nthkhanh. Tài khoản đọc bị từ chối HTTP 403 ở cả năm nguồn. Tính cùng ba quyền Medley thu trước đó, đã đóng toàn bộ tám quyền xem tạm trên nthkhanh. [Biên nhận](ACCESS.jsonl). Quyền crop và repval cho hoangan269 thuộc T6.1 và còn cần cho tới khi mỗi phần tương ứng kết thúc.

## T6.1 ngày 15/12, 05:38 VN

[Biên nhận 20261202](../../artifacts/10_extension/v5/post_c3b/r05/seed20261202/receipt.json) và [biên nhận 20261203](../../artifacts/10_extension/v5/post_c3b/r05/seed20261203/receipt.json) khớp danh sách train và Val, manifest crop, radar và hai ngưỡng deadzone. Đã kiểm SHA của từng gói với [bản kê](../../artifacts/10_extension/v5/post_c3b/r05/parallel_packages.json) và của từng stage2.py với biên nhận. Dòng 2321 gán seed là khác biệt duy nhất giữa 16 tệp của hai gói. Không có lượt huấn luyện radar mới.

[Quyền crop đã đóng](ACCESS.jsonl) lúc 05:37 VN, yêu cầu đọc của hoangan269 trả HTTP 403. [Gói đánh giá thứ hai](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_12_package.json) gắn đúng biên nhận train, Val và nguồn phụ trợ đã kiểm. Biên nhận gửi GPU khớp SHA trong [LEASE](LEASE.md). Quyền repval phục vụ lượt xuất và chấm còn lại.

## Kiểm chéo T10.1 và T10.3 trước khi đo

[Danh sách MAESTRO](../../artifacts/10_extension/v5/post_c3b/r05/external/maestro_manifest.json) có 110 cặp tác giả và tác phẩm phân biệt, 110 SHA bản thu khác nhau và 110 SHA đoạn sạch khác nhau. Cả 10 bản dài thuộc 60 bản xác nhận. C5 dùng 50 bản khác. Kiểm đủ 470 SHA đầu vào suy hao phân biệt giữa [T6.2](../../artifacts/10_extension/v5/post_c3b/r05/external/corruptions.json) và [C5](../../artifacts/10_extension/v5/post_c3b/r05/external/c5.json). Không cộng 10 bản dài vào số nguồn độc lập.

[Biên nhận đáp ứng phòng](../../artifacts/10_extension/v5/post_c3b/r05/external/ir_receipt.json) khớp SHA của gói sinh suy hao. Có 29 đường dẫn gốc khác nhau và 29 SHA Detmold phân biệt, trong đó 12 dùng cho T6.2 và 17 dành cho C5. Cách chia này tách đáp ứng phòng, cả hai nhóm vẫn cùng thư viện Detmold. Đã đối chiếu bốn SHA mã nguồn SonicMaster và [mã V37](../../scripts/v37/degrade.py) với gói đã gửi. C5 nhân 7 trước khi kẹp sau chuẩn hóa đỉnh, lọc high shelf −18 dB ở 6 kHz. Đối chiếu với [công thức gốc](../../learn/v37_04_sonicmaster_degradation.md), hệ số clipping gốc là 2, 3 hoặc 5 và mức giảm dải cao gốc là 6 đến 15 dB.

## T6.1 ngày 15/12, 06:15 VN

Bản kê 20261203 có SHA-256 `1ad05e68511578707169b3e9f591b5420178b77c84d5eb395821c300708602a0`, khớp [gói CPU](../../artifacts/10_extension/v5/post_c3b/r05/seed_evaluation_2_package.json). Đã đối chiếu mã, SHA biên nhận huấn luyện và SHA giao thức với gói render đã gửi. Cả hai lượt có cùng 560 ID thuộc 80 nguồn. Âm thanh và trọng số lặp vẫn ở Kaggle riêng tư. Trong 14 quyền đọc tạm, 13 đã thu và có biên nhận từ chối truy cập. Còn một quyền Val để chấm seed thứ hai.

## T6.1 ngày 15/12, 07:20 VN

[Điểm 20261203](../../artifacts/10_extension/v5/post_c3b/r05/seedeval2/receipt.json) khớp SHA bản kê GPU, ứng viên, giao thức và phiên bản bộ chấm. Biên nhận CPU có SHA-256 `e71719afbc1c217fa2c64bff4847ab89b25bbf514fa3f6f4660cae5890d37d4f`. Trước khi gộp, đã kiểm SHA cả tám tệp của hai seed lặp. Đã đối chiếu bản kê chuyển điểm `a3f4d5b4cad7d80175b0b4cbaf421c3df38dd709c946754bf684782a1dda5646` với [nhật ký](ACCESS.jsonl) và gói gửi trên tài khoản chính. Không chuyển audio hoặc checkpoint.

Quyền đọc Val cuối đã đóng. Danh sách quyền tạm không còn mục nào đang hoạt động. Mỗi thao tác thu hồi đều có kiểm chứng từ phía tài khoản đã từng được cấp quyền.

## T6.1 · Báo cáo ba seed

Kết quả [seedeval3-r2](../../artifacts/10_extension/v5/post_c3b/r05/seedeval3/result.json) có SHA-256 \`230ce726e82f774c9bddbfb42760a09cd9d05202d4642423e3822965dc45fd83\`. Khớp đầu vào gốc A1 và hai lần lặp. Đã kiểm 30 dòng điểm, 125 dòng hiệu ghép, 45 dòng guard và 25 dòng trung bình cùng độ lệch chuẩn mẫu. Không gộp số nguồn qua các lần lặp.

## T10.1 · C5

Đã xác minh một bộ 50 ID, cùng 50 nguồn và đầu ra. SHA-256 của [kết quả](../../artifacts/10_extension/v5/post_c3b/r05/c5/result.json) là \`c292e60382bb4b483e57f68ccdef4b3abc7fb39c433719b46fa3fba4e5290221\`, của [bảng ghép](../../artifacts/10_extension/v5/post_c3b/r05/c5/paired.json) là \`6f8a986b7316577cc04454007b8aa86395820231ad0572f4796a542089309300\`. Bản dựng khớp từng tệp trong gói đã gửi, giữ nguyên ứng viên. Ba bảng CSV có 16 dòng điểm, 48 hiệu và 16 dòng chẩn đoán. Không phát sinh quyền xem tạm mới.

## T10.3 · Mười bản đầy đủ

Tệp [từng bản](../../artifacts/10_extension/v5/post_c3b/r05/long/result.json) có SHA-256 \`210fcf7d616ed83f78aba95d1e6a0a2333359f756335cf3ea0fc81a1fc4d59bf\`, [tổng hợp](../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) có SHA-256 \`4b79290d78189cd2a8b709af995120d64cfd7156b5c34a2896a10476ffa4c090\`. Đủ 10 ID đăng ký, thời lượng, số cửa sổ, thời gian từng bước, hai phép đo tương quan và 32 hàng chẩn đoán mối nối. Đã đối chiếu mã gói, SHA ứng viên, giao thức và biên nhận kiểm thử.

## Rà soát cuối

Ngày 15/12, soát tên tệp mới trong phạm vi SC203 từ 04:02 tới 07:33 VN, không tìm thấy tệp nhạc hoặc gói lưu trữ khớp tên ba bản MedleyDB còn thiếu. Đã kiểm hai bài hiện có, giữ nguyên giới hạn của mẫu. Không nhận thêm tài liệu từ Antigravity. Sáu ghi chép T8 đã có nguồn và nêu giới hạn.

[Nhật ký truy cập](ACCESS.jsonl) ghi 14 lượt cấp quyền tạm, 14 lượt thu hồi và đủ bằng chứng bên đọc không còn quyền. Các bảng tổng hợp không chứa âm thanh, checkpoint riêng, phiếu người nghe hoặc khóa giải mã. Không phát hành ra ngoài hay mở PR.

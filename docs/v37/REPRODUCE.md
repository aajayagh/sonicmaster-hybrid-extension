# Đọc và kiểm lại V37

## Bằng chứng

- [Đối soát](RECONCILE.md) phân biệt số của nhóm và phân tích mới. [Báo cáo](REPORT_V37.md) dùng dấu hiệu arm trước trừ arm sau. [Cấu hình](CONFIG_CANDIDATE.md) ghi mã nguồn và SHA.
- Trong [r05](../../artifacts/10_extension/v5/post_c3b/r05), c3b và b6/summary.json là điểm lịch sử. baseline.json, r01_replay và b6/b6_paired.json là phân tích lại bằng 10.000 mẫu ghép theo nguồn. Mỗi phép lấy mẫu mang theo mọi biến thể thuộc nguồn. BCa tính trên hiệu. Giữ phương án jackknife của W2 cho đuôi FAD. Không đo FAD riêng từng clip.
- C3d.4 dùng [thư mục riêng trong r04](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls). control_summary.json chứa cả CI cho từng đối chứng và ánh xạ nguồn hoán vị. controls.csv có một hàng mỗi clip và đối chứng.
- [Kết quả kiểm tra mã](../../artifacts/10_extension/v5/post_c3b/r05/selfcheck.json) phân biệt kiểm tra mô phỏng, tổng hợp lại điểm gốc và đánh giá trên audio mới. Kết quả mô phỏng không được dùng để cho qua gate.
- Dữ liệu nghiên cứu ở Kaggle Private. Git chỉ có mã, chứng từ, tham số, ID và điểm. Mã băm của các script Kaggle đã gửi ở [LEASE](LEASE.md). Không đưa key, URL ký số hay audio vào Git.

## Đường chạy

Máy điều phối chỉ kiểm hash, biên nhận, trạng thái, đóng gói và nhập các tệp nhẹ. Tính toán, chấm, bootstrap và train đều trên Kaggle. Phiên bản công khai của Thảo Anh ở 4e46d77. Gói có code_base hoặc commit_base ghi phiên bản nền. Dùng thêm SHA của từng file trong build và SHA kernel ở LEASE để phân biệt code mới chưa commit tại thời điểm đóng gói.

| Phần | Mã điều phối, chạy trong ngữ cảnh riêng của SC203 | Kiểm tra |
|---|---|---|
| Dựng lại | inputs, assets, build_recovery, recover | Registry, split, toàn bộ checkpoint, scorer, 560 ID và 40 nguồn B6 |
| A1 | build_val, render, worker, export, summary | Hai cặp float và PCM16, đủ bốn parity trước khi cho phép PCM24 |
| EnvA0 và đối chứng | export, mix, summary, blind | Smoke, κ=0, cả hai đầu dải r, đường Pareto trong miền khớp |
| C3e | build_fold, fold, build_risk, risk | Hash 336 nguồn ngoài fold gồm 288 fit và 48 chọn nội bộ, 84 nguồn giữ lại cho mỗi lượt. Mô hình không dùng tag |
| T6 và C5 | external, ir_stage, degrade, source_audit, teacher, confirm | Manifest tách biệt, hash từng tệp, đúng một luồng đánh giá độc lập |
| Chẩn đoán | oracle, codec, long, listening_job | Giữ kết quả riêng. Không dùng oracle làm cấu hình suy luận |

Khi review, xem trạng thái job trước và không chạy lại kernel đã xong. Các gói đã tạo nhưng chưa gửi chỉ là mã đã chuẩn bị. Không có công cụ nào trong V37 tự mở C4. Bốn điều kiện cần được kiểm tra và ghi khóa riêng nếu đủ bằng chứng.

## Các gói tách render và chấm

Bản r2 của M1 ghi từng FLAC PCM24 và SHA trong bản kê riêng tư. Bốn lượt chấm được chia theo r, mỗi lượt phải có cùng 560 ID. Bản blind dùng lại A0 đã phát hành PCM16 qua blindref0-r1. Khi đã biết κ, blind0-r2 ghi M0 và chỉ ghi thêm EnvA0 nếu κ lớn hơn 0. Không chấm lại A0. Khi nhận kết quả, đối chiếu hash của bản kê, giao thức, phiên bản scorer, các ID cùng tệp điểm. Các tệp âm thanh ở Kaggle. [Kiểm tra tín hiệu tổng hợp](../../artifacts/10_extension/v5/post_c3b/r05/transferqa.json) · [Danh sách gói](../../artifacts/10_extension/v5/post_c3b/r05/parallel_packages.json).

Chi phí phải đọc từ biên nhận thực tế. Gói chuẩn bị trước không có nghĩa đã tiêu GPU. Biên nhận thời gian của mỗi nhánh có thể chồng lấn và không được cộng để suy ra thời gian chờ của người dùng. Không dùng sản phẩm của M3, blind hoặc O3 làm dữ liệu đầu vào cho quyết định A1 hoặc EnvA0.

Kiểm tra thứ tự ID và biên nhận bằng `python -m scripts.v37.roster` và `python -m unittest -v scripts.v37.test_roster`. Các lệnh này chỉ đọc metadata, không nạp mô hình. Kết quả kiểm trước không thay thế kiểm SHA và số mẫu của từng file trên Kaggle. Khi có điểm, `scripts.v37.select` kiểm lại điều kiện A1, EnvA0, SHA tệp điểm M1 và CI so cùng PQ trước khi ghi ứng viên nghiên cứu. Phép kiểm T9 trong `scripts.v37.readiness` không tạo file khóa hay đánh giá tập chính thức.

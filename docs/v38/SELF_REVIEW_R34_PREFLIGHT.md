# R34 · Kiểm lỗi nhận diện biên nhận trước khi cấp

**Cho phép cấp từng phiên dựng theo đúng thiết kế đã đẩy ở 53dc1f5.** Lúc 2026-12-17T06:39:24+07:00, [lần kiểm trước khi cấp](../../artifacts/10_extension/v5/post_c3b/r34/render_preflight.json) ghi nhận dừng ở máy điều phối. Danh mục lúc 2026-12-17T06:37:56+07:00 chưa có phiên R34. Đã kiểm SHA-256 của bản danh mục đã lưu là `245415f87a64ea2113e151d71c212eda615b0877a8f13710438ce58116ecc432`. Chưa gọi gửi phiên, chưa có ghi sổ, mã cấp, biên nhận hoặc kết quả của cả ba vai trò. Không tính đây là một phép đo hay một phiên Kaggle thất bại.

## Điều gì xảy ra nếu chỉ bỏ kiểm đường dẫn?

[Bản đăng ký](../../scripts/v38/round34.py) dùng lại biến ack ở dòng 307 trong lúc kiểm hai nhánh R32. Biến khi ra khỏi vòng lặp chỉ đến biên nhận của nhánh trước. Điều kiện dòng 313 dừng đúng lúc. Bỏ nó có thể khiến lệnh ghi sau khi gửi trỏ đến bằng chứng R32 đã có. Giữ nguyên cả hai kiểm trước và sau khi lấy khóa. [Bộ điều phối dựng](../../scripts/v38/dispatch34_render.py) so từng ký tự của hàm gửi với bản gốc sau khi đổi đúng hai chỗ dùng tên biến cho biên nhận R32. Chỉ cho phép ba vai trò dựng. Gộp vẫn gọi mã gốc khi đủ điều kiện ở [thiết kế](SELF_REVIEW_R34_DESIGN.md).

## Kiểm độc lập

[Ba kiểm thử](../../scripts/v38/test_dispatch34_render.py) dùng thư mục tạm, hai biên nhận R32 khác nhau và API giả. Mã gốc dừng trước khi ghi sổ và gọi gửi. Mã sửa ghi đúng vai trò, sổ và mã cấp phải có trước lệnh gửi, biên nhận có sau lệnh. Mỗi vai trò được gọi một lần. Đối chiếu từng byte mọi tệp tiền nhiệm. Kiểm riêng khi SHA R32 sai và khi đã có dấu vết cấp. Cả ba ca và năm kiểm thử hợp đồng đều đạt. Đã so lại gói từng vai trò với mã băm lưu trước khi sửa và xác minh đăng ký trên origin.

Giao thức SHA-256 `fa0c04be7723dae2b5c897591c343ee4a5c7c0cbc306f35541ab8408725e82a8`. Tệp gốc `168d65d602d1509ab804b8e528770bbe563e852b7e39075c17253ce7c347b1cf`. Tệp điều phối dựng `e021403c766b057bf44b6c2af1383be25d9b95108c3ed42187607ba6ec326334`. Hồ sơ ban đầu `ff106048b4fa14f6ea7b8921c9f2270de5c3a8e8fbd7e7f511674297fde67fd9`. Không có thay đổi về mã thực thi trên Kaggle, đầu vào, thứ tự xét, 207 đối chứng, ngưỡng hay chi phí. Việc qua kiểm này không xác nhận đã được cấp phiên. Xem [sổ](LEASE.md) và trạng thái thực tế trước mọi thao tác.

## Sau cấp ngày 17/12/2026

| Vai trò | Ghi sổ VN | Xác nhận VN | Phiên trong danh mục trước gửi | CPU đang dùng | Giờ GPU còn lại |
|---|---|---|---|---|---|
| lapped | 06:44:29 | 06:44:39 | 297 | 1 | 0.25511 |
| energy | 06:45:21 | 06:45:32 | 298 | 2 | 0.25511 |
| direct | 06:46:17 | 06:46:31 | 299 | 3 | 0.25511 |

Đã kiểm riêng từng phiên v1 của chủ chính, riêng tư, không GPU hay Internet. Cả ba RUNNING khi kiểm lúc 06:57–06:58 VN. Mỗi mã cấp khớp đúng một dòng sổ có cùng thời gian và SHA-256. Không có thay đổi worker sau đăng ký. Chỉ kiểm tiến độ và định danh trước khi có đủ đầu ra.

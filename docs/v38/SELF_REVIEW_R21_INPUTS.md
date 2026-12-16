# R21 · Kiểm lại khả năng chạy hai đối chứng trên cùng hạ tầng

**Có chứng cứ mới về một lần cấp phiên cùng chủ và cùng đầu vào.** [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r21/service_evidence.json) chỉ xác thực điều kiện vận hành. Không chứa điểm, không thay [đăng ký](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) hoặc [bản sửa đã khóa](../../artifacts/10_extension/v5/post_c3b/r21/repair_mean21.json).

## Điều gì khác lần trước?

Sau [đợt bị từ chối](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json), cùng chủ được cấp một phiên R26 v1 lúc 08:22:27 ngày 16/12. Đến 09:11 đã xác minh qua API cả nguồn của phiên này và của band21. Đều là các script CPU riêng tư, không internet, không TPU, không có dữ liệu cuộc thi hoặc mô hình gắn thêm. Tập một kho Val và sáu nguồn kernel giống nhau và trùng hai gói P đã khóa. SHA nguồn từ xa khớp mã đã gửi. Gói R26 dài 805.133 byte, lớn hơn cả hai gói chờ. Lần kiểm trước dựa trên screen06, vốn dùng tập đầu vào khác. Đến 08:55:23 R26 đã dựng đủ 560 đoạn với các nguồn này. Không dùng điểm riêng của R26 để quyết định.

Không suy ra quy tắc giới hạn của Kaggle, ngày làm mới GPU hoặc hạn mức CPU từ các số trên. Chỉ có bằng chứng dịch vụ đã cấp một phiên mới đúng cấu hình hạ tầng sau đợt giữ. Không bảo đảm phiên tiếp theo được cấp.

## Phạm vi đối soát

- Giữ nguyên tên, chủ, SHA, kiểm soát sai lệch, tập nguồn và luật chọn. Không thay thế đối chứng. Giữ bốn từ chối của mean21 r2 và ba của inverse21, không tính là phiên.
- [Bộ kiểm](../../scripts/v38/service21.py) đối chiếu bản ghi mới với Git, mã từ xa, quyền riêng tư, trạng thái và toàn bộ đầu vào. Trong cùng khóa điều phối, kiểm danh mục, trạng thái và metadata từng tên. Dùng quota mới kể cả phiên R26 đang chạy. Ghi ý định riêng và LEASE trước khi gửi.
- Đợt này chỉ có một ý định cho mỗi tên trống. Kiểm mean21 trước, chỉ xem xét inverse21 sau khi xác nhận mean21 đúng SHA đã được cấp, trạng thái RUNNING hoặc COMPLETE. Không gửi tiếp sau một 429 mới, không đổi chủ hoặc đổi tên. Thất bại quan sát không phải xác nhận tên đã trống. Xem [kiểm thử](../../scripts/v38/test_service21.py).
- Vẫn giữ mọi nhánh sau phụ thuộc P. R23 chưa được phép chạy. Chỉ balance21 có thể được xét theo giao thức sau khi đã kiểm đủ 183 đối chứng.

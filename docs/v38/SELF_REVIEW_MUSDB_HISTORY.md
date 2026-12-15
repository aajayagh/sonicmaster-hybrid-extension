# Có thể dùng MUSDB18-HQ làm nguồn hoàn toàn mới không?

**Có bằng chứng dùng trước đối với 40 bản phối.** [Kiểm mã nguồn](../../scripts/v38/musdb_history.py) và [biên nhận](musdb_history.json) chỉ dùng trường danh tính và phạm vi từ các bảng cũ. Không mở âm thanh, chạy mô hình hoặc chọn nguồn cho R3.

## Đối chiếu ở mức bản thu

1. [Danh mục SigSep](https://raw.githubusercontent.com/sigsep/website/9c258a903c5bebe54d21c376cd96042003c0fcba/content/datasets/assets/tracklist.csv) ở bản cố định trùng từng byte với tệp đã lưu từ nhánh mặc định. Trong 150 tên duy nhất có 46 mục MedleyDB. [Hồ sơ HQ](https://zenodo.org/records/3338373) cũng ghi 46 bản có nguồn gốc MedleyDB. Cùng số lượng chưa chứng minh cùng tệp.
2. Ở kho Bảo tại e90618ce04, đối chiếu 94 dòng lịch sử của EXT với trường tên chuẩn, nguồn và giấy phép. Hai ngoại lệ cách ghi tên đã được ánh xạ trong bảng cũ, đều thuộc DSD. Trong 94 dòng có 40 mục MedleyDB. Tập cặp ID và tên của cả 40 khớp đúng bảng đầu vào EXT, và khớp 120 hàng trong bảng đã đo của nhánh codec với ba hàng mỗi cặp. Chỉ đọc hai khóa của bảng đã đo. Không dùng điểm số, tên bộ tách hay chiều hiệu quả để quyết định loại.
3. Sáu tên MedleyDB nằm ngoài bảng này. Phép kiểm không bao phủ mọi lịch sử dùng trong hai kho, bí danh, bản phối khác, dữ liệu huấn luyện của mô hình có trước hoặc bản ghi trùng sau mã hóa. Không gán trạng thái chưa từng dùng cho sáu tên đó. Cũng không có cơ sở gọi cả 150 bản đã được đo.
4. Không có tên trùng ba cặp nghệ sĩ và bài đang thiếu ở [V37](../v37/BLOCKED_FOR_BAO.md) sau chuẩn hóa Unicode, chữ hoa, khoảng trắng và ký tự HTML. Không suy ra chúng vắng mặt ở mọi kho. Không thay bản phối, đoạn cắt hay thời điểm gốc bằng tệp có tên tương tự.

## Quyết định

Loại 40 bản đã có phép đo khỏi R3, kể cả khi lấy từ kho khác hoặc thay cửa sổ. Ghi nhận đây là bằng chứng lịch sử ở nhánh Bảo. Giữ nguyên giới hạn [kiểm nguồn](R3_SOURCE_AUDIT.md) về quyền từng bản và kiểm trùng. Không công bố danh tính theo hàng, không đưa nội dung kho riêng sang kho nhóm. SHA-256 của biên nhận tổng hợp là 55e92657c115c1072c5b34d5769eb00cc749a859a00a63755cbc0f180aae3ddb.

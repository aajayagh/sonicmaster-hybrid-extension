# Phản biện cách nhóm theo thông tin ghi công

**Không bổ sung phép chấm theo nghệ sĩ trên Val.** [Đối chiếu](credit_components.json) · [Chương trình](../../scripts/v38/credit_components.py) · [Nguồn](../../learn/v38_37_credit_links.md) · [Kiểm trước](SELF_REVIEW_CATALOG.md).

## Có thể bỏ sót liên kết qua tập học không?

Đã nối mã bản với từng tên chuẩn hóa và từng mã nghệ sĩ có chứng cứ trên cả 500 bản. Tên và mã là hai loại khóa khác nhau. Mỗi nhóm liên thông cho phép đi qua tên thứ hai của một mã hoặc bản nằm trong tập học. Kiểm thử nhân tạo bắt trường hợp ba bản khác tên ở Val được nối qua một bản học. Chỉ xuất số lượng, không xuất tên hoặc sơ đồ nhận dạng cá nhân.

Trong 78 bản Val có thông tin, mỗi nhóm liên thông có đúng một bản Val. Có 11 bản Val có mã nghệ sĩ, không có mã nào trong đó xuất hiện hai lần trên Val. Có 15 nhóm nối 15 bản Val với 25 bản học. Cả 15 bản Val này đã có cờ chung tên từ trước. Không phát hiện liên kết chỉ qua mã sang tập học trong phần đã biết. Còn thiếu tên ở hai bản Val và bốn bản học. Biên nhận không nhận dạng cùng người hoặc cùng bản thu.

## Đối chiếu riêng

Kiểm bằng cách duyệt các cặp nguồn độc lập với hàm tìm thành phần. Kết quả đối chiếu phải giữ nguyên cờ của [biên nhận danh mục](catalog_recheck.json). Một liên kết mới do phép bắc cầu có thể ghép hai nhóm vốn không trùng tên trực tiếp. Không thấy trường hợp đó trong Val. Chưa loại được cách viết tên khác hoặc mã thiếu.

Giữ nguyên mọi bản. Không đổi đơn vị bootstrap, không diễn giải kiểm này thành xác nhận ngoài nghệ sĩ. Tách theo nghệ sĩ cần khóa trước khi chia tập và trước khi học. Tên chung là dấu hiệu để kiểm xuất xứ của dữ liệu mới.

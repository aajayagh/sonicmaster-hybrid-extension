# Kiểm riêng hai bộ thu giọng hát cho R3

**Chưa khóa tập xác nhận.** Có dữ kiện về kênh trái phải và cách nhóm các bản phối. Chưa xác định quyền theo từng bản và tính độc lập với dữ liệu đã dùng. [Nguồn](../../learn/v38_54_stereo_takes.md) · [Biên nhận](voice_catalog.json) · [Mã kiểm](../../scripts/v38/voice_catalog.py) · [Phép kiểm khác](../../scripts/v38/test_voice_catalog.py).

## MULTIVOX có 154 bản thu độc lập không?

Có 154 hàng và 154 thư mục phân biệt, trong 10 phiên theo ngày và mã phiên. Các điều kiện C1–C4 có lần lượt 40, 38, 39, 37 hàng. Khi ghép theo ngày, phiên, điều kiện và thứ tự bài chỉ còn 147 khóa. Bảy khóa mỗi khóa gắn hai đường dẫn. Phải giữ nguyên cả đường dẫn. Bốn tên thư mục có phần PART1 không ghi trong ô tên bài.

Kiểm theo thư mục ZIP64 cho đủ 154 cặp tên ORTF. Bảy cặp C4 có hậu tố L2 và R2. Bỏ những tên này sẽ làm thiếu dữ liệu có hệ thống. Mỗi cặp có kích thước bằng nhau. Cả 308 khóa kích thước và CRC đều khác nhau. Điều này chưa cho biết thời lượng hòa âm chính xác, sự đồng bộ hai kênh hoặc mức trùng tín hiệu khi giải mã.

Tác giả mô tả 18 tác phẩm. Bảng có 25 chuỗi tên, gồm cả mảnh trích và biến thể. Có 104 hàng từ 30 giây theo thời lượng xấp xỉ, với 21 chuỗi tên. Đếm chéo theo điều kiện được 28, 26, 26 và 24 hàng. Không biến chuỗi tên thành định danh tác phẩm. Đối chiếu tiêu đề đã chuẩn hóa không có cờ khớp trong 420 bản học, 80 bản phát triển và 40 tên MedleyDB của EXT đã đo. Kiểm này thiếu danh tính người hát, các kho còn lại và phép so tín hiệu. Chưa đủ căn cứ xác nhận.

## LM-SSD có bao nhiêu bản phối?

348 mục WAV ứng với 72 mã lần thu. Chỉ 24 mã có đồng thời MixA, MixB, GL và GR. Thay nhãn MixA bằng MixB trên tên cho đúng toàn bộ 24 đường dẫn ghép cặp. Có 12 mã bài, mỗi mã hai lần thu có bản phối. Một phiên bản có xử lý, một phiên bản không xử lý trên cùng thành phần. Xem hai bản phối như hai nguồn sẽ làm sai cỡ mẫu.

72 đường pickup guitar có 24 khóa kích thước và CRC. Trong số này, 20 khóa xuất hiện ba lần, hai khóa năm lần và hai khóa một lần. Có 22 khóa gặp ở cả C0 và C1. Mỗi nhóm chỉ có một mã bài. Sự lặp là dấu hiệu cần điều tra nếu so sánh giữa điều kiện. Chưa khẳng định đồng nhất PCM. Không dùng mã bài hai chữ cái để kết luận trùng tên với lịch sử.

## Kiểm độc lập và giới hạn

Đã đối chiếu tiêu đề, người tạo, DOI bản phát hành, DOI cha và nhãn giấy phép của từng bản trên Zenodo với DataCite. Mỗi kho chỉ lưu phần cuối thư mục, đối chiếu bốn dải HTTP 206 có SHA riêng. Lần đọc đầu của LM-SSD báo lỗi do địa chỉ ZIP64 dùng vị trí tuyệt đối. Lần sau giữ nguyên tọa độ của kho, từ chối đọc trước điểm bắt đầu thư mục. Đã kiểm bằng bộ đọc ZIP và một cách khác đọc trực tiếp tên, CRC và kích thước từ từng tiêu đề. Năm kiểm thử gồm ghép sai cặp, thiếu bên trái, thiếu bản phối, trùng đường dẫn và sai phạm vi. Kiểm SHA của danh mục và dải đã lưu, chưa kiểm checksum toàn bộ kho.

Không mở tệp nhạc, video hoặc lời. Không đưa thông tin cá nhân trong metadata vào gói bài. Hai bộ đều hẹp về nhóm nghệ sĩ, phần thu hoặc bài. Không dùng để huấn luyện hay làm tập xác nhận đã duyệt. Muốn nghiên cứu riêng về hai cách phối, việc chia nhóm ít nhất phải giữ chung các phiên bản của cùng bài, xem xét lần diễn và nguồn nhạc cụ trùng, kiểm quyền, chốt giao thức trước khi sinh và kiểm cả âm thanh. Giữ cả hai tập khóa đóng.

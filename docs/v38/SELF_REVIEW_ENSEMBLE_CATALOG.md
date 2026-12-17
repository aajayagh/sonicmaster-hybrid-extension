# R3 · Phản biện về đơn vị xác nhận trong JazzSAMBA

**Chưa chọn tập xác nhận.** Trong 76 bài có hai nhạc công tham gia tất cả các bài. Việc tách bài có thể kiểm chuyển sang tác phẩm khác trong cùng nhóm người chơi. Bằng chứng này chưa cho phép suy rộng sang các ban nhạc độc lập.

[Mã kiểm](../../scripts/v38/ensemble_catalog.py) · [Biên nhận](ensemble_catalog.json) · [Nguồn và SHA-256](source_checks.csv)

## Có bao nhiêu đơn vị?

[Zenodo, bản 24626406](https://zenodo.org/records/24626406) và [DataCite](https://api.datacite.org/dois/10.5281/zenodo.24626406) khớp định danh bản phát hành, bản cha, tiêu đề, tên tác giả theo thứ tự, năm và nhãn quyền. Kiểm đúng dung lượng và MD5 công bố của [gói danh mục](https://zenodo.org/api/records/24626406/files/JazzSAMBA-catalog.zip/content). Trước khi đọc, đối chiếu năm tên tệp với mô tả và giới hạn kích thước. Ghi SHA-256 của gói và từng thành viên. Không mở kho chứa bản thu, bản tách, đường dẫn video hay các tệp chia tập.

Bảng songs có 76 mã riêng, 76 tên sau chuẩn hóa và 76 tên thư mục. README quy định mỗi mã thuộc một trong hai cách thu. Có 50 bài thu riêng từng nhạc cụ và 26 bài thu cùng nhóm. Hai phiên bản của bài thu riêng dùng chung chú giải nhịp. Với thu đồng thời, hai lượt diễn có thể khác cấu trúc. Không nhân đôi số nguồn theo số thư mục. Chưa xác định có đủ hai lượt và bản phối stereo cho từng bài.

Ghép trường playing.musician_ids với musicians.csv dùng đủ tám mã, sáu đội hình. Đếm giao của từng cặp mã bài không thứ tự bằng tập nhạc công.

| Nhạc công chung | 2 | 3 | 4 | 5 | Tổng |
|---|---:|---:|---:|---:|---:|
| Cặp bài | 96 | 1.021 | 1.055 | 678 | 2.850 |

Hai mã xuất hiện trong giao của toàn bộ 76 tập. Các cặp dùng lại một số bài, nên 2.850 là số phép đối chiếu và không dùng làm cỡ mẫu thống kê. Cả 420 tên train và 80 tên Val chưa có khớp chính xác theo quy tắc chuẩn hóa đã dùng cho AlbumDB. Phép kiểm này không phát hiện tên khác của cùng tác phẩm, bản chuyển soạn, nội dung âm thanh lặp hoặc mọi nguồn từng được chạm.

## Căn cứ sử dụng bao trùm những gì?

Tệp LICENSE trong gói nêu phạm vi bản ghi, MIDI gốc và chú giải với nhãn CC BY-NC-SA 4.0. README loại tổng phổ của bên thứ ba và bản thu thương mại khỏi gói. Có 74 hàng ghi thông tin ở cột copyright khác NA, gồm cả 50 hàng thu riêng và 24 hàng thu đồng thời. Hai hàng còn lại ghi NA. Không suy tình trạng pháp lý từ giá trị NA, năm nhạc phẩm hay sự hiện diện của một thông báo. [Văn bản CC, mục 1 về Licensed Rights, mục 2–3 và mục 5](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en) giới hạn phạm vi ở quyền bên cấp có thể cấp. Chưa đối chiếu đủ quyền tác phẩm, bản phối và việc xử lý trên nền tảng dự kiến. Không kết luận có vi phạm. Không dùng nhãn chung để thông qua từng bài.

## Còn nguồn nào đáng xem?

- [ChoraleWind](https://zenodo.org/records/21217248) mô tả âm thanh tổng hợp. Các cách phối nhạc cụ của cùng bản không cung cấp các buổi thu độc lập.
- [Saraga](https://zenodo.org/records/4301737) nhóm theo buổi diễn. Cần xác định cấp buổi, thành phần và định dạng kênh từ metadata trước khi tính cỡ mẫu.
- [Arab-Andalusian](https://zenodo.org/records/1291776) ghi cả mono và stereo. [DataCite](https://api.datacite.org/dois/10.5281/zenodo.1291776) khác cách viết hoa tiêu đề và thiếu trường phiên bản 1.0 của Zenodo. Đã lưu hai trường riêng. Ưu tiên [metadata tách riêng](https://zenodo.org/records/1299215) để đối chiếu mã buổi và nhóm biểu diễn. Không lấy thư mục âm thanh.

Các đối chiếu trên chỉ phục vụ thiết kế kiểm nguồn. Không sinh suy hao, chấm điểm, đặt tên ứng viên hay đăng ký R3.

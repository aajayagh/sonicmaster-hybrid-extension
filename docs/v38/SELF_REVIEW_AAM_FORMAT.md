# Rà thông tin định dạng AAM trước khi cân nhắc xác nhận stereo

**Chưa đủ bằng chứng dùng AAM làm nguồn xác nhận stereo.** Đã kiểm riêng danh mục và bốn trường định dạng của sáu vị trí cố định. Không dùng danh sách này làm cohort, không lấy khung âm thanh hoặc điểm phục hồi.

## Phạm vi và bằng chứng

- [Bản phát hành](https://zenodo.org/records/5794629) có ba ZIP bản phối. [Mã kiểm](../../scripts/v38/aam_directory.py) đọc từ cuối kho, đối chiếu các mốc EOCD, locator, số thứ tự và độ dài thư mục ZIP64. Chuỗi yêu cầu từng phần được xác minh bằng HTTP 206 và đúng Content-Range. Tệp info.zip có MD5 khớp hồ sơ, chỉ đọc nội dung ba tệp cấu hình văn bản và danh mục nhạc cụ.
- [Biên nhận thư mục](aam_directory.json) SHA-256 5bf193a48d259c42a675a999d8b24a3aca2ba9e891c5e7a342400e022e429e93. Có 3.000 mục FLAC lưu nguyên dạng, mỗi kho đúng 1.000. Không thấy cặp trùng cả độ dài tệp lẫn CRC. Đây là phép kiểm yếu, không thể chứng minh khác nguồn nhạc hoặc so với dữ liệu đã sử dụng. Không xác thực MD5 cả ba ZIP do không tải các bản phối.
- [Đọc trường định dạng](../../scripts/v38/aam_format.py) lấy đúng header cục bộ 30 byte, sau đó 26 byte đầu FLAC ở mục đầu và cuối mỗi ZIP theo thứ tự byte. Dừng trước dấu kiểm của PCM trong STREAMINFO. Không giải mã nhạc. Sáu header đều khai báo một kênh, 44.100 Hz, 24 bit. [Biên nhận](aam_format.json) SHA-256 74f3c75c871497a46fc564268a7d810dfce63569fcd2f9b2fea57977554f3ccf. Bốn kiểm thử qua, có kiểm từ chối HTTP 200 trước khi đọc nội dung của yêu cầu vùng.
- Không ngoại suy cho 2.994 tệp còn lại. Vị trí đầu và cuối không phải mẫu ngẫu nhiên. Không đủ điều kiện đánh giá stereo cho sáu trường hợp, không gán sai số kênh hiệu bằng không hoặc chỉnh cổng. [Cơ sở](../../learn/v38_27_stereo_sources.md). Một bộ mono có thể phù hợp với phép bổ sung hạn chế nếu được đăng ký riêng.

## ccMixter

[§V.D của bài gốc](https://www.loria.fr/~aliutkus/kam/KAM.pdf) báo 50 bản stereo. Lần kiểm HTTPS nguồn lưu trữ chính gặp lỗi TLS, địa chỉ cùng tên ở máy chủ bài viết trả 404. Không hạ kiểm tra chứng chỉ hoặc dùng các tệp bên thứ ba chưa xác minh. Tại e90618ce04 ở nhánh Bảo, docs/v35/sonic_val/artist_credits.csv có hai dòng ghi công ccMixter trên tập phát triển. Đây là dấu hiệu cần tra trùng, không đủ xác nhận hai bản ghi cụ thể bị trùng. Không chọn nguồn theo tên kho hoặc coi giấy phép của mã triển khai là giấy phép bản phối.

## Quyết định

Giữ FMA ở mức nguồn cần kiểm tiếp và không thay phương án xác nhận bằng AAM hoặc ccMixter từ các thông tin trên. Không mở Official Test hay Locked Confirm. Không dùng nguồn ngoài để học.

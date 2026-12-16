# Phân biệt nhãn định dạng và nội dung stereo

- [Internet Archive, Musopen Collection as FLAC, 2012, mô tả và danh mục](https://archive.org/metadata/MusopenCollectionAsFlac) có mô tả 32 bit và đánh dấu Public Domain Mark ở cấp bộ. Danh mục có mã băm tệp đóng gói. Phải kiểm khai báo trong từng tiêu đề trước khi lập kế hoạch xử lý.
- [RFC 9639, 2024, §8.2, Bảng 3 và Phụ lục C](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.2) mô tả khối STREAMINFO bắt buộc. MD5 ở đây thuộc dữ liệu chưa mã hóa theo khai báo của trình ghi. Trường toàn số 0 là chưa biết. Chưa giải mã thì không xác minh được giá trị thật.
- [Creative Commons, Public Domain Mark 1.0, Other Information, kiểm 2026](https://creativecommons.org/publicdomain/mark/1.0/) mô tả giới hạn áp dụng. Định dạng, sự tồn tại của một bản lưu hay nhãn cấp kho không kiểm chứng xuất xứ hoặc quyền liên quan từng bản.

[Phản biện](../docs/v38/SELF_REVIEW_MUSOPEN_HEADERS.md) ghi riêng số kênh khai báo, tình trạng xác minh nội dung và lịch sử lặp bản. Không dùng trường số kênh để kết luận về năng lượng kênh bên.

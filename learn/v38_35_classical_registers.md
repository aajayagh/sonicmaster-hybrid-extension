# Giới hạn khi dùng các kho nhạc cổ điển cho phép xác nhận stereo

Chỉ đọc tài liệu và metadata ngày 16/12/2026. Không tải WAV, FLAC, MIDI, nhãn hay tệp nén nhạc. [Kiểm chứng số](../docs/v38/SELF_REVIEW_R3_CLASSICAL.md).

- [URMP, University of Rochester, tài liệu tháng 2/2018, mục Audio](https://labsites.rochester.edu/air/projects/URMP/URMP_doc.pdf) ghi âm mono 48 kHz, 24 bit và cộng trực tiếp các phần nhạc cụ. Tài liệu này mô tả định dạng tệp cụ thể hơn mô tả chung về thu nhiều nhạc cụ. Không dùng nhân đôi kênh để kiểm phục hồi stereo.
- [MusicNet, Thickstun và cộng sự, hồ sơ Zenodo 2016, Files](https://zenodo.org/records/5120004) có metadata riêng, không cần mở nhạc. [Bài ICLR 2017, phần mô tả corpus](https://arxiv.org/abs/1611.09827) nêu nhiều nguồn ghi âm gồm Musopen. [Trình đọc tác giả](https://github.com/jthickstun/pytorch_musicnet/blob/master/musicnet.py) ghi dữ liệu WAV thành tệp phẳng và đọc cửa sổ như dãy một chiều trong process_data và getitem. Chưa xác minh số kênh tệp gốc qua đó.
- [Danh mục bản FLAC của dự án Musopen, chương trình kết thúc năm 2012](https://archive.org/details/MusopenCollectionAsFlac) gắn Public Domain Mark cho bộ sưu tập. [Creative Commons, PDM 1.0, Other Information, kiểm 2026](https://creativecommons.org/publicdomain/mark/1.0/) nêu giới hạn theo phạm vi áp dụng và các quyền liên quan. Giữ nguyên trường ghi nhận ở cấp bộ. Chưa dùng nó để cấp quyền theo bản.
- [Bittner và cộng sự, MedleyDB 2.0, hồ sơ âm thanh 2016](https://zenodo.org/records/1715175) tách bản phát hành mới khỏi phần gốc. Metadata của hồ sơ ghi truy cập hạn chế. Không suy ra quyền với nhạc từ giấy phép của chương trình đọc dữ liệu.

Tên nguồn là chỉ báo cần kiểm. Có thể cùng bản ở hai kho dù tên khác do chuẩn hóa, chuyển mã hoặc thay nhãn. Cũng có thể cùng người biểu diễn nhưng hai bản khác nhau. Cần xác minh người biểu diễn, quyền xử lý và hai kênh thực trước khi lập kế hoạch lấy mẫu. Không coi kiểm nhiều tệp từ một đợt thu như kiểm nhiều nguồn độc lập.

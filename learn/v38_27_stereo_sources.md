# Tên kho multitrack chưa xác định số kênh của bản phối

- [Ostermann, Vatolkin và Ebeling, EURASIP Journal on Audio, Speech, and Music Processing, 2023, §§3–4 và kết luận](https://doi.org/10.1186/s13636-023-00278-7) mô tả AAM dùng nhạc tạo theo quy tắc và mẫu nhạc cụ, 44,1 kHz, FLAC. Phần kết luận còn coi việc bổ sung giọng hát là hướng tương lai. Không suy từ mô tả này ra số kênh thực trong các bản phối.
- [AAM v1.1.0, hồ sơ Zenodo 2022](https://zenodo.org/records/5794629) phân biệt bản phối, các kênh nhạc cụ riêng, tệp MIDI và chú thích. Trường giấy phép của bản phát hành là CC BY 4.0. Công cụ sinh, bản phối kết quả và các thư viện tạo mẫu là các đối tượng riêng cần kiểm khi muốn dùng.
- [RFC 9639, 2024, §§8.1–8.2](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.2) cho phép đọc tần số lấy mẫu, số kênh, độ sâu bit và số mẫu từ STREAMINFO trước các khung tín hiệu. Số kênh và độ sâu bit được ghi theo giá trị trừ một. Kiểm lại bằng [header dựng](../scripts/v38/test_aam_format.py).
- [Liutkus và cộng sự, IEEE Transactions on Signal Processing, 2014, §V.D](https://doi.org/10.1109/TSP.2014.2332434) dùng 50 bản stereo từ ccMixter cho tách giọng. [Trang đi kèm](https://www.loria.fr/~aliutkus/kam/) liệt kê một liên kết tải bộ dữ liệu và liên kết riêng cho mã MATLAB. Dòng AGPL ở đây đi với phần mềm, chưa xác định quyền từng bài.

## Hệ quả cho SC203

[Sáu bản ghi định dạng](../docs/v38/aam_format.json) cho thấy không thể suy rằng các tệp mix AAM đều là stereo từ việc mỗi bài có nhiều nhạc cụ. Không dùng tín hiệu mono nhân đôi để đánh giá khả năng phục hồi kênh hiệu. Một số liệu hai kênh cũng chưa đủ, vì hai kênh vẫn có thể trùng nhau. Việc kiểm đó cần giao thức và dữ liệu hợp lệ.

Với ccMixter, danh mục trước đây của SC203 có tên này ở hai bản Jamendo trên tập phát triển. Chưa chứng minh các bản ấy thuộc bộ 50 bài, nhưng cần đối sánh cả bản phối và stem. Không suy rộng giấy phép phần mềm cho âm thanh. Không mở âm thanh hay chọn tập xác nhận.

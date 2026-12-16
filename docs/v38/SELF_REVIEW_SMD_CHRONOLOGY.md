# SMD và MAESTRO theo năm và tác giả

**Chưa có nguồn đủ điều kiện R3.** Đối chiếu riêng dựa trên thông tin thư mục. Không mở tệp WAV, MIDI, nhãn điểm hay hai tập khóa. [Kết quả](smd_chronology.json) · [Mã](../../scripts/v38/smd_chronology.py) · [Kiểm thử](../../scripts/v38/test_smd_chronology.py) · [Quy tắc theo tác phẩm trước đó](SELF_REVIEW_SMD_REPERTOIRE.md).

## Phép kiểm này thêm được gì?

So tất cả 50 tên SMD với 110 dòng MAESTRO đã dùng, kể cả 45 dòng thiếu mã tác phẩm theo bộ đọc cũ. Đọc năm từ trường ngày của tên SMD và trường year của MAESTRO. Đã kiểm năm MAESTRO trùng thành phần đầu của đường dẫn trong cùng danh mục. Đây là hai trường chung xuất xứ. So họ trong từng phần ghi công cách nhau bởi dấu gạch chéo, chuẩn hóa như lượt trước. Một cặp chỉ tính một lần.

| Điều kiện | r05 | C5 | Hợp |
|---|---:|---:|---:|
| Mọi cặp | 3.000 | 2.500 | 5.500 |
| Cùng năm | 337 | 219 | 556 |
| Cùng năm và có họ chung | 11 | 8 | 19 |
| Cùng họ và mã tác phẩm theo quy tắc cũ | 14 | 5 | 19 |
| Đạt cả hai quy tắc | 0 | 0 | 0 |
| Đạt ít nhất một quy tắc | 25 | 13 | 38 |

Hai tập 19 cặp rời nhau. Hợp có 27 tên SMD và 15 dòng lịch sử. Trong 19 cặp cùng năm và họ, 15 cặp có số khác nhau trong cùng hệ đánh số, một cặp dùng hai hệ khác nhau và ba cặp thiếu mã ở đầu lịch sử. Cả ba cặp cuối đều liên quan đến cùng một mục có hai người được ghi công. Cách ghép chỉ theo tên cuối của một người có thể bỏ qua một phần ghi công.

## Kiểm lại từ đâu?

Đọc trực tiếp tên ở mục lục ZIP đã lưu và cột năm của CSV MAESTRO. Tích số lượng theo họ và năm cho Beethoven năm 2008 là 1×1, Bach năm 2009 là 6×1, Bach năm 2011 là 2×2, Mozart năm 2011 là 2×1, Rachmaninoff năm 2011 là 3×2. Tổng 19. Các nguồn năm khác nhau cho số cặp trùng năm là 1×19 + 21×12 + 13×0 + 15×19 = 556. Mã chính dùng tên từ trang tác giả đã đối chiếu với ZIP và hai cách nối trường. Kết quả bám vào cùng các bản kê, chưa phải xác nhận riêng về phiên thu.

## Giới hạn của năm ghi trong danh mục

[Tài liệu SMD năm 2011](https://www.audiolabs-erlangen.de/resources/MIR/SMD/midi) mô tả sinh viên thu tại phòng của Hochschule für Musik Saar. [Bản v2.1](https://zenodo.org/records/24585449) mô tả các tệp xuất từ cùng dự án. [MAESTRO](https://magenta.tensorflow.org/datasets/maestro) lấy dữ liệu từ International Piano-e-Competition. Địa điểm mô tả cho một bộ không xác minh lịch sử của từng tệp. Sự trùng tên tác phẩm không chứng minh trùng bản diễn. Sự khác nhau về năm không thể loại trừ nhãn sai, thay đổi cách phát hành hoặc bản sao. Không dùng 38 cặp để loại hay chọn nguồn. Cần xác minh quyền, trùng với cả lịch sử ngoài MAESTRO, sự phụ thuộc theo người chơi và nhận dạng bản ghi trước khi đăng ký một lần xác nhận.

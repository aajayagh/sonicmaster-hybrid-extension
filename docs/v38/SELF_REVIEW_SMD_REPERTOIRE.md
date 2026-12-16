# Đối chiếu tác phẩm SMD với lịch sử MAESTRO

**Chưa xác minh được nguồn R3 độc lập.** Lượt tự phản biện riêng chỉ kiểm văn bản, không mở nhạc hay điểm. [Kết quả](smd_repertoire.json) · [Mã đối chiếu](../../scripts/v38/smd_repertoire.py) · [Kiểm thử](../../scripts/v38/test_smd_repertoire.py) · [Nguồn và đơn vị](../../learn/v38_47_piano_repertoire.md).

## Có thể dùng số tên tệp làm số bản độc lập không?

[Danh mục](smd_directory.json) có 50 tên, tám mã người chơi và 13 cặp người chơi với ngày. Sau khi bỏ phần ngày, mã người và hậu tố gạch ngang kèm hai chữ số của tiêu đề, còn 30 cặp tác giả với tên rút gọn. Ghép bằng họ tác giả và một mã mục lục hoặc cụm chữ cho 28 nhóm, trong đó hai nhóm có nhiều mã người. Cả hai quy tắc có thể gộp các chương hoặc bài khác nhau. Không coi 28, 30 hoặc 50 là số lần diễn độc lập.

## So với những mục đã dùng có bỏ sót hoặc đếm lặp không?

Đã kiểm từng hàng của danh mục cũ với bản CSV MAESTRO đúng SHA, khóa nguồn, tên tệp và nhãn train. Không dùng nhãn train để xóa lịch sử đánh giá. Hai cột tên có thể trùng giữa các phần nên hàng gộp lấy hợp các tên. Mỗi cặp chỉ gắn với một mục lịch sử.

| Lịch sử | Số mục | Có mã đọc được | Tên SMD gắn cờ | Mục cũ gắn cờ | Cặp |
|---|---:|---:|---:|---:|---:|
| r05 | 60 | 41 | 12 | 5 | 14 |
| C5 | 50 | 24 | 3 | 3 | 5 |
| Hợp | 110 | 65 | 13 | 8 | 19 |

Đối soát riêng bằng tích tần số hai phía cho Beethoven Op. 31, Brahms Op. 5, Chopin Op. 10, Chopin Op. 28 và Liszt La Leggierezza lần lượt cho 3×1, 1×1, 2×4, 6×1 và 1×1. Tổng 19 cặp, không có cặp nào cùng năm theo nhãn. Cách đếm thứ hai dùng chung bộ đọc tiêu đề, nên chỉ kiểm được số cặp.

## Phản ví dụ nào ngăn kết luận?

Hai tiểu phẩm cùng số opus có thể khác nhạc. Một lần biểu diễn có thể được phát hành dưới tên khác. Có 45 mục lịch sử không trích được mã, có thể còn nhiều tên viết khác chưa xử lý. Năm ghi trong tên tệp và năm ở danh mục khác nguồn cũng cần truy nguyên. Chưa kiểm trùng với toàn bộ lịch sử, nội dung âm thanh, quyền từng bản hay sự phụ thuộc theo phiên thu. Không xác nhận 13 tên bị trùng và không cấp phép dùng 37 tên còn lại. Chưa khóa danh sách hoặc sinh dữ liệu.

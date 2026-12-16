# R3 · Kiểm nhãn CC0 ở cấp bản và cấp kho

**Chưa xác minh quyền cho một tập xác nhận.** [Biên nhận](fma_cc0_pages.json) đối chiếu [ba trang đã lưu](source_checks.csv), [bảng metadata](fma_catalog.json), [danh mục checksum](fma_checksums.json) và [ghi công các bản đã dùng](catalog_recheck.json). [Mã đọc](../../scripts/v38/fma_cc0_pages.py) không có bước truy cập tệp nghe. [Năm ca kiểm](../../scripts/v38/test_fma_cc0_pages.py) dùng HTML giả định và cố tình thay đổi trường.

## Phạm vi kiểm được

Trong 1.018 mã có nhãn CC0 từ 206 mã nghệ sĩ, 1.016 có đường dẫn bài. Sắp xếp các mục có đường dẫn theo mã số tăng dần rồi lấy vị trí 0, n div 2 và n−1. Đây là ba trường hợp kiểm tính khả thi, không dùng để ước lượng tỷ lệ giấy phép hợp lệ hay tạo danh sách nhạc. Cả ba trang có hai trường mô tả trùng nhau, cùng ID với bảng, tên bài và nghệ sĩ khớp trong thẻ hiển thị và dữ liệu có cấu trúc. Hai liên kết giấy phép trong cùng một trang không phải hai xác nhận độc lập.

| Mã | Tên album so với bảng cũ | Liên kết ghi công so với đường dẫn nghệ sĩ | Nguồn đã lưu ngày 17/12/2026 |
|---|---|---|---|
| 20086 | Khác | Khớp | [FMA](https://freemusicarchive.org/music/Alice_Lloyd/Antique_Phonograph_Music_Program_03231999/Young_Men_Lodgers) |
| 115684 | Khác | Khớp | [FMA](https://freemusicarchive.org/music/ZAIRE/zaire/ENSAYO_DE_LO_POR_VENIR) |
| 155277 | Khớp | Thêm /contact | [FMA](https://freemusicarchive.org/music/Demoiselle_Dner/Dog_Wave/Demoiselle_Dner_-_Dog_Wave_-_03_Fetch_for_your_Life) |

Đã kiểm đường dẫn sau khi chuyển HTTP sang HTTPS và bỏ dấu gạch chéo cuối. Trường đường dẫn nghệ sĩ trong mô tả khớp cả ba. Giữ sai khác ở thẻ ghi công và tên album. Chưa xác định nguyên nhân hay phiên bản âm thanh.

## Có trùng với các bản đã dùng không?

Phạm vi dưới đây chỉ gồm CC0, nhỏ hơn [phân tích hai nhãn](SELF_REVIEW_FMA_DIRECTORY.md). Dùng bảng checksum của nhà phát hành, đối chiếu với cả những mã ngoài CC0 trong cùng kho. Đối chiếu chữ với 500 bản phát triển, trong đó 494 có ghi công. Không coi khớp tên là khớp bản thu.

| Kho | Mã CC0 | Mã nghệ sĩ | Thiếu URL | SHA-1 lặp trong kho | Cùng tên nghệ sĩ | Cùng tên bài |
|---|---:|---:|---:|---:|---:|---:|
| small | 54 | 4 | 0 | 0 | 0 | 0 |
| medium | 107 | 18 | 0 | 0 | 0 | 0 |
| large | 1.014 | 205 | 2 | 0 | 0 | 3 |

Không cộng các kho lồng nhau. Chưa kiểm lịch sử của mọi nguồn đã dùng, bí danh, âm thanh trùng sau mã hóa hoặc nội dung thật sự của bản phân phối. Cần đối chiếu căn cứ cấp quyền, phiên bản tệp, quyền sử dụng trên hạ tầng, nguồn phát hành và phạm vi tác phẩm cho mọi mục định dùng. Vẫn thiếu sáu tên nghệ sĩ nội bộ. Giữ R3 đóng và không suy rộng ba trang ra tập còn lại.

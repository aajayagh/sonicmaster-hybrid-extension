# R3 · Chỉ mục ngăn trùng nguồn

**Đã đối chiếu 500 ID đang dùng trong nghiên cứu. Chưa có cohort mới và chưa mở bản ghi ngoài.** [Biên nhận](credit_audit.json), [mã kiểm](../../scripts/v38/reference_credits.py), [nguồn về so khớp](../../learn/v38_13_overlap.md).

## Tập được phép

Đầu vào là danh sách 420 + 80 từ clean_splits.json. Bản kê 3.500 hàng đã khớp SHA từ clean_targets.json và tất cả có split chính thức là val. Chỉ đọc mã nguồn và tiêu đề. Không đọc nội dung hai tập bị khóa, không thay thành viên hoặc điểm trong những vòng phát triển đã đo.

Đối chiếu mã và tên bài trước. Tận dụng hồ sơ ghi công có bằng chứng của dự án tại e90618ce04 và [bản MTG-Jamendo](https://github.com/MTG/mtg-jamendo-dataset/blob/cafd8e20c265ed84f1e61f1c875327971f43a62f/data/raw.meta.tsv). Với các bài còn thiếu, đọc thông tin công khai trên trang của đúng track Jamendo. Chỉ nhận khi URL chính thức có đúng ID và tiêu đề trang khớp đầy đủ tên bài sau chuẩn hóa Unicode và khoảng trắng. Một trường hợp có khoảng trắng đầu tiêu đề được kiểm lại bằng quy tắc này. Giữ nguyên biên nhận lần đầu. Một ID có hai tên ghi công nhưng cùng mã nghệ sĩ, vì vậy giữ cả hai tên để chặn trùng.

## Tra cứu ban đầu

| Tập | Bản thu | Có tên ghi công | Có mã nghệ sĩ | Còn thiếu tên |
|---|---:|---:|---:|---:|
| Train | 420 | 413 | 45 | 7 |
| Val | 80 | 77 | 10 | 3 |

Có 15 chuỗi tên ghi công trùng giữa hai nhóm, ứng với 15 nguồn Val. Mã nghệ sĩ đã biết không giao, nhưng độ phủ mã quá thấp để kết luận khác người. Tên giống nhau có thể là tên sân khấu trùng, cách ghi khác nhau có thể cùng một người. Không được gọi đây là 15 bản thu trùng, cũng không tuyên bố có tập tách nghệ sĩ. Không loại hoặc tính lại điểm của bất kỳ bản nào. Các nguồn chưa biết tên được đánh dấu còn thiếu. Không công khai danh mục nghệ sĩ làm dữ liệu mới trong Git.

## Kiểm bổ sung

[Biên nhận kiểm bổ sung](catalog_recheck.json) ràng buộc SHA tệp ban đầu. [Chương trình kiểm](../../scripts/v38/catalog_recheck.py) đối chiếu danh mục và biên nhận cục bộ, giữ mười HTTP 404 ban đầu.

- Tra 18 tệp ngày lân cận trong [metadata gốc JamendoMaxCaps](https://huggingface.co/datasets/amaai-lab/JamendoMaxCaps/blob/13090d785d071dcd617636deaa4a9775936ac995/README.md). Dùng khoảng mã bản thu để giới hạn tra cứu. Không sử dụng caption, trường điền bằng mô hình hay tệp âm thanh. Đã kiểm ID, URL track, tên và thời lượng gốc. Có 17 hàng thuộc 5 bản, trong đó 2 bản trước đây chưa có tên. Cùng mã lặp nhiều lần chỉ được tính một lần. Một tên ghi khác được kiểm bằng ID và trang nghệ sĩ hiện tại. Giữ cả hai cách ghi.
- Tra 8 tên bài còn thiếu trong chỉ mục Jamendo của Openverse, 41 trang trả về. Chỉ nhận khi mở lại bản ghi chi tiết khớp URL track đúng ID, thời lượng tính bằng mili giây, tiêu đề, nguồn và đường dẫn nghệ sĩ. Có thêm 2 bản khớp. Các kết quả chỉ trùng tên bài đều không được nhận. Kết quả trống trong phạm vi tra cứu không chứng minh danh mục không có bài.

| Tập | Bản thu | Có tên ghi công | Có mã nghệ sĩ | Còn thiếu tên |
|---|---:|---:|---:|---:|
| Train | 420 | 416 | 51 | 4 |
| Val | 80 | 78 | 11 | 2 |

Vẫn có 15 chuỗi trùng ứng với 15 bản Val. Hai bản có nhiều dạng tên ghi công. Chưa phát hiện mã nghệ sĩ chung trong phần có mã. Hai phần chưa đủ thông tin để xác nhận tính độc lập theo nghệ sĩ. Đây là cập nhật metadata sau các vòng phát triển. Không tạo phân nhóm kết quả sau khi xem điểm.

## Trước một lần xác nhận

- Ghi luật và nguồn dữ liệu vào giao thức mới trước bất kỳ thao tác sinh tập. Chỉ dùng dữ liệu ngoài để đánh giá. Giữ quyết định R2 độc lập với danh tính nghệ sĩ.
- Yêu cầu bản ghi có nguồn gốc và điều kiện cấp phép đã xác minh riêng. Đối chiếu ID, tiêu đề và bí danh, dùng cả dữ liệu đã chạm trong hai kho. Ghi lại nghi vấn không thể giải quyết và từ chối các mục đó trước khi xem điểm. Không đo trên một bài rồi bỏ bài vì kết quả xấu.
- Nhận diện bản sao chính xác, trùng PCM, trùng cửa sổ dịch thời gian, kiểm khả năng nhận biết thay đổi gain, mã hóa hoặc tốc độ bằng dữ liệu đối chứng được phép. Dùng Kaggle riêng, không gửi vân tay ra dịch vụ ngoài. Một kết quả âm tính trên crop không đủ để kết luận cả bài độc lập. Không dùng Locked Confirm hay Official Test làm kho tìm trùng.
- Chỉ sử dụng cohort đủ bằng chứng, một lượt cho mỗi ứng viên. Khóa danh sách, thống kê, luật qua hoặc trượt và phiên bản toàn bộ trước khi sinh. Kiểm nghe thật là công việc khác. Không phát sinh phiếu.

## Tái kiểm

`python -B -m scripts.v38.reference_credits --verify` trên môi trường điều phối đối chiếu file lưu đệm, commit kho Bảo và SHA được ghim. Dữ liệu riêng ngoài Git gồm biên nhận metadata từng trang, không có nhạc. Tham số --fetch-missing chỉ tra các ID chưa có biên nhận. --recheck-whitespace giữ riêng bằng chứng sửa khoảng trắng. Không giả định trang công khai luôn giữ nội dung cũ.

Kiểm tiếp bằng `python -B -m scripts.v38.catalog_recheck --verify`. Tệp hash ghi riêng mã từng shard metadata, toàn bộ biên nhận riêng và kết quả gộp. Trường thiếu vẫn giữ nguyên trong mẫu số. Chỉ mục tìm kiếm công khai có thể thay đổi nên không thể tái lập từng hàng từ Git riêng lẻ. [Lượt kiểm độc lập](SELF_REVIEW_CATALOG.md).

## Độ phủ của âm thanh tham chiếu

[Đối chiếu 8 tệp gốc theo commit](reference_inventory.json) bằng [mã kiểm](../../scripts/v38/reference_inventory.py). Đối chiếu sidecar gốc, đường dẫn và số thứ tự đã đăng ký cho mỗi ID nguồn, chỉ ở validation. Cả 500 trích đoạn 30 giây có SHA file FLAC riêng và SHA PCM giải mã riêng, không có SHA chung giữa 420 và 80. Đây là kiểm metadata đã có. Chưa đọc lại audio. Cả 80 bản sạch Val khớp biên nhận của C3b. Manifest CRLF trong Git có SHA khác bảng vị trí được lập với LF. Tạo chuỗi LF trong bộ nhớ, băm lại đúng SHA cũ và kiểm chuyển ngược phục hồi từng byte. Mọi trường và hàng được giữ.

Không dùng gt_a0_manifest làm âm thanh tham chiếu sạch. Đây là đầu ra teacher với prompt được cung cấp. Mốc clean_targets có 1.323.000 frame stereo 44,1 kHz cho mỗi nguồn. Kho crop huấn luyện chỉ chứa 220.500 frame của mỗi nguồn. Việc biết SHA của đoạn dài không có nghĩa đã kiểm được tất cả cửa sổ của đoạn đó. Chỉ kiểm sha toàn đoạn sẽ bỏ sót những bản cắt lệch nhau.

### Yêu cầu cho lần đăng ký sàng lọc sau

1. Ghim danh sách được phép và độ phủ từng đoạn. Nếu cần phục dựng đủ 500 trích đoạn, ưu tiên bộ đệm sạch đã xác minh. Chỉ dùng hàng Val có ID, vị trí và SHA đã khớp. Không tải cả shard hỗn hợp, không bổ sung dữ liệu từ hai phần khóa. Khi thiếu đoạn thì khai báo vùng không được kiểm và không cấp xác nhận chỉ dựa vào crop.
2. Trước khi chạy trên Kaggle, đăng ký tập đối chứng dương dùng bản sao các đoạn được phép qua dịch vị trí không tròn frame, đảo kênh, đổi mức, chuyển mã, thay tốc độ và cắt chồng một phần. Đối chứng âm khác nguồn cần kiểm cả trường hợp artist trùng tên. Tách phép chọn ngưỡng khỏi phép kiểm độ nhạy. Báo dương giả và bỏ sót theo nguồn và biến đổi. Không dùng audio xác nhận để chỉnh bộ lọc.
3. Khóa quy tắc gộp phiếu khớp theo độ lệch và độ co giãn thời gian, xác minh lại vùng khớp. Kiểm cả hai kênh và trường hợp im lặng. So với phép trượt của V37. Ghi rõ thời lượng có thể loại trừ trùng, lập biên nhận cả ca không phân loại. Không đưa ID nghi vấn vào cohort hay thay thế nguồn sau khi xem điểm.
4. Kiểm quyền từng bài, nghệ sĩ, tên, biên nhận tải và độ phủ catalog đã chạm. Giữ bằng chứng nguồn sạch của mọi cửa sổ trước khi sinh suy hao. Sai khác SHA toàn đoạn không thay được kiểm âm học. Mọi quyết định sàng lọc và thay thế phải hoàn tất trước mở điểm. Đây là kế hoạch kiểm định, chưa đăng ký cohort.

## Screen01 · Kiểm trên các crop đã biết

**Không thể xác nhận độc lập chỉ từ kết quả âm của bộ lọc.** Tám mươi trích đoạn truy vấn là các bản biến đổi có kiểm soát từ tập phát triển. Một phép thử im lặng làm mốc kiểm âm tính. Đếm số truy vấn khớp được mã nguồn thật trong 500 ID. Cột cuối so grid78 với center78 theo cùng 10.000 lượt lấy mẫu nguồn, seed 42. Đối với im lặng, quy tắc đúng là không có cờ.

| Biến đổi | Tâm 78 | Lưới 78 | Hợp thêm 40 | Δ tỷ lệ lưới so tâm [KTC 95%] |
|---|---:|---:|---:|---:|
| Bản gốc | 80 | 80 | 80 | 0,0000 [0,0000 … 0,0000] |
| Dời thời gian | 44 | 80 | 80 | 0,4500 [0,3375 … 0,5625] |
| Đổi kênh và mức | 44 | 80 | 80 | 0,4500 [0,3375 … 0,5625] |
| Mã hóa Vorbis | 26 | 80 | 80 | 0,6750 [0,5750 … 0,7750] |
| Tốc độ thấp đúng lưới | 0 | 80 | 80 | 1,0000 [1,0000 … 1,0000] |
| Tốc độ cao đúng lưới | 0 | 80 | 80 | 1,0000 [1,0000 … 1,0000] |
| Tốc độ ngoài lưới | 0 | 3 | 52 | 0,0375 [0,0000 … 0,0875] |
| Trùng ba giây giữa | 0 | 0 | 80 | 0,0000 [0,0000 … 0,0000] |
| Im lặng | 0 | 0 | 0 | 0,0000 [0,0000 … 0,0000] |

Không có cảnh báo khác mã trên 80 nguồn cho bất kỳ ô nào. [Phản biện](SELF_REVIEW_SCREEN01.md) ghi các giới hạn. Đây là phép đo kỹ thuật, không thay bất kỳ ước lượng phục hồi nào. [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen01/protocol.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/screen01/summary.csv) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen01/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen01/receipt.json)

## Screen02 · Kiểm chéo trên 120 truy vấn phát triển khác

[Phản biện](SELF_REVIEW_SCREEN02.md). Truy vấn không trùng 80 ID trước và vẫn thuộc ngân hàng 500 crop. Mỗi ca có 120 truy vấn. Lưới dày gồm 17 hệ số từ 192/200 tới 208/200. So khớp ở đầu, giữa và cuối bằng cửa sổ 40 frame, giữ cả mốc giữa 78 frame. Dùng cùng ngưỡng 0,8, 10.000 lượt bootstrap theo nguồn và seed 42. Ca kết hợp giữ ba giây giữa, đổi kênh và mức, mã hóa Vorbis và đổi tốc độ lệch lưới. Bảng đếm số nguồn được phát hiện đúng. Với im lặng, kết quả đúng là không có cờ.

| Phép thử | Grid78 | Hợp 40 | Lưới dày ở giữa | Lưới dày nhiều vị trí | Chênh tỷ lệ với Grid78 [KTC 95%] |
|---|---:|---:|---:|---:|---:|
| Sao nguyên | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Chỉ dời thời gian | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Nhanh hơn giữa hai nút | 12 | 93 | 120 | 120 | 0,9000 [0,8417 … 0,9500] |
| Chậm hơn giữa hai nút | 120 | 120 | 120 | 120 | 0,0000 [0,0000 … 0,0000] |
| Ba giây đầu | 0 | 2 | 2 | 120 | 1,0000 [1,0000 … 1,0000] |
| Ba giây giữa | 0 | 120 | 120 | 120 | 1,0000 [1,0000 … 1,0000] |
| Ba giây cuối | 0 | 2 | 2 | 120 | 1,0000 [1,0000 … 1,0000] |
| Tổ hợp biến đổi | 0 | 71 | 120 | 120 | 1,0000 [1,0000 … 1,0000] |
| Im lặng | 0 | 0 | 0 | 0 | 0,0000 [0,0000 … 0,0000] |

Không có cờ khác mã trong thí nghiệm. Công cụ này không thay kiểm giấy phép, đầy đủ đoạn đối chiếu hay xác minh tính độc lập của cả bản thu. Dừng khảo sát lưới.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen02/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen02/result.json) · [Toàn bộ so sánh](../../artifacts/10_extension/v5/post_c3b/screen02/summary.csv) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen02/receipt.json)

## Khả năng lấy nguồn FMA trước bước chọn

**Danh mục phát hành chứa ít hơn 67 ID so với số nhãn thô đã kiểm cho CC BY 4.0 và CC0 1.0.** Khi đối chiếu bảng raw_tracks với tracks, còn 6.005 ID trên 908 mã nghệ sĩ trong bản large. Hai bảng khớp mã nghệ sĩ tại tất cả các ID dùng để đếm. Áp dụng quy tắc chứa tập con theo [mã tạo tệp của tác giả](https://github.com/mdeff/fma/blob/master/creation.py). Các hàng lồng nhau, không cộng gộp.

| Phạm vi | Số mã trong bảng phát hành | CC BY 4.0 | CC0 1.0 | Tổng ID có nhãn | Mã nghệ sĩ khác nhau |
|---|---:|---:|---:|---:|---:|
| small | 8000 | 547 | 54 | 601 | 126 |
| medium | 25000 | 1117 | 107 | 1224 | 183 |
| large | 106574 | 4991 | 1014 | 6005 | 908 |

[Biên nhận](fma_availability.json) · [Mã đối chiếu](../../scripts/v38/fma_availability.py) · [Bảng gốc](fma_catalog.json). Kiểm HTTP HEAD ngày 15/12/2026 tại bốn địa chỉ trong README của nhóm FMA cho phản hồi 200 và tiêu đề chấp nhận vùng byte. Không nhận byte nội dung nào từ các tệp âm thanh. Tiêu đề HTTP chưa chứng minh truy xuất được từ Kaggle, tính toàn vẹn của bất kỳ tệp MP3 nào, giấy phép của bản thu cụ thể hay chất lượng stereo.

Chưa chọn ID, chưa tạo cohort. Trong trường hợp có ứng viên, khóa phiên bản, điều kiện đủ mẫu, quyền từng bài và cách thay thế trước khi sinh. Số nghệ sĩ ở đây chỉ là giới hạn trên của số ID có thể dùng khi lấy tối đa một bài trên mỗi mã. Chưa khử bí danh hoặc giao với các nguồn cũ. Không đưa số này vào số mẫu xác nhận của paper.

## Đối chiếu thư mục ZIP, bảng checksum và tên trên ba bản FMA

**Trong bản large, 82 mã có ít nhất một dấu hiệu cần rà soát trước khi dùng làm xác nhận.** Chỉ đọc [thư mục ZIP64](fma_directory.json), tệp văn bản [checksums](fma_checksums.json) và bảng metadata. Chỉ mục tập tin khớp danh mục phát hành ở cả ba bản. Mỗi truy vấn theo vùng byte được kiểm HTTP 206, ETag và phạm vi chính xác. Mã chưa đọc phần dữ liệu của bất kỳ MP3 nào. Không có cohort, lọc theo điểm hay phép đo chất lượng.

Hai nhãn xét ở đây là CC BY 4.0 và CC0 1.0. Cột SHA khác nhau chỉ tính trong nhóm có nhãn. Cột SHA lặp đếm tất cả ID trong nhóm có một ID khác cùng SHA trong toàn bản, kể cả ngoài nhóm có nhãn. Tên nghệ sĩ và tên bài so với 500 bản phát triển nội bộ. Các cờ là hợp theo ID, không cộng qua các bản lồng nhau.

| Bản | MP3 | ID có nhãn | SHA khác nhau | ID có SHA lặp | Trùng tên nghệ sĩ | Trùng tên bài | Có cờ |
|---|---:|---:|---:|---:|---:|---:|---:|
| small | 8000 | 601 | 601 | 0 | 0 | 0 | 0 |
| medium | 25000 | 1224 | 1224 | 0 | 4 | 0 | 4 |
| large | 106574 | 6005 | 5977 | 64 | 13 | 5 | 82 |

Trong nhóm large, 28 cặp có cùng chuỗi SHA-1 do bên phát hành công bố. Một cặp mang hai mã nghệ sĩ. Ngoài 56 mã này, tám mã có SHA lặp với mã thuộc phần ngoài hai nhãn. Cách nhóm theo cỡ tệp và CRC32 trùng cách nhóm theo SHA-1 trên toàn bộ thư mục. Đây là kiểm tra tính nhất quán của metadata. Chưa tính lại bất kỳ SHA nào của bản ghi.

[Đối chiếu tên](fma_credit_check.json) có hai chuỗi tên nghệ sĩ chung ứng với 13 mã large và năm mã có tên bài chung. Không trùng đồng thời cả hai tên. Năm chuỗi tên nghệ sĩ trong nhóm large ứng với nhiều mã nghệ sĩ. Tên được giải mã HTML, chuẩn hóa NFC, chữ hoa thường và khoảng trắng. Chưa phân giải nghệ danh hoặc các bản phối. Sáu nguồn phát triển còn thiếu tên nghệ sĩ. Một bản mã hóa khác cũng có thể làm thay đổi checksum. Không được gọi các mã còn lại là độc lập hoặc đã có quyền sử dụng.

Kết luận chỉ có giá trị đối với các thư mục small, medium và large. Chưa kiểm full, tính đúng của giấy phép từng bản hoặc đường truyền từ Kaggle. [Tự phản biện](SELF_REVIEW_FMA_DIRECTORY.md).

## Bổ sung đối chiếu sáu mã thiếu tên, 16/12

[Biên nhận](catalog_revisit.json) và [mã kiểm](../../scripts/v38/catalog_revisit.py) đối chiếu thêm 11 tệp JSONL theo ngày trong [JamendoMaxCaps](https://huggingface.co/datasets/amaai-lab/JamendoMaxCaps/tree/13090d785d071dcd617636deaa4a9775936ac995) và 39 trang tìm kiếm theo tên bài của [Openverse](https://api.openverse.org/v1/schema/). Tra nguồn Jamendo với tùy chọn filter_dead=false để giữ cả liên kết hỏng. Trong 723 lượt kết quả, không có URL trỏ đúng sáu mã thiếu tên, cũng không có cặp tên đã chuẩn hóa và thời lượng khớp. Hai truy vấn chạm 240 kết quả. Các tệp theo ngày có phạm vi hạn chế và dãy ngày của nguồn dừng ở đầu 2024. Không suy ra các bản thu vắng mặt trong toàn bộ các kho.

Giữ 416 tên đã kiểm trên 420 bản học và 78 trên 80 bản đánh giá. Không sửa tệp đối chiếu ban đầu hay chọn nguồn cho R3. Chỉ dùng thông tin danh mục, không kiểm nhạc hoặc giấy phép bản ghi ở bước này. Trên máy điều phối có bản lưu, kiểm lại bằng `"$P" -B -m scripts.v38.catalog_revisit`. Mã so cả 50 dấu kiểm tệp với biên nhận gộp, không truy vấn lại kết quả tìm kiếm có thể thay đổi theo thời gian.

## Ghi công và khả năng xác định giọng hát

[Tra URL kèm tiêu đề](catalog_slug_check.json) cho cả sáu ID còn thiếu trả 404. Giữ nguyên 494 trong 500 mã có tên. Một URL không truy cập được không cho biết bản thu có còn tồn tại hoặc có trùng người biểu diễn hay không.

[Đối chiếu thêm](fma_voice_fields.json) ghép các cột theo ID trong metadata và tệp checksums riêng cho từng kích thước. Không đọc âm thanh, chọn danh sách hoặc tạo suy hao. Phạm vi là các mã có nhãn giấy phép đang khảo sát, không chứng nhận quyền dùng. [Notebook của FMA, ô mã có biến drop](https://github.com/mdeff/fma/blob/607364e7d8263f890d23c838802f29637600611f/creation.ipynb) bỏ trường track_instrumental khi tạo tracks.csv. Trường trong bảng thô và mã thể loại Instrumental nằm ở hai nơi.

| Kho | ID | Có cả hai | Chỉ cờ thô | Chỉ thể loại | Không có cả hai | Không có cả bốn dấu hiệu |
|---|---:|---:|---:|---:|---:|---:|
| small | 601 | 13 | 25 | 91 | 472 | 444 |
| medium | 1.224 | 15 | 75 | 126 | 1.008 | 888 |
| large | 6.005 | 356 | 292 | 1.567 | 3.790 | 3.372 |

Cột cuối còn yêu cầu vắng cả ngôn ngữ lẫn người viết lời. Ở large, có 44 trường hợp một trong hai dấu hiệu nhạc không lời cùng xuất hiện với trường ngôn ngữ hoặc người viết lời. Không đủ bằng chứng để xem đó là mâu thuẫn ở cửa sổ sẽ dùng.

[Mã tạo suy hao](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/dataset_scripts/degrade_final_chunks.py#L95-L129) bỏ lựa chọn vocal nếu trường đầu vào khác chuỗi vocal. [Phiên xử lý piano cũ](../../scripts/v37/degrade.py) gán instrumental cố định. Không mang giả định ấy sang nhạc hỗn hợp. Trước khi tạo tập, khóa cách kiểm tình trạng giọng hát và quy tắc cho thông tin chưa rõ. Không suy ngược từ cờ thô bằng không, từ việc có mã ngôn ngữ, hoặc từ điểm phục hồi. Tách riêng mọi kiểm tra nội dung dùng cho tạo suy hao khỏi việc học và suy luận của V5. Chưa tạo cohort.

Kiểm lại bằng [mã đọc metadata](../../scripts/v38/fma_voice_fields.py) với kho nguồn đã ghim. Kết quả chỉ đếm mã theo trường, không ước lượng số bản có giọng hát.

## Đối chiếu trường giọng hát và tên nghệ sĩ

[Kiểm giao](SELF_REVIEW_FMA_JOINT.md) cho thấy 350 mã có hai chỉ báo instrumental, không có hai trường ngôn ngữ và lời, không vướng các cờ so trùng đã báo và tên trong phạm vi chỉ tương ứng một mã nghệ sĩ, nhưng chỉ thuộc 29 mã nghệ sĩ. [OpenMIC](openmic_scope.json) có 1.084 tiền tố trùng số với trường giấy phép FMA đang xét. Chưa đối chiếu được cửa sổ và chưa đọc nhãn từng bản. Không dùng tiền tố hay trường trống làm nhãn giọng hát. Chưa có cohort mới.

## AAM và ccMixter

[Phản biện định dạng](SELF_REVIEW_AAM_FORMAT.md) xác minh thư mục ba kho bản phối và trường STREAMINFO của sáu vị trí đầu, cuối. Sáu tệp khai báo mono, không lấy khung tín hiệu. ccMixter có vấn đề truy cập, giấy phép từng bài và giao tên ghi công cần kiểm. Không có nguồn nào được xác nhận hoặc chọn mới.

## Lịch sử MUSDB18-HQ

[Đối chiếu với EXT ở nhánh Bảo](SELF_REVIEW_MUSDB_HISTORY.md) bằng ID và tên cho thấy 40 trong 46 tên MedleyDB tại danh mục SigSep trùng các bản đã đo. Loại các bản này ở mọi định dạng. Sáu tên ngoài bảng không đương nhiên đủ điều kiện. Chưa chọn nguồn.

## Bản không cắt của FMA

[Biên nhận chỉ mục full](fma_full_directory.json) · [Mã kiểm](../../scripts/v38/fma_full_directory.py) · [Hướng dẫn dữ liệu](https://github.com/mdeff/fma#data).

Đã kiểm hai phản hồi 206 cho 98 byte cuối của ZIP64 và 8.628.867 byte thư mục trung tâm với cùng ETag đã lưu. Không tải các mục nhạc hay đọc khung MP3. Bản full và large có cùng 106.574 mã, bao gồm cả 6.005 mã đã lọc bằng trường giấy phép. Trong đó 445 mã khớp cả kích thước và CRC giữa hai bản. Cùng đường dẫn ID chưa đủ để khẳng định bản full có thêm âm thanh hoặc chứa trọn cửa sổ cần dùng. Toàn kho có 1.532 mục có cặp kích thước và CRC xuất hiện nhiều lần. Đây là số mục, chưa phải số cặp bản sao được xác nhận.

Kết quả hữu ích cho việc xác định nguồn có thể đối chiếu cửa sổ OpenMIC trong tương lai. Chưa khớp mốc thời gian, xác minh nội dung giọng hát, quyền từng bản hoặc độc lập với lịch sử. Không chọn bài hoặc kết luận có tập R3. Đã đối chiếu lại ngoại tuyến không đổi kết quả và biên nhận ba kho trích đoạn trước.

## Xung đột giữa các độ dài

[Bảng mã băm bản full và đối chiếu ghi công](SELF_REVIEW_FMA_FULL.md) cho thấy chỉ dùng SHA-1 đoạn cắt sẽ bỏ sót 130 mã có giá trị lặp trong bản full ở phạm vi 6.005 mã đang xét. Gộp các cờ cũ và mới được 212 mã. Các cờ không phải kết luận về nội dung, quyền sử dụng hoặc tính độc lập. Chưa mở nhạc, chưa xác định cohort.

## Mã băm tệp và trường hợp bỏ sót khi so trùng

[Kiểm riêng OpenMIC](SELF_REVIEW_OPENMIC.md) tái lập sáu cặp có cùng mã băm JSON đặc trưng trong khi không cặp nào có cùng mã băm Ogg. Chỉ một trong mười hai mã có trường giấy phép đang khảo sát. Kiểm trùng trên toàn danh mục trước khi xét từng điều khoản. Cần xác minh bằng phép so tín hiệu theo đoạn khi có giao thức. Giữ trạng thái chưa biết cho cửa sổ và giọng hát. Không mở nhạc, không xem nhãn từng bài, không chọn nguồn.

## Bổ sung lịch sử 100 bản EXT và đối chiếu MoisesDB

[Kiểm danh mục gốc](SELF_REVIEW_R3_STEMS.md) đã tìm ra sáu tên MedleyDB còn lại trong trường ineligible của biên nhận chuẩn bị. Cả sáu đều ngắn theo số khung đã lưu. 40 bản khác đã đo, 54 bản DSD có cờ chưa xác nhận quyền. MoisesDB có 47 nghệ sĩ theo mô tả, kho công khai đã kiểm chỉ liệt kê tài liệu, mã và bảng. Chưa mở nhạc, xác định cửa sổ, gửi biểu mẫu hoặc chọn đoàn hệ.

## MusicNet, Musopen, URMP và MedleyDB 2.0

[Đối chiếu danh mục](SELF_REVIEW_R3_CLASSICAL.md) chưa xác minh được định dạng stereo và quyền từng bản của MusicNet hoặc Musopen. Một tên ghi công chung xuất hiện ở 80 bản MusicNet và 26 tệp trong kho Musopen. Trường nguồn có thể là kho. URMP mô tả mono. MedleyDB 2.0 Audio ghi truy cập hạn chế. Không ghép các kho theo tên để ước lượng số nguồn mới.

## Mở rộng phạm vi kiểm nhãn ghi công

[Kiểm URL thứ ba](SELF_REVIEW_FMA_ATTRIBUTION.md) tái lập 350 mã bài và 29 mã nghệ sĩ ở giao cũ, kể cả khi rà tên ở toàn bộ 106.574 dòng. Hợp ba nhóm chỉ nâng giao lên 356 mã bài và 32 mã nghệ sĩ. Không xác nhận tư cách sử dụng hoặc chọn bản. Chín mã trong phạm vi ba nhóm có xung đột URL ở các SHA công bố lặp. Không có kiểm tín hiệu mới.

## Nối tên với mã trên cả hai tập

[Kiểm liên thông](SELF_REVIEW_CREDIT_LINKS.md) tìm được 15 nhóm với 25 bản học và 15 bản Val. 78 bản Val biết tên thuộc 78 nhóm. Chưa chứng minh có thể khái quát sang người biểu diễn khác. Không dùng kết quả kiểm danh mục để chọn hệ hoặc loại bản.

## Tiêu đề của bộ Musopen

[Kiểm định dạng](SELF_REVIEW_MUSOPEN_HEADERS.md) đã đọc 42 byte metadata của mỗi tệp gốc trong [danh mục đã kiểm](r3_classical.json). Tất cả 145 tệp khai báo hai kênh 24 bit và ít nhất 30 giây. Có 58 ở 44.100 Hz và 87 ở 48.000 Hz. Không mở khung nhạc. Chưa xác minh sự khác nhau giữa hai kênh, quyền từng bản hay tính độc lập. Không chọn nguồn.

## Thông tin về bản phối thay vì số kênh của từng nhạc cụ

[Đối chiếu năm hồ sơ](../../learn/v38_43_piano_ensemble.md) ưu tiên kiểm danh mục SMD v2.1 có bản piano 44,1 kHz stereo theo mô tả. Cần xác minh phiên bản, định dạng, thời lượng, quyền, tác phẩm, buổi diễn và lịch sử dùng trước khi khóa nguồn. KRAISLER có piano stereo nhưng hỗn hợp mono. Chưa mở tệp âm thanh, không đếm các stem hoặc cấu hình micro thành các bản độc lập.

Kiểm mục lục v2.1 bằng hai yêu cầu HTTP 206, chỉ nhận 22 byte cuối và 30.691 byte chỉ mục. SHA-256 hai khối ghép theo thứ tự tệp là `c5aea2452ffd6e03ad18d27d7939d31d63684b67f50a5c3ff26c835c391e9a7e`. Đã đối chiếu 255 mục bằng zipfile và giải cấu trúc từng trường. Có năm thư mục và 50 tên cơ sở chung giữa WAV stereo, hai phiên bản WAV mono, MIDI và CSV. Thư mục wav_44100_stereo có 50 trường CRC32 khác nhau. Máy chủ không trả ETag trong hai phản hồi. Chưa kiểm checksum toàn kho hoặc bất kỳ tệp thành viên nào. Đây là số mục lưu trữ, chưa xác định số bản độc lập có thể dùng.

[Đối chiếu SMD với trang tác giả](SELF_REVIEW_SMD_DIRECTORY.md) khôi phục đủ 50 tên kể cả ba hàng bị tách bằng thẻ HTML. Chỉ có tám mã người chơi và bốn ngày, gồm 13 cặp. Cả hai trang cùng ghi BY-NC-SA 3.0 ở cấp bộ. Không xác nhận quyền cho lần sử dụng cụ thể, không chọn nguồn và không mở nhạc.

## Phạm vi trùng theo tiêu đề

[Kiểm SMD và MAESTRO](SELF_REVIEW_SMD_REPERTOIRE.md) cho 19 cặp gồm 13 tên SMD và tám mục đã dùng. Hai quy tắc rút gọn cho 30 và 28 nhóm. Chỉ đọc được mã từ 65 trong 110 mục cũ. Thiếu dữ kiện về 45 mục còn lại và các kho khác. Không coi những tên không khớp là sạch. Chưa xác minh định danh buổi diễn hoặc quyền dùng. Chưa chọn nguồn.

## Kiểm bổ sung theo năm và tác giả

[Đối chiếu 5.500 cặp](SELF_REVIEW_SMD_CHRONOLOGY.md) trên văn bản cho 556 cặp cùng năm, 19 cặp cùng năm và họ, gồm ba cặp có một đầu thiếu mã. Không cặp nào trong 19 cặp đó thuộc nhóm 19 cặp trùng mã tác phẩm đã kiểm. Không xác nhận hay bác bỏ trùng bản diễn. Không sàng bỏ hoặc chọn bản nào để tạo tập xác nhận. Kho lưu vẫn chỉ có thư mục ZIP và metadata.

## Mở rộng đối chiếu danh mục ngày 17/12

[SMD Western](SELF_REVIEW_SMD_WESTERN.md) có 200 hàng, 190 liên kết và 10 ô chỉ có chữ. 61 trong 22.000 cặp với lịch sử MAESTRO có dấu hiệu trùng theo tên và năm hoặc mã tác phẩm. Đây là cờ tra cứu. Không suy ra 139 hay 190 bản thu độc lập.

[Ba trang FMA](SELF_REVIEW_FMA_CC0.md) khớp ID, tên bài, tên nghệ sĩ và liên kết CC0. Hai trường album khác bảng cũ, một đường dẫn ghi công có thêm /contact. Bản large gồm 1.014 mã gắn nhãn CC0, 205 nghệ sĩ theo mã, ba mã có tiêu đề trùng danh mục nội bộ. Chưa kiểm hết từng trang và chưa có đối chiếu tín hiệu. Không suy ra quyền từ nhãn. Chưa chọn tập, không đọc nhạc hoặc sinh dữ liệu.

## Kiểm cơ chế cấp quyền FMA

[Đọc ba văn bản FMA và CC0](../../learn/v38_50_fma_permissions.md) ngày 17/12/2026. Không tự động khai thác website FMA hoặc suy quyền ở cấp bản từ tên kho. Chỉ dùng dữ liệu có đường cấp quyền và phương thức tiếp cận đã kiểm, xác minh điều kiện lưu và xử lý riêng trước khi chọn bất kỳ tập nào. Chưa có danh sách, không truy cập âm thanh.

## Mã kho, số tệp và bản thu độc lập

[Đối chiếu tám mục Bach](SELF_REVIEW_BACH_CATALOG.md) theo [nguồn](../../learn/v38_51_bach_editions.md) có hai cặp trùng toàn bộ các bộ ba SHA-1, MD5, số byte của FLAC. Một ấn bản đổi cách chia bài. 44 tệp master là bốn phần cho 11 micro mono. Trên 48 tiêu đề Quyển I có 14 cặp trùng mã BWV với danh mục MAESTRO đã dùng. Đây là dấu hiệu trùng tác phẩm. Chưa xác định trùng lần diễn, giấy phép riêng từng bản hoặc khả năng lưu. Chưa chọn hay đọc âm thanh.

## Bản phối hoàn chỉnh và bản tạo từ cùng thành phần

[AlbumDB và ChoraleBricks](SELF_REVIEW_ALBUM_CATALOG.md) có nhãn CC BY 4.0 khớp ở hai cặp hồ sơ Zenodo và DataCite. Đã kiểm riêng chỉ mục của bản phối stereo AlbumDB. Trong 5.000 cặp tiêu đề với 500 bản lịch sử không có tên rút gọn trùng, sáu bản lịch sử còn thiếu tên nghệ sĩ. Một album của cùng nghệ sĩ không cho phép ước lượng biến thiên giữa nghệ sĩ. Không coi mỗi tổ hợp bè của ChoraleBricks là bản thu mới. Chưa kiểm âm thanh, chọn tập hoặc sinh xác nhận.

## Đối chiếu DEAM với hai nhánh

[Đối chiếu](SELF_REVIEW_DEAM.md) trên 1.802 dòng phát hiện 12 cặp nghệ sĩ và bài đã có trong danh mục MedleyDB của EXT đã đo. Một cặp riêng trùng phần học. [Biên nhận gộp](deam_history.json) không chứa tên bản thu. Chưa đủ căn cứ về bản ghi, quyền hay độc lập. Không lấy những dòng không gắn cờ để lập danh sách. Chưa mở nhạc.

## Hai phần MULTIVOX và LM-SSD

[Kiểm độc lập thư mục](SELF_REVIEW_VOICE_CATALOG.md) từ [tám nguồn metadata](../../learn/v38_54_stereo_takes.md) xác minh 154 cặp tên ORTF, trong đó bảy cặp có hậu tố kênh khác. Bảy khóa theo ngày, phiên, số thứ tự và điều kiện bị trùng. LM-SSD có 24 cặp bản phối trên 12 mã bài. [Biên nhận](voice_catalog.json) chỉ tính theo metadata. Không dùng các phiên bản phối cùng gốc như nguồn độc lập. Chưa mở nhạc, chưa chọn tập, chưa đủ quyền từng bản.

## Sáu tập hành khúc Sousa

[Kiểm danh mục](SELF_REVIEW_SOUSA_CATALOG.md) ghi 210 tệp âm thanh trong sáu tập, 114 tên cơ sở, 106 tên bài chuẩn hóa. Đã đối chiếu sáu trang tệp. Hai cặp có liên kết phiên bản qua lại. Thứ tự định dạng ở tập III không ghép đúng bài. [Biên nhận](sousa_catalog.json) mới gồm kiểm metadata. Chưa xác định quyền, tính độc lập hay stereo. Chưa chọn tập.

## Các ấn bản Musopen

[Đối chiếu mục lục](SELF_REVIEW_MUSOPEN_EDITIONS.md) thấy hai gói 2012 có cùng chỉ dấu toàn gói và mục lục giống từng byte nhưng nhãn quyền khác nhau. 145 tên M4A và 145 tên FLAC khớp theo đường dẫn đã chuẩn hóa. Gắn cùng nhóm cần kiểm, không cộng số lượng, không chuyển quyền giữa các phiên bản. [Biên nhận](musopen_editions.json) chỉ dùng metadata. Chưa ghi danh hoặc sinh tập xác nhận.

## Tên và tiêu đề trong Musopen Chopin

[Đối chiếu](SELF_REVIEW_CHOPIN_CATALOG.md) và [biên nhận](chopin_catalog.json) có 14 mâu thuẫn mã trong 214 tệp. So với lịch sử MAESTRO, cách dùng mỗi tiêu đề bỏ sót một cặp ở Op. 28. Nhãn chung và sách kèm chưa giải quyết được quyền bản ghi. Không mở nhạc và chưa tuyển nguồn.

## Các buổi diễn và nhạc công chung

[Phản biện bốn danh mục](SELF_REVIEW_ENSEMBLE_CATALOG.md) và [biên nhận](ensemble_catalog.json) đối chiếu ID phát hành, tác giả và nhãn quyền của JazzSAMBA, ChoraleWind, Saraga và Arab-Andalusian. Mọi cặp bài JazzSAMBA đều có ít nhất hai nhạc công chung. Trong 76 hàng có 74 trường copyright khác NA, hai trường NA. Chưa xác minh đủ phạm vi quyền, thành phần và truy cập của bản phối. Không có khớp chính xác theo tên chuẩn hóa với danh sách 500 bản nội bộ. Chưa mở nhạc hay chọn tập. Tiếp theo đối chiếu metadata theo buổi ở hai kho sau cùng.

## Mã buổi, địa chỉ và phiên bản

[Kiểm buổi diễn](SELF_REVIEW_CONCERT_CATALOG.md) dựa trên [biên nhận](concert_catalog.json). Arab-Andalusian có 164 mã, 158 hàng có liên kết và 157 tên mục lưu trữ riêng sau kiểm giao thức. Một cặp mã trỏ chung trang. Không suy chiều dài nhạc từ thứ tự chú giải. Saraga có 359 thư mục bài trong 62 thư mục buổi. Thiếu hai tệp checksum bản phối. Nhãn quyền ở kho và tài liệu đi kèm khác nhau. Không tuyển, mở hay chấm nhạc.

## Bản gốc và tệp chuyển đổi của Netlabels

[Kiểm riêng](SELF_REVIEW_NETLABELS.md) từ [hai truy vấn và bốn bản kê](netlabels_catalog.json) ghi nhận 1.075 mục mang liên kết CC0, trong đó 156 mục liệt kê WAVE hoặc một trong hai nhãn FLAC. Một cặp có chữ ký WAVE gốc trùng nhưng MP3 khác nhau. Cặp còn lại có một trang chỉ dẫn sang trang kia. Trường nhãn, loại tệp và tên người tạo chưa xác minh quyền theo bản, nội dung nhạc hoặc độc lập. Không dùng những số này làm cỡ mẫu. Chưa có danh sách xác nhận.

## Truy cập danh mục OpenGameArt

2026-12-17T18:50:58+07:00 · Khi tra cứu thông tin truy cập, yêu cầu quy tắc, FAQ và địa chỉ điều khoản được gửi cùng đợt. [robots.txt](https://opengameart.org/robots.txt) có chỉ dẫn cho Codex ở dòng 66 và cấm toàn bộ đường dẫn ở dòng 218 cho nhóm đó. Dừng thu thập tại đây. Chỉ ghi nhận tệp quy tắc trong [sổ nguồn](source_checks.csv), SHA-256 45fdd5efe2b92aa0d4668e8e3f2c2afd11c1a98d0be0800ad12e37316d53dd3d. Không dùng FAQ để suy quyền của bản thu, địa chỉ điều khoản thử trả 404. Không truy vấn danh sách, lấy nhạc hoặc chọn mục xác nhận. Đây là một giới hạn của cách truy cập và không phải kết luận về quyền tác giả của từng bài.

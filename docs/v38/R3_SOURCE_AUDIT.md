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

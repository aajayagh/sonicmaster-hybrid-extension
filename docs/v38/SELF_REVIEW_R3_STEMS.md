# Rà soát nguồn R3 có giọng tách riêng

**Chưa có bản phối nào đủ bằng chứng để đưa vào R3.** Đối chiếu danh mục tìm được lý do loại sáu mã MedleyDB còn thiếu từ lần kiểm trước. Với MoisesDB, đã kiểm mô tả và mã nguồn của bên phát hành. Chưa nhận hoặc mở kho nhạc.

[Biên nhận](r3_stems.json) · [Mã đối chiếu](../../scripts/v38/r3_stems.py) · [Tài liệu nguồn](../../learn/v38_32_multitrack_sources.md) · [Lần kiểm trước](SELF_REVIEW_MUSDB_HISTORY.md).

## Có sáu bản MedleyDB chưa chấm để dùng không?

Sáu tên này đều nằm trong danh sách 100 bản đã được đối chiếu ở giai đoạn chuẩn bị EXT cũ. Chúng vắng khỏi bảng 94 bản được giữ vì không đủ độ dài. Đã xác minh SHA-256 của biên nhận chuẩn bị cũ trong nhánh Bảo tại e90618ce04 và MD5 của kho được ghi trong đó với [Zenodo](https://zenodo.org/records/3338373). Không tải lại kho. Cả hai trường hình học của mỗi bản đều ghi hai kênh 44.100 Hz và cùng số khung. Khoảng từ 577.320 tới 1.268.428, đều dưới 1.323.000 khung. Không kéo dài bằng lặp, đệm hoặc ghép bài.

| Nhóm trong 100 bản lịch sử | Bản | Bằng chứng và quyết định |
|---|---:|---|
| MedleyDB có số đo | 40 | [Đã đo codec](SELF_REVIEW_MUSDB_HISTORY.md) sau giai đoạn chuẩn bị. Loại cả các định dạng khác |
| MedleyDB ngắn | 6 | Khớp đúng sáu tên còn lại của danh mục. Không đủ độ dài theo quy tắc lịch sử |
| DSD | 54 | Tất cả có trường Restricted và chưa xác nhận điều khoản nghiên cứu từ người đóng góp. Chưa cho phép dùng |

Phép chuẩn bị EXT ban đầu có 0 lượt sinh lỗi, gọi mô hình và chấm điểm. Không dùng số 0 này để phủ định lần chấm codec sau đó. Hai tên viết khác đã được nối bằng cột chính tắc có sẵn. Truy vấn mới tới FAQ của Mixing Secrets trả 403. Trạng thái quyền trên đây lấy từ bảng lịch sử, không phải phán quyết pháp lý. Không xét bất kỳ phần nào của Official Test hoặc Locked Confirm.

## MoisesDB có giải quyết được vấn đề không?

[Trang Music AI](https://music.ai/research/) và [bài gốc](https://arxiv.org/abs/2307.15913v1) mô tả thu stereo và phần giọng riêng. Nhạc đích chưa mastering. Phải thu hẹp kết luận nếu dùng nguồn này để nói về hậu kỳ. Nguồn ghi 47 nghệ sĩ nên số bài không thể thay thế số cụm nghệ sĩ. Không có căn cứ xác nhận việc tách nghệ sĩ với SC203 hoặc khẳng định không có tín hiệu lọt vào stem.

[README](https://github.com/moises-ai/moises-db/blob/1fbc5c784e24c6f0eb826d7ee782b53a5964b9b6/README.md) và [giấy phép](https://github.com/moises-ai/moises-db/blob/1fbc5c784e24c6f0eb826d7ee782b53a5964b9b6/LICENSE) ghi CC BY-NC-SA 4.0. Đã đối chiếu sáu Git blob, mã băm kho do tác giả công bố và [danh mục Hub](https://huggingface.co/datasets/wearemusicai/moisesdb/tree/3162378eb0653d9f9831a6051110822ab067b8b6). Hai cây đều liệt kê 18 tệp mã, tài liệu và bảng benchmark. Không có kho nhạc ở cây này. SHA của kho công bố trong README là thông tin kỳ vọng, chưa được kiểm trên dữ liệu. Không điền biểu mẫu hay yêu cầu tải qua email. Danh mục bên thứ ba có trường PQ nên chỉ đọc lược đồ, không mở các hàng dữ liệu. Không dùng POLIPHONE làm nguồn phối sạch vì [mục tiêu của bộ dữ liệu](https://zenodo.org/records/13903412) là nhận diện thiết bị ghi.

Chạy lại với tệp nguồn tại chỗ bằng `"$P" -B -m scripts.v38.r3_stems`. Giữ nguồn ngoài chỉ để đánh giá. Không có tín hiệu, tập xác nhận hoặc xác nhận sử dụng mới.

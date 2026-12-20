# Kiểm tra độc lập trước đánh giá · 20/12/2026

Đối chiếu tiêu đề 50 bản phối MUSDB18-HQ Test với metadata SonicMasterDataset theo tên bài, bỏ phần nghệ sĩ, chuẩn hóa Unicode NFKD, viết thường và chỉ giữ chữ hoặc số. Có 8 bản trùng tiêu đề chuẩn hóa ở Train, không thấy kết quả tương ứng ở Val hoặc Test. Khi tra ID Jamendo, cả tám bản đều có tên nghệ sĩ khác. Các thời lượng tính từ kích thước WAV là xấp xỉ.

| MUSDB18-HQ | Giây | Nghệ sĩ Jamendo theo ID | Giây |
|---|---:|---|---:|
| HQ06 · BKS – Too Much | 220 | [LIL M](https://www.jamendo.com/track/1894291) | 206 |
| HQ11 · Cristina Vane – So Easy | 254 | [Morris Masters](https://www.jamendo.com/track/904486) | 287 |
| HQ19 · Juliet's Rescue – Heartbeats | 268 | [One Juno](https://www.jamendo.com/track/1974287) | 225 |
| HQ33 · Secretariat – Borderline | 287 | [David TMX](https://www.jamendo.com/track/10578) | 283 |
| HQ37 · Skelpolu – Resurrection | 396 | [Sergey Kovchik](https://www.jamendo.com/track/1890571) | 264 |
| HQ37 · Skelpolu – Resurrection | 396 | [Grégoire Lourme](https://www.jamendo.com/track/1985769) | 274 |
| HQ50 · Zeno – Signs | 234 | [echoculture](https://www.jamendo.com/track/1549710) | 317 |
| HQ50 · Zeno – Signs | 234 | [Kellee Maize](https://www.jamendo.com/track/520933) | 277 |

Không có ID nào trong tám ID trên thuộc cột track_id của [Song Describer](https://zenodo.org/records/10072001). Đây chỉ là phép kiểm ID trên các ứng viên trùng tên, chưa đối chiếu toàn bộ waveform với Restoration64. Không tự loại hoặc thay bài theo điểm mô hình.

- SHA-256 SonicMasterdataset.jsonl trên máy nhóm là `33dde207934aa8ef167bf601a7777d07cd6d8a6b758c18b2e51e836d02ff39bb`.
- SHA-256 song_describer.csv là `fb853b0327394cfdbdc205f712fdb64df70e6fcd3bae3a9d3f1617d54b45ad70`.

**Phạm vi kết luận.** Đây là tập ngoài, chưa chấm để chọn phương pháp trong đợt này. Kiểm tên không loại trừ đổi tên, bản thu lại, nghệ danh, dữ liệu tiền huấn luyện hoặc các lần chạy chưa được ghi nhận. Trước khi gọi đây là tập độc lập hoàn toàn, cần xác nhận lịch sử của các thành viên và kiểm fingerprint khi có audio đối chiếu. Nếu một mô hình dùng MUSDB để học, phải công bố rõ phạm vi đó.

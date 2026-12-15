# Rà chéo metadata giọng hát và phạm vi nghệ sĩ

**Chưa đủ cơ sở gọi 350 mã bài là 350 quan sát độc lập.** Không chọn nguồn, không dùng tệp âm thanh, không xem điểm phục hồi, không suy diễn quyền từ tên nhãn.

## Hai bảng về nhạc không lời

[Kiểm giao](../../scripts/v38/fma_joint_fields.py) đối soát [tổng theo trường](fma_voice_fields.json), [cờ tên và checksum](fma_credit_check.json) và [SHA metadata gốc](fma_catalog.json). Bảng dưới chỉ đếm bản mang cùng hai dấu hiệu instrumental, không có mã ngôn ngữ hoặc người viết lời, không trùng cờ đã báo và tên nghệ sĩ chuẩn hóa ứng với một mã trong phạm vi metadata đang xét. Các bảng là các tập lồng nhau.

| Kho | Mã bài hai dấu hiệu | Mã nghệ sĩ ban đầu | Mã bài sau các đối chiếu trên | Mã nghệ sĩ sau đối chiếu |
|---|---:|---:|---:|---:|
| small | 13 | 5 | 13 | 5 |
| medium | 15 | 5 | 15 | 5 |
| large | 356 | 30 | 350 | 29 |

[Biên nhận đầy đủ](fma_joint_fields.json) SHA-256 6aceb6f0ddc83e07ccc38888005bc14ac839bf514ca887a5a143d4fb399438aa. 350 mã trên đều có trường CC BY 4.0. Không thấy trường CC0 trong giao này. Một tên duy nhất không bảo đảm một nghệ sĩ duy nhất. Một cờ nguồn có thể sai. Quá ít nghệ sĩ để suy ra từ con số 350 rằng có thể xác nhận rộng về thể loại và người biểu diễn. Không nhận đây là mẫu chính thức.

## Phạm vi OpenMIC

[Phiên bản mã](https://github.com/cosmir/openmic-2018/tree/e0c25c616558f6acc3938a383ffcdb047e9be2af) có hai danh sách ví dụ công khai. Đã kiểm Git blob của các tệp, mã nguồn và danh mục lớp. [Mã đối chiếu](../../scripts/v38/openmic_scope.py) ghi nhận 14.915 và 5.085 khóa, tổng cộng 20.000 tiền tố sáu chữ số khác nhau. Tất cả tiền tố đều có số tương ứng trong danh mục FMA. Riêng 1.084 tiền tố giao với các mã có một trong hai trường giấy phép đang khảo sát, ứng với 357 mã nghệ sĩ. [Biên nhận](openmic_scope.json) SHA-256 298690d1c58b2a4d65160c35b2fa7bca362453d5b21838f5b8f8c8a860af597e.

Đối chiếu [bản phát hành](https://zenodo.org/records/1432913) và [cách chọn cửa sổ](https://bmcfee.github.io/papers/ismir2018_openmic.pdf). Không lấy tệp TGZ có âm thanh hoặc các cột nhị phân trong Parquet. Không đọc phản hồi hay nhãn từng đoạn. Không ghép các cửa sổ từ tiền tố hoặc giả định hậu tố có cùng đơn vị thời gian. [Tổng hợp](../../learn/v38_26_window_voice.md) giải thích vì sao chưa thể dùng các phân hoạch thay nhãn giọng hát.

## Quyết định

Tiếp tục xem FMA là một lựa chọn cho R3. Không dùng dấu hiệu danh mục làm nhãn chuẩn cho cửa sổ. Phải xác định cách xử lý giọng hát và nguồn chưa rõ trước khi sinh. Trạng thái độc lập còn phụ thuộc trùng bản thu, tên và bí danh, quyền từng nguồn, lịch sử đã dùng trong cả hai kho và đủ đầu ra đối chứng. Không làm giảm ngưỡng chỉ để tăng số nguồn.

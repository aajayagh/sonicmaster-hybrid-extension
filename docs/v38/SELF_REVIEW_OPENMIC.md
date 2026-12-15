# Kiểm chéo các danh sách trùng OpenMIC

**Có sáu cặp trùng mã băm tệp đặc trưng mà phép so tệp Ogg bỏ sót.** Đây là trường hợp thử cho việc rà trùng trước R3. Không kết luận rằng sáu cặp có dạng sóng giống nhau.

[Biên nhận](openmic_collisions.json) · [Mã kiểm](../../scripts/v38/openmic_collisions.py) · [Kiểm thử](../../scripts/v38/test_openmic_collisions.py) · [Nguồn gốc](../../learn/v38_30_openmic_manifests.md).

## Đối chiếu độc lập

Đọc hai danh sách khóa ví dụ từ [kho OpenMIC](https://github.com/cosmir/openmic-2018/tree/e0c25c616558f6acc3938a383ffcdb047e9be2af). Cả bốn danh sách MD5 công khai bao phủ đúng 20.000 khóa, mỗi khóa một lần. Hai bản old_tests và tests cho cùng kết quả, trùng từng byte theo từng loại. Không coi hai bản sao là hai bằng chứng độc lập. Đếm theo mã băm trước, sau đó kiểm đủ cả hai chiều theo danh sách tác giả. Chỉ dùng tiền tố số khi nối với bảng FMA.

| Loại tệp | Cặp cùng mã băm trong 20.000 khóa | Số mã thuộc các cặp | Số mã trong các cặp có trường giấy phép đang xét | Cặp qua hai nhóm ví dụ |
|---|---:|---:|---:|---:|
| Ogg OpenMIC | 0 | 0 | 0 | 0 |
| JSON VGGish OpenMIC | 6 | 12 | 1 | 0 |
| MP3 FMA full | 0 | 0 | 0 | 0 |
| MP3 FMA large | 0 | 0 | 0 | 0 |

Có 20.000 MD5 Ogg và 19.994 MD5 JSON khác nhau. Các cặp khớp danh sách trong [phản hồi của McFee](https://github.com/cosmir/openmic-2018/issues/24#issuecomment-418181630). Không so trực tiếp MD5 với SHA-1. Mỗi hàng nhóm các phần tử theo cùng mã băm trong cùng loại tệp. Đếm cặp trước khi lọc trường giấy phép vì kiểm trong riêng nhóm ấy sẽ bỏ sót cả sáu cặp. Phạm vi ở đây nhỏ hơn [kiểm toàn bộ FMA](SELF_REVIEW_FMA_FULL.md).

## Reviewer có thể suy ra điều gì?

Không có cặp trùng chính xác giữa hai nhóm ví dụ tại bốn loại tệp đã kiểm. Vẫn có thể có đoạn nhạc chung, hai cách nén, hai bản phối, cùng tác phẩm hay cùng người biểu diễn. Cùng MD5 tệp đặc trưng cũng có thể do im lặng hoặc lượng tử hóa. Không suy ra quyền sử dụng, thời lượng hay mốc bắt đầu. Không cộng số mã với cờ ID3, không tạo cohort, không đọc tệp nhạc, vector hay hàng nhãn. Để tái kiểm với kho metadata đã ghim, chạy `"$P" -B -m scripts.v38.openmic_collisions`. SHA-256 của biên nhận là `ef36e8edb3905234cbcc9b39514c0d5d76552105b134f64c0f5fbba59cd6d33a`.

# Đối chiếu chỉ mục bản đầy đủ với bản cắt FMA

**Kiểm thêm bản đầy đủ làm tăng số mã cần rà từ 82 lên 212.** Đây là kiểm tra danh mục trước R3. Chưa xem tín hiệu, cấp tư cách xác nhận cho bất kỳ bản thu nào hoặc sinh dữ liệu.

[Chỉ mục](fma_full_directory.json) · [Bảng mã băm](fma_full_checksums.json) · [Giao trường](fma_full_flags.json) · [Mã kiểm mã băm](../../scripts/v38/fma_full_checksums.py) · [Mã đối chiếu](../../scripts/v38/fma_full_flags.py).

## Phạm vi truy cập

Chỉ lấy byte 298 đến 2.576.624 trong bản ZIP full đã ghim ETag, bắt đầu tại tiêu đề mục checksums và dừng trước tiêu đề mục MP3 đầu tiên. Yêu cầu HTTP 206 đúng phạm vi, kiểm BZIP2, độ dài, tên thành viên và CRC32. Hai thư mục cùng có 106.574 mã. Đã đối chiếu [bảng của bản large](fma_checksums.json) và kiểm lại ngoại tuyến. Trong bản full, cách chia nhóm theo khóa kích thước và CRC khớp cách chia theo SHA-1 của nhà phát hành. Không tự băm các tệp âm thanh.

## Câu hỏi kiểm trùng

| Phạm vi | Mã | Trùng theo bản cắt | Trùng theo bản đầy đủ | Có thêm ở bản đầy đủ | Khớp giữa hai độ dài ở cùng mã |
|---|---:|---:|---:|---:|---:|
| Toàn danh mục | 106.574 | 1.216 | 1.532 | 316 | 2.156 |
| Có trường giấy phép đang xét | 6.005 | 64 | 194 | 130 | 445 |

Mỗi ô trùng đếm số mã có ít nhất một mã khác cùng giá trị công bố, so với toàn danh mục. Đây không phải số cặp, số tác phẩm hay số nghệ sĩ. Số khớp giữa hai độ dài ở cùng mã không được cộng vào ô trùng. Nhóm lớn nhất chạm phạm vi trường giấy phép có 90 mã. Không đủ cơ sở xác định nguyên nhân cùng mã băm, chẳng hạn bản phát hành lặp hoặc tệp giữ chỗ. Một giá trị khác cũng không chứng minh tín hiệu khác sau khi giải mã.

## Đối chiếu ghi công

Trong 6.005 mã, 130 có một bản full khác mang trường giấy phép khác, 126 có tên bài khác, bốn có mã nghệ sĩ khác và bốn có chuỗi ghi công khác. Từng số là số mã mang cờ, các tập có thể giao nhau. Một mã chạm trường hợp bản full của mã này trùng đoạn cắt của mã khác hoặc ngược lại. Không suy ra quyền sử dụng từ bất kỳ bản còn lại trong nhóm.

Gộp cờ trùng full và trùng chéo độ dài với các cờ đã có theo bản cắt, tên và nghệ sĩ cho 212 mã. Tập mô tả có hai dấu hiệu instrumental, đồng thời thiếu trường ngôn ngữ và người viết lời, không có cờ và tên ghi công chỉ khớp một mã nghệ sĩ vẫn gồm 350 mã thuộc 29 nghệ sĩ theo ID. Không đủ bằng chứng về trạng thái giọng hát của từng cửa sổ hoặc độ độc lập giữa những người biểu diễn. Không mở dữ liệu đã khóa để tìm trùng.

## Hệ quả

Khi lập giao thức xác nhận, phải xét cả các mã nằm ngoài phạm vi giấy phép mục tiêu để không bỏ sót xung đột. Không tự giải quyết cờ bằng cách chọn phiên bản có điều khoản dễ hơn. Đối chiếu metadata chỉ bổ sung cho kiểm quyền từng bản và đối chiếu tín hiệu sau khi có một ứng viên đủ điều kiện. Hồ sơ số liệu có SHA-256 fb9b1e3cd4fbfc6e226dc2961d1713f4b599a89f1af4cd9c5c3b01f30dda624b.

## Xác minh riêng các thông báo ID3

[Mục đính chính OpenMIC](https://github.com/cosmir/openmic-2018/blob/e0c25c616558f6acc3938a383ffcdb047e9be2af/README.md#errata) nêu mười mã bản thu. [Vấn đề FMA số 27](https://github.com/mdeff/fma/issues/27) ghi nhận một số trình đọc có thể suy sai thời lượng từ bitrate. [Danh sách đính kèm](https://github.com/mdeff/fma/files/2207308/bad-fma-id3tags.txt) là các trường hợp nghi ngờ do người báo cung cấp. Không phải danh sách lỗi đã kiểm độc lập.

[Mã kiểm](../../scripts/v38/fma_id3_check.py) và [biên nhận](fma_id3_check.json) chỉ đếm giao theo mã. Danh sách ID3 có 251 mã, trong đó 90 thuộc phạm vi trường giấy phép. Mười mã trong đính chính OpenMIC không thuộc phạm vi giấy phép này. Chỉ chín mã trùng giữa hai thông báo. Không dùng hai danh sách thay cho nhau. Không cộng cơ học 90 vào 212 vì có thể giao nhau và cờ nói về các rủi ro khác nhau. Cần kiểm thời lượng thực bằng số mẫu sau giải mã khi có giao thức, không xác định mốc chỉ từ bitrate. Không xóa thẻ hay sửa nguồn.

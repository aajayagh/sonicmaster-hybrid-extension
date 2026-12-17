# R3 · Một trang lưu trữ có thể tương ứng với hai mã

**Chưa chọn Arab-Andalusian hoặc Saraga cho xác nhận.** Có một va chạm địa chỉ sau khi chuẩn hóa giao thức truy cập. Các thư mục buổi diễn và quyền cũng cần kiểm riêng từng phiên bản. [Mã kiểm](../../scripts/v38/concert_catalog.py) · [Biên nhận](concert_catalog.json) · [Nguồn](source_checks.csv).

## Arab-Andalusian

[Kho bản thu](https://zenodo.org/records/1291776) ghi nhãn CC BY-NC 4.0. [Bản metadata](https://zenodo.org/records/1299215) ghi CC BY 4.0. Không chuyển nhãn của metadata sang âm thanh. Hai lần đọc tệp metadata hết thời gian. Yêu cầu theo vùng byte trả 206, đủ 51.402 byte, MD5 trùng với bản công bố. Chỉ đọc sáu thành viên JSON trong thư mục dữ liệu chính.

- Nối hai bảng qua 164 MBID riêng biệt, khớp tiêu đề và chuyển tự theo từng mã. Có 82 giá trị tiêu đề gốc. Sáu mã cùng thiếu trường chuyển tự, liên kết kho, liên kết bản nhạc và danh sách đoạn. Các mã còn lại có 158 chuỗi địa chỉ khác nhau. Trong đó 122 bắt đầu bằng HTTPS, 22 bằng HTTP và 14 thiếu giao thức.
- Lấy đúng tên mục ở archive.org/details sau khi kiểm miền và đường dẫn, còn 157 tên. [Một mục Brihi](https://archive.org/details/BrihiOrchestra_RTM1960s_QuddamRasdDayl) xuất hiện dưới cả HTTP và HTTPS. Hai hàng có MBID khác nhau, danh sách gồm bảy và năm đoạn, mốc cuối lớn nhất lần lượt 2.632 và 2.629 giây. [Metadata lưu trữ](https://archive.org/metadata/BrihiOrchestra_RTM1960s_QuddamRasdDayl) liệt kê một MP3 gốc dài 2.630,09 giây và một Ogg sinh từ chính MP3. Trường licenseurl vắng mặt. Chưa biết hai hàng có trỏ đúng bản mong muốn hoặc tệp trong Zenodo có trùng với tệp tại kho này.
- 847 đoạn khớp bốn bảng mô tả theo cả UUID và nội dung. Có 100 danh sách sai thứ tự thời gian. Nếu đọc phần tử cuối thay cho mốc kết thúc lớn nhất sẽ sai ở 99 danh sách. Sau khi sắp theo thời điểm bắt đầu còn một trường hợp chồng một giây. Đây là vấn đề của chỉ mục thời gian. Không dùng mốc chú giải để suy chiều dài tệp.

Hai hàng trỏ chung tên mục cần cùng cờ kiểm nguồn. Không có bằng chứng chúng là hai nguồn độc lập. Cũng không dùng hai bản chú giải khác nhau để kết luận trùng âm thanh. Chưa lấy dữ liệu của các mục còn lại từ Internet Archive.

## Saraga

[Tài liệu gốc](https://github.com/MTG/saraga/blob/bd103295689ad11a5ed19038b7469e91b5c3c124/README.md) tách dữ liệu mô tả khỏi tệp âm thanh. Đã nối commit, cây gốc, thư mục dataset, đối chiếu từng đối tượng cây với mã Git tính từ tên, kiểu, quyền và mã băm con. Hai tệp README và LICENSE khớp SHA đối tượng blob. Chỉ đếm đường dẫn và mã Git của tệp ghi checksum. Không truy cập API cần tài khoản.

| Nhánh | Thư mục buổi | Chuỗi tên sau “by” | Thư mục bài | Tệp .mp3.md5 | Thư mục có checksum nhiều đường |
|---|---:|---:|---:|---:|---:|
| Carnatic | 26 | 24 | 251 | 249 | 168 |
| Hindustani | 36 | 11 | 108 | 108 | 0 |

Có 357 mã Git riêng cho tệp checksum bản phối. Hai thư mục Carnatic có JSON và thiếu tệp .mp3.md5. Cùng một thư mục buổi có thể chứa tới 18 bài ở Carnatic hoặc 15 bài ở Hindustani. Không coi tên tệp là bằng chứng có bản ghi, tên sau “by” là định danh duy nhất hay 359 thư mục bài là 359 buổi diễn độc lập.

[Tệp LICENSE tại commit](https://github.com/MTG/saraga/blob/bd103295689ad11a5ed19038b7469e91b5c3c124/LICENSE.md) ghi CC BY-NC 4.0 cho âm thanh và chú giải. [Zenodo 1.5](https://zenodo.org/records/4301737) cùng [DataCite](https://api.datacite.org/dois/10.5281/zenodo.4301737) ghi CC BY-NC-SA 4.0. Chưa nối từng tệp giữa hai bản phát hành. Không tự chọn nhãn thuận lợi hơn. Các bước này chưa xác nhận stereo, quyền từng bản, quyền dùng trên hạ tầng hoặc trùng âm thanh với dữ liệu cũ. Không mở bản ghi, lấy mẫu hay sinh suy hao.

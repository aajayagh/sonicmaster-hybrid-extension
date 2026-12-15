# Phản biện trước phép đo R20

**Chỉ time20 có thể được đề cử.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r20/protocol.json) · [lập luận](../../learn/v38_24_time.md) · [bộ dự báo](../../scripts/v38/method20.py) · [học](../../scripts/v38/train20.py) · [xuất dạng sóng](../../scripts/v38/render20.py) · [tổng hợp](../../scripts/v38/summary20.py). Chưa có dữ liệu chất lượng R17 hoặc R18 đã gộp khi viết thiết kế này.

## Giả thuyết thay đổi điều gì?

[R16](SELF_REVIEW_R16.md) hướng tới mức phổ tương đối so với công suất rộng dải. Ở đây mỗi dải có một phân bố trên trục thời gian. Hai bài có mức chung khác nhau vẫn có thể cho cùng đích. Bộ học chỉ dùng hai quan sát đầu vào và dự báo cách chia năng lượng theo thời gian. Bình phương khoảng cách Hellinger của các phân bố là mục tiêu huấn luyện. Tín hiệu sạch chỉ lập đích trên train. Không có dự đoán PQ, nhãn suy hao, định danh, kết quả bỏ nguồn hoặc thống kê lỗi theo bài trong mô hình.

**Phép thử cơ chế.** Hệ số thực dương dùng chung cho hai kênh. Chuẩn hóa cuối đưa tổng bình phương mô đun ở từng bin FFT về mức trước chỉnh trên toàn bộ đoạn. Cách làm này có thể giữ cả lỗi màu phổ của tín hiệu nền. Nó không đảm bảo cấu trúc stereo, màu phổ hoặc chất lượng sau chồng khung và lượng tử hóa. Kiểm sai số năng lượng từng bin cho mọi đoạn có chuẩn hóa trước phép biến đổi ngược. Giữ nguyên mọi kiểm tra trên tệp xuất sau cùng.

| Hệ | Phép thử | Cách diễn giải thận trọng |
|---|---|---|
| free20 | Cùng bộ dự báo, bỏ bước bảo toàn | Chỉ ghi lợi ích SSIM riêng nếu ứng viên qua tiêu chí chính và đầu dưới khoảng ghép trực tiếp dương. |
| input20 và teacher20 | Học lại với hai bản sao của cùng quan sát | Chỉ giới hạn thông tin của mạng điều chỉnh. Đầu ra nền vẫn dùng hai tín hiệu. |
| mean20 | Trung bình hình học chuẩn hóa không học | Muốn quy lợi ích riêng cho học phải qua tiêu chí chính và có cận SSIM ghép với mean20 dương. |
| paired | Không chỉnh thêm trên bộ R13 | Tách thay đổi so với chính tín hiệu nền. |

## Phản biện về nguồn và tiêu chí

1. Học trên 420 bản thu, 2.940 đoạn 5 giây. Chỉ chuẩn hóa trong từng đoạn. Độ dài khi suy luận khác lúc học nên không mặc định phân bố ổn định. Dải gần im lặng dùng sàn cố định trước khi lấy log. Hệ số có thể lớn hơn giới hạn lệnh ban đầu sau chuẩn hóa. Phải kiểm số hữu hạn, tệp PCM, phổ và mọi cổng.
2. [R19](SELF_REVIEW_R19.md) là phân tích hậu kiểm. Không lấy lỗi có trọng số cao để xây luật nhánh hoặc sửa riêng một đoạn. Phải giữ toàn bộ nguồn, cả khi phép bỏ nguồn đảo quyết định. Không chọn bằng độ nhạy.
3. So với tất cả 178 đối chứng, trong đó 174 hệ từ R18 và bốn phép thử trên. Giữ nguyên mỗi ngưỡng và 10.000 lượt ghép. Không bỏ đối chứng trượt thuộc tính. Thất bại thì đóng hướng, không đổi hằng số. Các khoảng cơ chế đều danh nghĩa. Nếu ứng viên đạt, ưu tiên xem xét R17 rồi R18 và thực hiện R6 trước R3.
4. [Kiểm cấu trúc](../../scripts/v38/test_r20_contract.py) kiểm các phụ thuộc, dãy tham số, đầu vào và quyền dự kiến. Mọi phép đo thật chạy trên Kaggle. Cần ghi cả thất bại. Chi phí dự kiến 1–6 giờ GPU cộng dồn và 7–20 giờ CPU, giới hạn lần lượt 12 và 40. Đóng quyền ngay sau khi thu đủ phần việc của từng tài khoản.

# Kiểm trước phép chiếu giữ ma trận stereo

**Chỉ kiểm số học trên hệ số phức tự dựng.** Không có nhạc, nhãn, mã mẫu, mô hình, kho đầu vào, phiên nguồn hoặc quyền đọc mới. [Căn cứ và suy luận](../../learn/v38_41_covariance_gain.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen15/protocol.json) · [Hàm chiếu](../../scripts/v38/covariance_gain.py) · [Bộ kiểm](../../scripts/v38/screen15_worker.py) · [Đối chiếu](../../scripts/v38/screen15_audit.py).

## Vì sao có thể sai ngay cả khi dùng mặt nạ chung?

Tỷ số hai kênh trong từng ô không quyết định ma trận chuẩn hóa của cả dải khi năng lượng các ô thay đổi. Kiểm ma trận sau khi áp hệ số trên hai kênh phức. Sai dấu phần ảo có thể khó phát hiện nếu chỉ thử tín hiệu thực. Bao gồm tín hiệu vuông pha, dữ liệu phức tổng quát, hoán vị kênh, mức thay đổi và tín hiệu gần mono.

## Đối chiếu nào độc lập?

Bên chính dùng SVD trên ba tọa độ đã trừ trung bình rồi tìm hệ số co bằng cực trị. Bên kiểm dùng bốn thành phần Hermite chưa trừ trung bình, nghiệm QR có chọn trụ và chia đôi. Cả hai có thể cùng sai về công thức, nên còn kiểm trực tiếp vết và ma trận khi nhân căn hệ số. Trường hợp bốn ô có ba ô trái và một ô phải, công suất lần lượt nhận biên trên, dưới, dưới và trên. Ở nhóm bên trái, độ lệch lớn nhất bằng hai phần ba độ rộng hộp. Khoảng dư của trung bình chung bằng một nửa độ rộng. Tỷ số cho hệ số co đúng 0,75. Nghiệm hằng không qua kiểm độ phân tán. Trả nguyên đề xuất cũng không qua kiểm độ thay đổi cho ba ca đã khóa.

## Giới hạn và quyết định

Một CPU tối đa một giờ. Kiểm 15 trường hợp và 8 đầu vào không hợp lệ. Sai lệch tối đa cho các phép so double là 1e-8, sau ép hệ số biên độ về float32 là 1e-6. Bất kỳ lỗi nào cũng chặn hướng này cho đến khi đối chiếu nguyên nhân. Chỉ tính số trên Kaggle sau xác minh đăng ký đã đẩy. Kết quả đạt cũng chưa kiểm tổng hợp ngược, chuẩn hóa toàn bản, PCM24, quan hệ tri giác hoặc chất lượng của ma trận nền. Nếu nghiên cứu tiếp trên nhạc, cần đăng ký mới với A0, M0-PCM24, đường biên đối chứng cùng PQ, bản chưa chiếu, hệ số hằng theo dải và phân tích riêng sau tổng hợp. Không đổi R23.

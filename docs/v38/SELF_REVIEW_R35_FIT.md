# R35 · Phản biện riêng phép học

**Đã học xong hai hồi quy dùng chung dữ liệu. Chưa có bằng chứng rằng chúng cải thiện phục hồi.** [Thiết kế](SELF_REVIEW_R35_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r35/protocol.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r35/training.json) · [Mã học](../../scripts/v38/train35.py) · [Mã suy luận](../../scripts/v38/method35.py)

## Đơn vị học là gì?

Đối chiếu danh sách của [bộ đọc](../../scripts/v38/train16.py) với chi tiết gói tại cfd2162. Phần học gồm 420 bản thuộc phần tách từ validation của SonicMaster. Mỗi bản dùng bảy đầu vào suy hao và một đoạn sạch dùng lại. Không coi 2.940 cặp hay 1.267.140 khung mỗi dải là số bản độc lập. Bộ đọc kiểm tập 80 bản rời phần học và băm từng tệp. Mã nguồn và mã đoạn chỉ dùng để kiểm tách tập, tìm tệp và sắp thứ tự. Hồi quy nhận đặc trưng từ X và đầu ra teacher có prompt. Không nhận nhãn suy hao hoặc điểm PQ. Đích là phần chênh cân bằng ngắn hạn của bản sạch so với trung bình hai đầu vào.

## Có học đúng hai mô hình?

Trên 64 dải, cùng một lượt cộng dồn ma trận bằng số thực 64 bit. Các quan sát và tích chéo ban đầu được tính bằng số thực 32 bit. Hệ cộng dùng chín cột đầu. Hệ đầy đủ thêm 16 tích chéo. Cả hai phạt các hệ số dốc ở mức 0,001. Không phạt hệ số chặn. Nghiệm xác định theo thứ tự đầu vào, không có seed huấn luyện. Seed 42 của phần đánh giá tách biệt.

- Sai số tuyệt đối lớn nhất của hai hệ phương trình lần lượt là 6.245e-17 và 9.02056e-17, thấp hơn mốc 1e−9. Đây là kiểm nghiệm số của bộ giải, chưa kiểm sai số dự báo trên nguồn mới.
- Bộ kiểm cột, đích và tính lồng nhau sau khi đặt 16 trọng số bằng không chạy trên lô cuối. Nạp lại cho dự đoán trùng chính xác trên lô này. Không suy ra tính đồng nhất giữa phần cứng hay sự ổn định của từng hệ số. Các thử nghiệm tín hiệu suy biến được thực hiện trong phiên học trên Kaggle.
- Kiểm độc lập cấu trúc tệp hệ số, kích thước và tính hữu hạn, đối chiếu SHA-256 `e2f2e1de7387d342c37fc9380bce7ad3d7c66c454fec4f4d776dc97ec10a230b` với cả ba gói dựng. mean35 dùng cùng gói nhưng không dùng hệ số học. Kho 14232926 vẫn riêng tư và không có cộng tác viên khi cấp và sau thu. Không mở quyền. Thời gian trong mã học 669,835896 giây CPU, không tính chờ, khởi động hay truyền tệp.

## Phép học chưa trả lời điều gì?

Giảm lỗi cân bằng khung ngắn có thể đi ngược SSIM, thuộc tính clip hoặc PQ. Dải rất nhỏ có thể quyết định độ lớn của trung bình sai số. Độ dài đoạn đánh giá khác phần học. Cân bằng dự đoán bị chặn trước tổng hợp và có thể thay đổi khi xuất PCM24. Muốn phát biểu về tích chéo, phải xem cận trên ghép của sai số cân bằng share35 trừ linear35 theo quy tắc đã khóa. Đó là kiểm tra mô tả. Chỉ share35 được xét bằng cả ngưỡng điểm và cận cùng PQ trước 210 đối chứng. Không dùng tiến độ, điểm đơn lẻ hoặc điều kiện mô tả để thay ứng viên.

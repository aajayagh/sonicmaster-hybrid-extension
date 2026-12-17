# Phản biện riêng trước khi đăng ký R36

**Ý kiến thẩm định.** Có thể thử trên tập phát triển. Chưa có bằng chứng đề cử, chưa có kết quả R35 để xếp hạng. Mọi đối chứng R35 sẽ được đưa vào phép gộp bất kể kết quả. Không điều chỉnh R36 theo chúng.

## Giả thuyết chịu được phép bác bỏ nào?

Các lần dự đoán sau đổi dấu và đổi kênh có thể cùng mang sai lệch của một mạng. Khi cả bốn phần dư giống nhau, hệ số bằng một dù đầu ra sai. Nếu chỉ một nhánh thay đổi thì hệ số bằng không. Với bốn phần dư cùng hướng và độ dài tỉ lệ 1, 1, 1, 2 thì hệ số chỉ bằng 6/7. Đây là thống kê tích chéo có chuẩn hóa theo năng lượng. Không diễn giải là độ tin cậy của mạng. [Ghi chép và nguồn](../../learn/v38_58_view_agreement.md).

Phần dư điều khiển lấy từ M0 trong khi cập nhật áp dụng cho free29, vốn đã qua biến đổi phổ và cân bằng mức. Nếu độ nhất trí không đi cùng lợi ích của cập nhật thì agree36 có thể bỏ đúng những hiệu chỉnh quan trọng. So với uniform36 ở cùng tổng năng lượng hiệu chỉnh, khoảng tin cậy của hiệu sai số chuẩn hóa cho phép kiểm tra một hệ quả cụ thể. Ngay cả khi khoảng này hoàn toàn âm vẫn chưa suy ra ưu thế cảm nhận hay thắng ở cùng PQ. Không được dùng chẩn đoán này để chọn phương án.

## Những lỗi kỹ thuật có thể đảo kết luận

1. [R15](../../scripts/v38/views15.py) đã hoàn nguyên đầu ra. [R17](../../scripts/v38/render17.py) giải nén ở dạng mẫu × kênh. Không đảo lại lần hai. Đầu vào và A0 ra khỏi read_pair ở dạng kênh × mẫu, phải chuyển vị. [Mã dựng](../../scripts/v38/render36.py) kiểm thứ tự neg, lr, neglr và SHA riêng từng bản.
2. Tổng 2.580 khối dài 512 mẫu, đệm hai khối rỗng mỗi đầu rồi cộng bốn khối liền nhau cho 2.581 nút. Cửa sổ biên chỉ lấy các mẫu còn trong đoạn. Điểm cuối hỗ trợ nội suy, không sinh thêm mẫu. Kiểm ba tích vô hướng trực tiếp và tám đoạn kiểm đồng nhất trên mỗi phiên. Các phép thử số này chỉ chạy trên Kaggle sau đăng ký.
3. Với E bằng 0, hệ số bằng 0. Khi thay đổi free29 bằng 0, hằng số bằng 0. Trước ép kiểu, tổng bình phương cập nhật của hai phương án phải bằng nhau trên **mỗi** đoạn, kể cả hai trường hợp trên. [Bộ gộp](../../scripts/v38/summary36.py) kiểm cả năng lượng thực, đại lượng đích, hệ số và số cửa sổ triệt tiêu. Sau xuất có thể có lượng tử hóa và cắt đỉnh, cần báo riêng.
4. Cùng năng lượng cập nhật vẫn có thể khác mức tín hiệu hoặc PQ. So sánh trên biên cùng PQ phải chứa uniform36, toàn bộ 211 hệ lịch sử và phải tính lại mỗi lượt ghép theo nguồn. Nếu R35 thiếu đầu ra hoặc chưa có biên nhận và phản biện trên origin, chưa được gộp R36. Không dùng biên rút gọn. Kiểm miền ghép được riêng với việc biên đi lên.

## Đánh giá như phản biện ICME

Đóng góp hiện là một giả thuyết nhỏ sau nhiều lần xem cùng tập phát triển. Không có dữ liệu xác nhận mới, không suy ra độc lập từ bốn lượt cùng mạng. Rủi ro thích nghi trên Val vẫn còn sau đăng ký. Giữ nguyên mọi ngưỡng, giữ từng nguồn, chỉ xét agree36 sau share35, không chọn uniform36. Trượt bất kỳ điều kiện chính nào thì đóng cách điều tiết này. Nếu qua, kiểm lại từng điểm, trật tự quyết định, quyền và trùng nguồn trước R3. Chưa có lý do nâng đánh giá bản thảo.

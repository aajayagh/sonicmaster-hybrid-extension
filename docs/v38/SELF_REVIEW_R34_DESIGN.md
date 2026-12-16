# R34 · Phản biện riêng trước khi đo trên bản thu

**Chấp nhận một phép thử phát triển. Chưa có kết luận về chất lượng.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r34/protocol.json) · [Suy dẫn](../../learn/v38_49_local_stereo.md) · [Bài kiểm kỹ thuật](SELF_REVIEW_SCREEN20.md) · [Phép chiếu](../../scripts/v38/lapped34.py) · [Bộ dựng](../../scripts/v38/method34.py) · [Phép so](../../scripts/v38/summary34.py)

## Vì sao cần đo ở miền thời gian?

Ở [R29](SELF_REVIEW_R29.md), giữ ma trận phổ theo dải đã giảm chuyển dịch so với nền. Sai số so với bản sạch lại tăng, cả với ma trận và độ rộng. Một ma trận trên cả đoạn không cho biết quan hệ hai kênh lúc âm xuất hiện và lúc tắt. Sau tổng hợp chồng khung, các ma trận ấn định trên phổ cũng có thể thay đổi. Kiểm lần này giữ riêng từng mômen trên sóng trước PCM. Dự đoán có thể bác bỏ là giảm thay đổi mức và quan hệ hai kênh tại biên thời gian ngắn sẽ giúp tăng SSIM ở cùng PQ mà vẫn đạt mọi ngưỡng của nhóm.

[R23](SELF_REVIEW_R23.md) giữ hai trung bình công suất trong từng khung trên một nền khác. [R32](SELF_REVIEW_R32_DESIGN.md) thay pha trong khi giữ độ lớn trước tổng hợp. Ở đây cố định toàn bộ đề xuất liên tục free29, dùng b100k5 xác định mômen đích. Hai hệ đó và mọi đầu ra R32 đều có trong so sánh. Chọn cùng đề xuất vì có cả mã băm từng đoạn lẫn kết quả cũ, cho phép tách tác động của bước trên sóng khỏi thay đổi cách dự báo mức. Không chọn thời điểm, bài hay ngưỡng theo một nguồn. Chưa có kết quả tổng hợp R32.

## Chứng cứ nào sẽ làm đổi cách hiểu?

| Hệ | Đại lượng giữ | Phép so |
|---|---|---|
| free29 | Sóng đề xuất trước bước chiếu | Hiệu của cả bước xử lý mới |
| energy34 | Năng lượng theo khối sau quay | Phần đóng góp khi giữ thêm cân bằng và tích chéo |
| direct34 | Gram trên khối rời | Vai trò của cách chia khối khi cùng giữ ma trận |
| lapped34 | Gram trên khối sau quay | Ứng viên duy nhất |

Cả ba cách đều giữ tổng năng lượng của nền trước làm tròn và chặn. Ma trận theo khối chỉ được bảo đảm trong tọa độ của phép biến đổi đã dùng. Đo lại sau PCM24 trên cửa sổ Hann chồng lấn ở miền thời gian ban đầu với cả bản sạch và nền. Chỉ mô tả giảm khoảng cách tới bản sạch so với free29 khi cận trên ghép âm và không có tham chiếu sạch im hoàn toàn. Một kết quả tốt hơn với nền đi cùng kết quả xấu hơn với bản sạch sẽ lặp lại giới hạn của R29. Không suy từ Gram ra tương quan có trễ, độ phẳng phổ, giảm sai số thuộc tính clip, giảm tiếng nổ ở biên hoặc sở thích người nghe. Không có nhánh năng lượng trên khối rời nên không ước lượng tương tác đầy đủ.

## Có cách nào vô tình dùng điểm để chọn?

- 43 ứng viên đã có quyết định. Đề xuất phát triển cùng dữ liệu có thể thích nghi với Val. Có 205 hệ lịch sử, gồm ba hệ đang triển khai ở R32. Thêm hai đối chứng tại chỗ. Bắt buộc cả ngưỡng điểm và cận dưới dương so với 207 đối chứng, ít nhất 9.500 lần có miền và điểm thực có nghiệm. Tính lại hỗn hợp, tỷ số, FAD gộp và hiệu trong 10.000 lần lấy lại theo bản, seed 42. Không bỏ bản nào. Chỉ mô tả các chỉ số phụ. Không chọn thay bằng đối chứng.
- Ba phiên CPU riêng tư có thể khởi chạy sau khi xác minh đăng ký. Cần đủ 560 mã của b100k5 và 560 mã free29 trong từng phiên trước khi chấm. Kiểm sai số năng lượng, Gram, mục tiêu cực trị, trường hợp suy biến và tám phép đồng nhất. Giữ nguyên bộ giải screen20, chỉ đổi đường dẫn thực thi. Phép thử gói đã phát hiện thiếu một phụ thuộc gián tiếp của method32 và đã bổ sung trước khi đăng ký.
- Khâu gộp thứ tư chỉ chạy trên cùng tài khoản khi có kết quả, biên nhận, tự phản biện và kiểm tra R32 trên Git. Dùng lại hai kho số riêng, không tạo quyền đọc. Giới hạn 18 giờ CPU cộng dồn. R32 có ưu tiên trước. Nếu ứng viên trượt, đóng hướng này. Nếu đạt, cần phản biện và phép xác nhận mới độc lập. Không thay điều kiện dừng R6.

# R35 · Phản biện riêng trước khi học tỷ lệ mid/side

**Cho phép một thử nghiệm phát triển với một ứng viên.** Chỉ xem xét share35 theo [đăng ký](../../artifacts/10_extension/v5/post_c3b/r35/protocol.json). [Nguồn và suy dẫn](../../learn/v38_55_clean_balance.md) · [Mô hình](../../scripts/v38/method35.py) · [Học](../../scripts/v38/train35.py) · [Dựng](../../scripts/v38/render35.py) · [Gộp](../../scripts/v38/summary35.py)

## Vì sao dùng một đích khác?

[R34](SELF_REVIEW_R34.md) làm mômen gần nền hơn trong khi sai số với bản sạch tăng. R16 chỉ dự đoán tổng mức. Hai kênh trái và phải có thể có cùng tổng công suất nhưng khác tương quan. R35 dùng đích là log tỷ số công suất giữa tổng và hiệu hai kênh của bản sạch, với mức sàn và biên hữu hạn. Giả thuyết cơ chế là độ tin cậy của cân bằng quan sát được thay đổi theo mức tín hiệu. Các tích chéo cho phép độ dốc theo cân bằng thay đổi tuyến tính theo mức mà không tăng ngữ cảnh. Một hệ số phạt cố định tránh chọn trên Val. Không có bằng chứng rằng hệ số đó tối ưu. Hồi quy ridge, phép đổi tọa độ và bảo toàn năng lượng đều đã quen thuộc.

| Hệ | Phép so với share35 | Giới hạn suy luận |
|---|---|---|
| free29 | Tác dụng của toàn bộ bước phân bổ | Có cả ảnh hưởng của giới hạn dB và làm trơn |
| mean35 | Dùng trung điểm của hai quan sát | Không tách riêng từng quan sát |
| linear35 | Loại 16 tích chéo, giữ chín hệ số trên mỗi dải và cùng hệ số phạt | Số bậc tự do cũng thay đổi |

Hồi quy dùng 420 bản với bảy đoạn đã cố định mỗi bản. 431 khung trong mỗi đoạn phụ thuộc nhau. Đơn vị suy luận ở phần đánh giá là bản thu. Chỉ nhận X và teacher khi dự báo, có kiểm mã băm tách tập và từng tệp. Teacher có prompt. Bộ chấm giữ nhãn, hàm xử lý không nhận nhãn. Dữ liệu ngoài, hai tập khóa và các điểm PQ đều nằm ngoài phép học. Khác biệt giữa đoạn học năm giây và đoạn đánh giá dài hơn, sàn năng lượng, nguồn đơn kênh và tương quan đổi theo thể loại đều có thể gây thất bại.

## Kết quả nào bác bỏ phương án?

- Với đủ 80 bản và 560 đoạn, giữ PQ ≥ A0 − 0,05, SSIM ≥ A0 + 0,12, KL × 1000 ≤ 1,05 lần A0 và mọi tỷ số đủ mười đoạn ≤ 0,05. Kiểm cả A0 và M0-PCM24. Ghép cùng PQ trên 208 hệ cũ và hai đối chứng mới, có nghiệm ở điểm, ít nhất 9.500 trong 10.000 lượt có nghiệm và phân vị 2,5% dương sau khi gán −2 cho lượt thiếu nghiệm. Seed 42. Tính lại các tỷ số, hỗn hợp và FAD gộp từng lượt. Kiểm riêng từng lần bỏ bản, giữ tất cả ở kết luận chính.
- Tách sự mở rộng miền ghép khỏi việc tăng SSIM của đối chứng khi đã ghép được. Dựng lại biên trên bằng thuật toán thứ hai ở điểm, từng lượt ghép và từng lần bỏ bản. Kiểm cả đổi dấu với biên số học 10⁻⁹. Không dùng số lần đổi dấu cho quyết định. Khoảng tin cậy phát triển chưa tính toàn bộ sự thích nghi sau 45 ứng viên.
- Đo sai số cân bằng và độ rộng với bản sạch sau PCM24. Tỷ số ở các ô phổ được điều khiển trước bước tổng hợp. Không bảo đảm giữ công suất trên dạng sóng. Số mẫu vượt biên tách khỏi tỷ số lỗi thuộc tính clip. Kiểm riêng hiệu share35 trừ linear35 theo [quy tắc mô tả](../../learn/v38_55_clean_balance.md). Không đánh đồng thay đổi cân bằng với ưu thế SSIM, khôi phục ý đồ phối nhạc hay sở thích người nghe.

## Tính toàn vẹn và chi phí

Chỉ cấp trên tài khoản chính sau khi kiểm mã nguồn đăng ký trên origin. Một CPU học hai hồi quy trong cùng lượt đọc. Kiểm thứ tự cột và đích, hệ phương trình, nghiệm khi đặt hệ số tương tác bằng không, nạp lại và các trường hợp suy biến. Ba CPU riêng cùng đọc một bộ hệ số, dựng lại 560 mã b100k5 và 560 mã free29 mỗi phiên trước khi chấm. Gộp một lần với hai kho số và sáu đầu ra riêng tư. Tối đa 24 giờ CPU cộng dồn, từng phiên dưới 12 giờ. Không cấp quyền đọc hoặc tạo kho mới. [Các ca giả lập](../../scripts/v38/test_r35_contract.py) kiểm đóng gói và thứ tự cấp. Chúng chưa chứng minh một phiên thật hoạt động.

Nếu trượt một trong hai điều kiện, đóng hướng, không thay cách phạt, chọn đối chứng, đổi nguồn hay thử lại. Nếu qua, phải tự phản biện riêng và đăng ký R3 mới trước khi sinh. Chưa có xác nhận độc lập hoặc cấu hình cuối.

# Phản biện thiết kế R16 trước huấn luyện

**Chỉ cho phép kiểm phát triển.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) · [Căn cứ](../../learn/v38_19_quantile.md) · [Học](../../scripts/v38/train16.py) · [Suy luận](../../scripts/v38/method16.py) · [Kiểm cấu trúc](../../scripts/v38/test_r16_contract.py). Thiết kế không sử dụng điểm R15. Khi kiểm, R15 vẫn đang tạo dự đoán mới. Chưa chạy mạng hay ước lượng điểm R16.

## Giả thuyết nào thực sự được thử?

- R13 cho thấy lợi ích khi sửa mức phổ nhưng chưa chứng minh được lợi ích của chọn đoạn. Cả hai ứng viên R16 sửa trên mọi đoạn. Kể cả khi một ứng viên qua biên, điều đó chưa chứng minh bộ chọn theo đoạn có ích.
- Đầu ra nền luôn là paired của R13. Hai mạng một đầu vào chỉ bỏ thông tin trong mạng dự báo mức sạch. Không thể dùng chúng để khẳng định toàn đường xử lý chỉ dùng một tín hiệu. Tất cả phương án đều cần teacher.
- Đối chứng độ rộng cố định lấy trung bình theo thời gian riêng cho mỗi phía, mỗi dải và mỗi đoạn. Nó kiểm sự thay đổi độ rộng tại từng thời điểm, không cố định độ rộng trên tập. Để quy hiệu quả cho độ rộng thích nghi cần qua cả điều kiện chính và các phép so trực tiếp đã đăng ký. Nếu chỉ trung vị đạt, không gọi khoảng là đóng góp đã kiểm chứng.
- Ba mạng học cùng số tham số, thứ tự dữ liệu và số bước. Không có tìm kiếm epoch, hạt giống hay độ rộng theo Val. Học ba phân vị chưa chứng minh tần suất bao phủ. Thao tác STFT rồi khôi phục có thể đưa mức ra ngoài khoảng. Chỉ mô tả lệnh thay đổi mức, không bảo đảm hậu nghiệm về tín hiệu cuối.

## Kiểm rò rỉ và vận hành

1. Gói học có năm tệp đầu vào ngoài bản kê khóa. Cùng split 420 nguồn học và 80 nguồn đánh giá. Mỗi nguồn học có đủ bảy crop 5 giây. Kiểm SHA của dữ liệu và tệp từng crop. Dữ liệu gốc chứa cả phần đánh giá, nên quyền đọc được giới hạn theo thời gian. Mã huấn luyện chỉ đi qua train_rows và kiểm trọn tập mã trước khi mở từng tệp. Không nạp val_rows, PQ hoặc nhãn suy hao. Ở triển khai, M0 và paired vẫn giữ nguyên lịch sử đã công bố.
2. Trước khi cấp quyền, API xác nhận bộ crop 14232926 ở chế độ riêng, không cộng tác viên, cả hai người đọc dự kiến đều bị từ chối 403. Cả hai tài khoản có trạng thái READY và qua bootstrap. Phải kiểm lại quota, phiên khác và LEASE trước từng lần gửi. Dùng đúng READER tạm thời, kiểm lại 403 hoặc 404 sau khi thu từng nhóm. Không gửi mô hình lên Git. Bộ FAD tách hoàn toàn khỏi quyền đọc crop.
3. Kiểm tĩnh có 17 phiên, ba GPU trên hai tài khoản ngoài R15, năm kết xuất và tám phần FAD, một phiên gộp. Gói gộp thêm một dataset riêng, không tăng số kernel được gắn so với R15. Chỉ được dùng gói R15 đã kiểm thành công, phải đối chiếu SHA kết quả và toàn bộ 159 hệ. Không giảm số đối chứng nếu có lỗi. Không gửi trùng để xử lý một lỗi mạng.
4. Cỡ lô, số khung, số tham số, danh sách mã và phụ thuộc khớp ở cấp mã. Vẫn phải xác nhận thực tế trên Kaggle phiên bản torch, tính tất định, VRAM, trọng số, thứ tự mẫu, mức sửa khi lệnh bằng 0, SHA từng tín hiệu nền, tên tệp và độ trôi của đối chứng. Các phép kiểm tĩnh không cho biết mô hình có hội tụ hoặc có cải thiện.

## Luật giữ nguyên

So từng ứng viên với 162 đối chứng gồm toàn bộ 159 hệ của R15, hai bộ dự báo khuyết một đầu vào và đối chứng độ rộng trung bình. Giữ cả 80 nguồn khi tính điểm, 10.000 lần bootstrap ghép theo nguồn, seed 42, KTC 95%, kiểm bỏ từng nguồn. Cần đủ mọi cổng đúng của nhóm, điểm có miền và ít nhất 9.500 lần có miền, cận dưới ở mức 0,0125 phải dương. Điểm thiếu miền nhận −2 khi tính cận. Không hạ ngưỡng, không lấy đối chứng làm ứng viên. Nếu R15 có ứng viên đạt, ưu tiên xác nhận ứng viên đã chốt theo R15. Không thi chọn giữa các vòng bằng tập mới.

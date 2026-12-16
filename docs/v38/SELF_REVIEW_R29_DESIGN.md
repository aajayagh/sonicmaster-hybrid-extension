# R29 · Phân bổ công suất trong từng dải stereo

**Kết luận thiết kế.** Có thể thử một ứng viên trên Val sau khi xác minh đăng ký và ưu tiên các phiên R23. Chưa có điểm R29, chưa chọn V5. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r29/protocol.json) · [Cơ sở](../../learn/v38_41_covariance_gain.md) · [Mã xử lý](../../scripts/v38/method29.py) · [Phép so](../../scripts/v38/summary29.py).

## Điều gì phân biệt giả thuyết này với đổi mức tác động?

[R16](SELF_REVIEW_R16.md) vượt biên ở cùng PQ nhưng không đạt trọn bộ ngưỡng. [R17](SELF_REVIEW_R17.md) cho thấy cải thiện quan hệ hai kênh chưa đủ để vượt biên. R29 cố định nền b100k5 của R17, dùng mạng fitboth và lệnh khoảng của h100k5. Mỗi hệ nhận cùng đề xuất năng lượng dải. free29 dùng nguyên đề xuất từng ô, flat29 dùng một hệ số cho cả dải, project29 chiếu phần biến thiên ra khỏi ba hướng thay đổi ma trận rồi co về trung bình nếu chạm biên. Không huấn luyện hoặc chọn tham số theo đoạn. Đầu vào teacher vẫn có prompt. Không tuyên bố toàn bộ chuỗi không dùng nhãn.

Nếu project29 chỉ hơn nhờ điểm vận hành hoặc do hiệu ứng thông thường của làm phẳng, biên có cả free29 và flat29 có thể bác bỏ kết luận. Một kết quả dương ở đây cũng chưa chứng minh nhân quả hoặc mức ưa thích của người nghe.

## Phép chiếu có bảo đảm ảnh stereo tốt hơn không?

Không. [screen15](SELF_REVIEW_SCREEN15.md) kiểm đại số, [screen16](SELF_REVIEW_SCREEN16.md) kiểm tổng hợp và PCM24 trên dữ liệu dựng. Ma trận chuẩn hóa là mô tả chung cho từng dải trên cả đoạn. Dịch chuyển cục bộ vẫn có thể xảy ra và nền cũng có thể sai. Biến đổi ngược, khớp RMS, cắt đỉnh và ghi tệp có thể làm mất đẳng thức. So khoảng cách sau xuất với b100k5 tách khỏi sai số so với tham chiếu sạch. Chỉ mô tả giảm dịch chuyển so với free29 nếu cận trên của hiệu âm. Hệ số co chỉ mô tả bước giới hạn sau phép chiếu, không đo phần biến thiên ban đầu được giữ. Số mẫu vượt biên cũng khác tỷ số thuộc tính clip.

## Có sửa thiết kế theo kết quả khác đang chạy không?

Không dùng điểm riêng của R23. Có 190 hệ đã hoàn thành ở thời điểm định thiết kế, gồm 184 hệ đến P, đầu vào X, ba hệ R26 và hai luật R28. Tính cả free29 và flat29 có 192 đối chứng, trong đó có A0, M0 và cả các hệ trượt ngưỡng. Giữ trọn 139 luật chọn với A0 và hai luật chọn giữa hai đầu ra R16. Mặt nạ lịch sử chỉ thuộc Val. R23 đã đăng ký riêng và chưa có kết quả gộp. Không tuyên bố thắng các hệ chưa được so. R23 có ưu tiên trước R29 và phải được giải quyết trước khi xem xét đề cử.

## Có thể kiểm chứng bằng gì?

1. Kiểm mã R15, bảng kê 560 đầu ra b100k5, mạng R16, mô hình R13, phiên bản phần mềm, thứ tự nguồn và điều kiện 80 × 7. [Mã dựng](../../scripts/v38/render29.py) kiểm cả 560 SHA nền và ba bộ SHA xuất trước chấm. Nếu lệch phải giữ biên nhận. Kiểm tám đoạn đồng nhất, biên ±4 dB, năng lượng và ma trận. Cửa sổ 2.048 mẫu, bước 512, căn giữa nên độ dài 1.320.960 tạo 2.581 khung và 1.025 tần số.
2. [Kiểm lịch sử](../../scripts/v38/history29.py) nối R25 với R21, R26 và R28. Một gói riêng tư chỉ chứa số liệu và embedding không mã bản ghi, không có tệp ghi âm hoặc trọng số. Chủ gói cũng chạy tổng hợp. Đối chiếu hai kho không cộng tác viên, 190 điểm PQ và SSIM, chỉ số bổ sung của năm mốc, 15 thuộc tính và các mã băm. Tối đa hai phiên CPU trong 12 giờ cộng dồn. Không tạo READER.
3. Dùng 10.000 lượt ghép theo bản thu, seed 42, giữ toàn bộ nguồn trong điểm chính. Tính FAD trên embedding gộp rồi lấy hiệu từng lượt. Tính lại tỷ số thuộc tính. Ghi độ nhạy bỏ từng bản. Nhóm có tiếng vang chỉ mô tả. Tối ưu lại hỗn hợp hai đối chứng cùng PQ từng lượt. Phải có điểm khớp, ít nhất 9.500 lượt có hỗ trợ và cận dưới dương khi thay lượt thiếu bằng −2. Không suy rộng mức bao phủ danh nghĩa qua các vòng đã thử.
4. Chỉ xét project29 nếu đồng thời đạt ΔPQ ≥ −0,05, ΔSSIM ≥ 0,12, KL × 1.000 ≤ 1,05 lần A0 và mọi tỷ số đủ 10 mẫu ≤ 0,05. [Kiểm biên nhận](../../scripts/v38/audit29.py) tách khỏi [bảng báo cáo](../../scripts/v38/report29.py). Nếu trượt, đóng thiết kế. Nếu qua vẫn cần tự phản biện riêng và một lượt R3 trên dữ liệu mới đủ quyền. Không mở hai tập khóa.

## Phần chưa kiểm

Các [kiểm thử](../../scripts/v38/test_r29_contract.py) dùng gói dựng với dữ liệu phụ thuộc thật và gói tổng hợp có bảng kê giả định vì chưa có đầu ra R29. Chưa xác minh khả năng dựng lại 560 mã nền trên máy thực thi mới, thời lượng hoặc kết quả. 207 phương án là số đăng ký tính cả R29 khi đã đẩy, không phải số đã chấm đủ. Chưa có kết luận cho V5.

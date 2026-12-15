# Phản biện giữa kỳ bản có H và đếm đồng thời

**Dự đoán reject ở ICME.** Hai điểm mới đã rõ hơn. Một lợi thế SSIM có thể nằm hẳn dưới sàn PQ. Khi thay kênh hiệu, hai sai số có thể đổi ngược chiều trên cùng một đoạn. Kết quả vẫn chỉ thuộc một tập phát triển được dùng lại. Đây là lượt tự phản biện riêng của tác vụ chính.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn số](paper/SOURCE_MAP.md) · [H](SELF_REVIEW_R18.md) · [Tần suất](SELF_REVIEW_R22.md) · [Tính chính xác khi có lượt hòa](SELF_REVIEW_SCREEN11.md).

## Câu hỏi của phản biện

**Có phải đã đưa một điều kiện vốn dĩ không thể đạt?** Đặt 173 đối chứng trong cùng miền PQ là phép thử mạnh. Cả direct18 lẫn real18 đều trượt ngưỡng tuyệt đối. Đó là lý do phải kiểm cả thành phần hỗn hợp và điểm riêng của ứng viên. Bài không thể tuyên bố vượt phương án khả dụng ở mức PQ gần A0. Trong Bảng 4, M1 không có đối chứng cùng PQ cho H. Cận +0,000300 trong phép so đầy đủ đi cùng giảm PQ 0,1733. Mọi lần bỏ một bản thu đều giữ các lỗi PQ, clarity và stereo.

**Hai sai số có thể thay đổi ở hai nhóm khác nhau?** Bảng 34 của phụ lục xuất phát từ câu hỏi sau khi thấy hai trung bình. Trên 81 đoạn có nhãn stereo, 53 cùng giảm lỗi độ rộng và tăng lỗi ma trận. Với mức thay đổi tối thiểu ở cả hai trục, KTC đồng trọng số bản thu [0,4876, 0,7323] bao gồm một nửa. Không ngoại suy sang đa số toàn bộ 560 đoạn. Đã kiểm các cận hiển thị trong bảng bằng tích chéo nguyên. Cặp phụ có thay đổi vượt độ chính xác hiển thị không nằm trong bảng này. Giữ cả cận gốc và cận đã kiểm [ở đây](SELF_REVIEW_SCREEN11.md).

**Có thể tin vào cảm nhận stereo hoặc khả năng khái quát?** Không có bằng chứng nghe. Các đại lượng tự động không cho biết người nghe có phát hiện, thích hay không thích thay đổi. Một số bản đánh giá trùng tên nghệ sĩ với bản học. Phân tích nhiều vòng trên cùng 80 nguồn chưa loại được thiên lệch lựa chọn. Đã giới hạn kết luận ở câu hỏi đo lường. Vẫn cần xác nhận độc lập sau khi có ứng viên qua các điều kiện.

## Đối chiếu với cùng venue

Đối chiếu lại [năm bài được nhận năm 2026 và các bảng gốc](ICME_COMPARISON_UDMGQ.md). SongFormer có bằng chứng từ nguồn đánh giá khác dữ liệu học. GAANet có đối chiếu mô-đun và chi phí tính, trong khi đồng hồ worker của H còn gồm cả bộ chấm. SenSE đánh giá ở nhiều điều kiện phục hồi. AudioMoG so ở cùng ngân sách tính toán và kiểm bằng nghe. Robust Generative Audio Quality Assessment đặt trực tiếp vấn đề thay đổi miền của thước đo chất lượng. Bản H có nhiều đối chứng nội bộ ở cùng PQ, phản ví dụ đại số và phân tích ghép, nhưng thiếu dữ liệu mới để biết các phát hiện còn đúng đến đâu.

## Chấm thử theo hướng dẫn kỳ trước

| Tiêu chí tham khảo | Đánh giá | Yếu tố quyết định |
|---|---|---|
| Phù hợp | Cao | Phục hồi nhạc đa kênh và chất lượng dự đoán |
| Độ mới | Trung bình | Sự kiện đồng thời giải thích cụ thể một sai lệch đo, còn thiếu xác nhận trên nguồn khác |
| Kỹ thuật | Khá trong phạm vi Val | Rà mã băm, tách khớp PQ và cổng tuyệt đối, giới hạn của BCa gần điểm hòa |
| Đối chứng và thực nghiệm | Chưa đạt | Nhiều phương án cùng lõi, thiếu hệ khác họ và tập chưa từng xem |
| Trình bày | Khá | Có phép so trực tiếp, giải thích giới hạn, nhiều ký hiệu hệ ở trang 2 và nhiều bảng trang 5 |
| Tái lập | Khá cho báo cáo | Bảng và PDF tái lập từ Git, kiểm toàn bộ tín hiệu cần dữ liệu và tham số có quyền đọc |
| Độ tự tin | Khá | Đủ cơ sở bác đề cử H, chưa có bằng chứng ngoài miền |
| Đề xuất | Reject | Chưa đề nghị giải thưởng |

Đây là tiêu chí nội bộ dựa vào [hướng dẫn ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Lần kiểm 05:33 ngày 16/12/2026 tại [hướng dẫn 2027](https://2027.ieeeicme.org/authors/initial-author-instructions), FAQ, CFP, lịch, trang chủ và sơ đồ trang chưa xác minh được phiếu 2027 công khai. Chưa có căn cứ lập SELF_REVIEW_FINAL.

## Bản dựng

Đã xác minh 82 tệp sinh, 24 trích dẫn, tiêu đề, ẩn danh, khai báo AI và ZIP. Bản thử đầu dài bảy trang. Đã rút các đoạn mô tả phương pháp trùng với phụ lục, giữ lớp 10pt và mọi kết quả bất lợi. Đã rà ảnh sáu trang chính, 13 trang phụ lục, kiểm các trang đổi sau khi thêm khoảng ở Bảng 34. Không tràn khung. Ba lần dựng stereo-h-iso-03 đến 05 trong HOME trống cho PDF và ZIP trùng byte. Chưa kiểm trên máy thứ hai hoặc đối chiếu từng byte class với nguồn Overleaf. Xem [cách dựng](REPRODUCE.md).

Tiếp tục T và P theo thứ tự đã khóa. Không phát hành, chọn phương pháp từ phân tích phụ, hạ ngưỡng hoặc mở tập xác nhận trước khi đủ điều kiện.

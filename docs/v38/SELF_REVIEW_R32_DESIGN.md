# R32 · Phản biện riêng thiết kế một bước pha chung

**Đủ lý do cho một phép thử phát triển có đối chứng. Chưa có bằng chứng cải thiện trên nhạc.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json) · [Tiền lệ](../../learn/v38_46_spatial_phase_controls.md) · [Cách tính](../../scripts/v38/method32.py) · [Tổng hợp](../../scripts/v38/summary32.py).

## Có đang đặt tên mới cho một công thức cũ?

Cực tiểu theo góc chung có tiền lệ ở thuật toán 2 của [Deleforge và Kellermann](https://arxiv.org/pdf/1410.2430). Không tuyên bố phát minh ra phép tìm góc hay phép phân tích lại STFT. Đóng góp có thể đánh giá là tách tác động của thay pha khỏi tác động của thay mức trên một chuỗi phục hồi thật, với phương án giữ pha đã đo riêng, hai đối chứng cùng lệnh mức và một phép so ở cùng PQ. Một kết quả chỉ xác nhận đẳng thức hệ số sẽ không đủ cho bài báo.

[R16](SELF_REVIEW_R16.md), [R20](SELF_REVIEW_R20.md), [R23](SELF_REVIEW_R23.md) và [R31](SELF_REVIEW_R31_DESIGN.md) thay lệnh mức bằng các luật khác nhau. [R18](SELF_REVIEW_R18.md) trộn phức hai quan sát. [R29](SELF_REVIEW_R29_DESIGN.md) thay cách phân bổ năng lượng trong dải. Ở đây tất cả các phương án cùng độ lớn của free29 tại từng ô trước bước tổng hợp cuối. Chọn trước khi có điểm gộp R29 và R31 vì free29 giữ trực tiếp lệnh nội suy, không thêm phép chiếu theo dải. Không được đổi sang flat29, project29 hoặc mức R31 theo kết quả.

## Từng phép so loại trừ được gì?

| Đối chứng | Điểm chung | Câu hỏi |
|---|---|---|
| free29 | Chính xác đề xuất độ lớn, nền, chuẩn RMS và cách ghi PCM24 | Thay góc làm thay đổi được gì so với giữ góc? |
| mirror32 | Độ dời phức trước khi tổng hợp | Dấu của góc có quan trọng khi độ dời là như nhau? |
| separate32 | Cùng một lượt phân tích lại và giữ độ lớn | Cho phép mỗi kênh tự đổi pha có gây tổn thất sau xuất? |
| 204 đối chứng | Cùng PQ bằng hỗn hợp, gồm A0, M0, X và cả ba hệ trên | Lợi ích SSIM còn tồn tại trên đường biên đầy đủ? |

[screen18](SELF_REVIEW_SCREEN18.md) xác nhận thay đổi dạng sóng vượt sai số tái tạo trong mười ca dựng có can thiệp. Thiết kế mới giữ một lần phản hồi, không quét số lần lặp hoặc cường độ. Việc dùng lại Val, cùng teacher có prompt và cùng mạng gốc giới hạn suy luận về khả năng khái quát. Không gọi cả chuỗi là không nhãn.

## Bằng chứng nào có thể bác bỏ cách diễn giải?

Hai kênh xoay cùng góc giữ tích chéo với phổ đích trước tổng hợp. Đích chưa chắc đúng. STFT nghịch, chuẩn hóa, chặn biên và ghi tệp đều có thể thay đổi chênh pha. Chỉ diễn giải giảm chi phí chênh pha so với free29 nếu cận trên ghép âm và không có đoạn nào có tổng trọng số bằng không. Dùng trọng số của tham chiếu sạch sau khi khóa toàn bộ đầu ra. Giữ cả những đoạn có mẫu số bằng không theo quy ước đã ghi, báo số đoạn đó riêng. Chỉ số không đo độ trung thực mức và không thay thử nghe. Chênh đỉnh, độ rộng và sai số ma trận cũng chỉ để mô tả. Kết quả tốt ở một phép so phụ không mở đường đề cử.

## Kiểm trước và sau khi chạy

1. Đã kiểm gói dựng ở mức tệp, biên dịch và đối chiếu toàn bộ tệp đầu vào cũ với R29. [Bộ kiểm](../../scripts/v38/test_r32_contract.py) dùng chữ ký giả cho gói tổng hợp. Chưa kiểm số học mới trên bản thu. Mỗi CPU phải tái tạo b100k5 với 560 mã đã biết, kiểm tám ca đồng nhất, kiểm mục tiêu, công suất, tích chéo và các trường hợp pha đặc biệt. Chỉ chấm ba đầu ra mới, không chấm lại free29.
2. Kiểm đủ hai bản tái tạo free29 với mã thật của R29 trước khi gộp, kể cả nhánh chỉ xử lý một hệ. Biên nhận, kết quả và đánh giá của R29 và R31 phải có trên origin. [Bộ ghép](../../scripts/v38/stage32.py) kiểm ba bộ mã theo từng đoạn, đối chiếu chẩn đoán giữa hai CPU và giữ lại điểm gốc. Kiểm lại 202 điểm PQ và SSIM, cùng các mốc có KL, FAD và tỷ số. Chưa có các gói điểm cuối lúc viết đánh giá.
3. Hai CPU dựng trên chủ dữ liệu và một CPU tổng hợp trên chủ R25, riêng tư, không Internet, tối đa 18 giờ cộng dồn. Xác minh quota và số phiên đang hoạt động kể cả hàng đợi. Chỉ cấp sau khi hai phiên R31 và phiên R29 đã được ưu tiên, không tạo quyền đọc.
4. Chỉ common32 có thể được đề cử. Phải đạt đủ cổng điểm, khớp PQ, đủ ít nhất 9.500 lượt có hỗ trợ trong 10.000 lượt và cận quyết định dương. Lấy mẫu ghép theo bản thu với seed 42, giữ đủ bảy phiên bản mỗi nguồn. Đo FAD gộp, hiệu trong từng lượt, tính lại mọi tỷ số và xét bỏ từng bản. Không loại nguồn khỏi điểm chính. Ưu tiên project29 rồi joint31. Nếu trượt, đóng hướng một bước này. Nếu đạt, còn cần phản biện riêng và xác nhận mới trước kết luận.

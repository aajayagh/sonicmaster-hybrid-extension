# Phản biện bản thảo qua R16 · Lượt đọc riêng ngày 16/12

**Dự đoán reject ở ICME.** Tự phản biện của tác vụ chính. Tôi đọc [bài chính](paper/main.pdf) và [phụ lục](paper/supplement.pdf) đã cố định, rồi so từng yêu cầu với [nguồn số liệu](paper/SOURCE_MAP.md). Bài có một phản ví dụ đáng quan tâm cho quyết định dùng mô hình. Sức khái quát của phản ví dụ chưa rõ.

Hai lượt level-04 và level-05 cho cùng [mã kiểm](REPRODUCE.md). SHA-256 bài chính là efe4cbdf84d2cc9560536d8a4b8e3611c6cc60df239746c6dd62a90ffaab46e4, phụ lục là b40f81ea970bc1796cec5af2acf0f96c5811c2b6c41cd7a91cb0bfc33e981f4b. Đã kiểm các trang kết xuất, 125 từ trong tóm tắt, 23 mục tài liệu, sáu trang chính và tám trang phụ lục. Đã kiểm tệp lớp với bản ghim nội bộ. Chưa xác minh bản gốc trùng từng byte.

## Chấm tạm

[Dữ liệu tra cứu](source_checks.csv) có bản lưu [hướng dẫn phản biện 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Kiểm trực tiếp ngày 16/12 nhận 403 ở trang đó. [Hướng dẫn tác giả 2027](https://2027.ieeeicme.org/authors/initial-author-instructions) và [sơ đồ trang](https://2027.ieeeicme.org/sitemap.xml) trả 200 với mã băm đã lưu. Chưa tìm thấy phiếu và thang điểm của kỳ 2027. Các mức dưới đây là đánh giá nội bộ, chưa đáp ứng R6 cuối.

| Tiêu chí | Mức | Nhận xét |
|---|---|---|
| Tự tin | Khá | Kiểm được số liệu và điều kiện chọn. Chưa tái đo trên môi trường độc lập. |
| Phù hợp | Cao | Câu hỏi về lựa chọn bộ xử lý hai kênh có giá trị cho đánh giá âm thanh. |
| Độ mới | Trung bình | Việc trung bình kênh triệt tiêu phần hiệu và đồng nhất thức bỏ nguồn đều quen thuộc. Đóng góp nằm ở dữ liệu cho thấy cả hai vấn đề thực sự đổi quyết định sau so khớp. |
| Đúng kỹ thuật | Khá trong phạm vi mô tả | Việc lấy cận theo vòng xử lý các ứng viên đã đăng ký trong vòng đó. Không kiểm soát toàn bộ các quyết định thiết kế sau khi xem các vòng trước. Đoạn biên tối ưu đổi khi lấy mẫu lại. |
| Thí nghiệm | Yếu về khái quát | Các hệ dùng lại cùng bản thu. Chưa có dữ liệu mới, kiểm chứng cảm nhận hoặc bằng chứng lặp lại trên teacher khác. |
| Tái lập | Khá | Kiểm 124 phiên, 59 tệp sinh, hai PDF và ZIP trên cùng máy. Cần dữ liệu có quyền truy cập để tái tạo dạng sóng. |
| Trình bày | Khá | Kết luận có giới hạn và bảng đầy đủ. Nhiều mã hệ khó đọc. Nên giữ vài tương phản có cơ chế rõ trong bài chính khi có kết quả mới. |
| Liên hệ công trình khác | Khá | Đủ để phân biệt tiêu chí mono và stereo. Chưa có đối chứng độc lập đủ mạnh cho tuyên bố chất lượng thực tế. |
| Tổng thể và giải thưởng | Reject | Chưa đề nghị giải. |

## Câu hỏi quyết định

1. **Có bằng chứng bề rộng thích nghi cải thiện SSIM?** Không. Chênh lệch so với fixed16 là 0,000058 với khoảng [−0,000244, 0,000268]. Cận dương trước tổ hợp cùng PQ không trả lời được câu hỏi riêng này. Kiểm bảng 4 và bảng phụ 21 với [bảng ghép](../../artifacts/10_extension/v5/post_c3b/r16/review_tables.md).
2. **Một lần bỏ nguồn có khiến ứng viên hợp lệ?** Chỉ điểm trên mẫu đã rút gọn đổi. Kết luận luôn dựa trên tập đầy đủ. M0 cũng đổi tiêu chí clip nhưng vẫn trượt bright. Nguồn ảnh hưởng đã được nhận diện trước khi thiết kế R19. Không đưa bất kỳ kết quả nào của R19 vào bản này.
3. **Đã kiểm đúng đầu ra M0 chưa?** [Bảng gộp](../../scripts/v38/summary.py) lấy M0 từ panel0. Một ô minh họa sau gộp lấy nhầm từ c3b do trùng tên. Có [đính chính](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json). Đã rà mã sinh bảng để xác minh không dùng dãy M0 sai. Sửa phụ lục để phân biệt tiêu chí clip và kết luận chung, bổ sung công thức kiểm ảnh hưởng. Không nhận báo cáo nồng độ cho tới khi mọi phép đối chiếu đạt.
4. **Hiệu nhỏ có giá trị nghe thấy?** Chưa đo được. Tăng SSIM ở cùng PQ không chứng minh chênh lệch cảm nhận. Kiểm clip dựa trên sai số độ phẳng phổ, không đo trực tiếp số mẫu bão hòa. Giữ tiêu chí kỹ thuật, không ngoại suy sang kết quả người nghe.

## So với bài đã nhận

Đọc lại [năm bài ICME 2026 và các bảng gốc](ICME_COMPARISON_UDMGQ.md). So với SongFormer, phần lặp qua dữ liệu và seed còn thiếu. So với GAANet, thời gian xử lý trong worker chưa tách được độ trễ triển khai. SenSE gợi ý kiểm độc lập thông tin bị mất, vì vậy cần can thiệp riêng kênh hiệu. AudioMoG có đối chứng chi phí phù hợp để so với phép biến đổi nhiều lượt, còn thiếu bằng chứng nghe thực tế cho bài này. Robust Generative Audio Quality Assessment cho thấy cần khảo sát chuyển miền của chỉ số chất lượng. Bài này có các khoảng ghép theo nguồn và kiểm tra bỏ nguồn, song độ chặt trong một mẫu không bù được việc dùng lại mẫu.

**Hướng xử lý.** Gộp R17 và R18 đúng thứ tự, giữ các đối chứng. Nếu không có ứng viên đạt đồng thời, cần phương pháp thay đổi sai số trên nhiều bản thu bằng dữ liệu train. Không chọn lại giới hạn hoặc điều chỉnh theo bản thu ngoại lai. Giữ xác nhận độc lập đóng đến khi đủ điều kiện. Không lập SELF_REVIEW_FINAL.

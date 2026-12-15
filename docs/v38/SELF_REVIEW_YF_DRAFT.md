# Phản biện bản thảo qua R14

**Dự đoán reject ở ICME.** Đây là lượt tự phản biện riêng của tác vụ chính sau khi đóng băng hai bản dựng yf-05 và yf-06. Bài chính có SHA-256 5cf47aebe5f6e0362c91cb73d09c28ffce074f0045161e8c2873a181a895aa26. [Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Nguồn số liệu](paper/SOURCE_MAP.md) · [Kiểm R13](SELF_REVIEW_R13.md) · [Kiểm R14](SELF_REVIEW_R14.md).

## Phán quyết của phản biện

Bài đặt một câu hỏi có ích. Nếu tăng điểm do sửa dạng sóng, liệu việc chọn đoạn còn có giá trị riêng? Việc dùng lại chính bộ chỉnh trên mọi đoạn làm đối chứng là điểm mạnh. Điểm yếu quyết định là chưa có phép kiểm ngoài mẫu cho kết luận này. Cả 26 ứng viên có đầy đủ đánh giá đều đạt ngưỡng tuyệt đối trên cùng 80 bản thu, không ứng viên nào vượt cận chính. Khoảng chứa 0 không chứng minh tương đương. Cần tránh suy rộng từ một họ bộ chọn sang mọi phương pháp phục hồi.

Đã đọc lại các mục trong [hướng dẫn ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) từ bản lưu có SHA khớp [danh mục](source_checks.csv). Trang này trả 403 khi kiểm lại. [Hướng dẫn tác giả năm 2027](https://2027.ieeeicme.org/authors/initial-author-instructions), [lịch](https://2027.ieeeicme.org/about/important-dates) và [sơ đồ trang](https://2027.ieeeicme.org/sitemap.xml) đều khớp bản lưu. Chưa xác minh được phiếu và các lựa chọn chấm năm 2027. Các mức dưới đây là đánh giá giữa kỳ theo từng mục công khai, chưa đủ cho R6 cuối.

| Mục | Nhận xét |
|---|---|
| Độ tự tin | Khá cao về kiểm toán và giới hạn suy luận. Chưa có đánh giá độc lập của phản biện bên ngoài. |
| Liên quan ICME | Tốt. Đánh giá phục hồi nhạc, hệ trộn hai đầu ra và chất lượng dự đoán. |
| Độ mới | Trung bình. Tách phép so cùng quyết định khỏi cùng PQ đáng kiểm chứng. Tối ưu hỗn hợp và ràng buộc tuyến tính đã phổ biến. |
| Độ đúng | Khá trong phạm vi phát triển. Cùng 24 cặp có chung nguồn và mô hình. Bài ghi khoảng danh nghĩa, không suy ra 24 lần tái lập. Hệ số trộn hỗ trợ so điểm kỳ vọng, không bảo đảm một đầu ra có thể phát cho người nghe. |
| Thực nghiệm và tái lập | Yếu ở kiểm chứng độc lập. Mạnh ở đối chứng nội bộ và đường dẫn số liệu. Một teacher, một checkpoint đánh giá, phụ thuộc nghệ sĩ có thể còn. Toàn bộ lịch sử thích nghi chưa được hiệu chỉnh đồng thời. |
| Trình bày | Khá. Đã kiểm bằng mắt cả 6 trang chính và 5 trang phụ lục. Hình 1 vẫn đọc được ở khổ cột, không thấy chữ tràn, mất nhãn hoặc bảng bị cắt. Tóm tắt có 138 từ theo văn bản PDF. |
| Công trình liên quan | Khá. 19 khóa trùng giữa bản thảo, BibTeX, bbl và bảng kiểm. Có tiền lệ cho tối ưu hỗn hợp. Thiếu so sánh thực nghiệm với một hệ phục hồi độc lập cùng dữ liệu và điều kiện đầu vào. |
| Tổng thể | Reject. Cần có bằng chứng mới để thay đổi đánh giá. |
| Giải thưởng | Không đề xuất. |

## Điểm có thể bác bỏ

1. **Lợi ích trực tiếp có phải lợi ích chọn đoạn?** Bảng 12 phụ lục giữ nguyên quyết định sử dụng A0. Bảng 4 bài chính thay đổi cả đối chứng và quyết định nhằm so tại cùng PQ. Với y40k5, cả 80 lần bỏ nguồn vẫn dương nhưng khoảng bootstrap có hai dấu. Kết quả này không cho phép kết luận đã cải thiện bộ chọn. Không đổi vai trò của đối chứng paired.
2. **Có nên bỏ qua những lần không đạt sàn PQ?** Không. Ở t35k5, 325 lần thiếu miền đều do sàn PQ. Bảng 6 và bảng 13–14 phụ lục giữ cận bảo thủ. Chỉ báo khoảng có điều kiện sẽ làm sai kết luận. F dùng hệ W, chưa bao gồm Y. Giá trị của F không phải chặn trên của Y hay của R15.
3. **So với bài đã được nhận ra sao?** [Năm công trình đối chiếu](ICME_COMPARISON_UDMGQ.md) cho thấy khoảng trống về kiểm trên dữ liệu khác và độ bền theo seed so với SongFormer, hiệu năng tính toán so với GAANet, mất thông tin nội dung so với SenSE, đối chứng ngang chi phí so với AudioMoG và tính ổn định của thước đo qua miền so với bài về ước lượng chất lượng. Y thêm đối chứng bỏ từng thành phần. F lượng hóa rủi ro ngoài miền. Cả hai chưa giải quyết kiểm chứng độc lập.
4. **Tái lập đến đâu?** Hai bộ PDF và ZIP trùng từng byte trên cùng máy. Kiểm lại 42 tệp sinh, 87 worker đã có biên nhận, đủ 19 trích dẫn. [Hướng dẫn](REPRODUCE.md) tách kiểm bản dựng khỏi tính lại âm thanh. Chưa có chứng minh trùng byte class gốc, chưa tái lập trên máy khác.

## Hệ quả

Giữ kết luận phát triển, chưa làm phiếu cuối, chưa có cấu hình R3. Tiếp tục R15 theo đúng giao thức. Nếu không có cải thiện đủ cận, hướng mới cần thay đổi thông tin hoặc phép xử lý có thể kiểm chứng, tránh thêm ngưỡng trên cùng số đo. Nếu có ứng viên đạt, phải đóng băng trước khi tạo nguồn mới, kiểm giấy phép và trùng bản thu, sau đó xác nhận đúng một lần.

# Phản biện riêng bản thảo qua R15

**Dự đoán reject ở ICME.** Lượt tự phản biện của tác vụ chính đối với [bài](paper/main.pdf) có SHA-256 cca2191bce987843e18471efcfb4807885eb9ae508fdecb345b728fa969ff37d và [phụ lục](paper/supplement.pdf) có SHA-256 2711a3d7c9d205302acb8e68aee3d4b6560053172ec149f2a2b0c7b5bcd7d25b. Hai bản dựng stereo-05 và stereo-06 đã đóng băng trước khi đánh giá. [Kết quả R15](SELF_REVIEW_R15.md) thay đổi kết luận về so khớp PQ. Chưa đủ điều kiện chọn phương pháp.

## Nhận xét theo tiêu chí công khai

Đã đối chiếu [hướng dẫn phản biện ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) với [bản lưu](source_checks.csv) có mã băm khớp. Truy cập mới trả 403. Ngày 16/12/2026, [trang tác giả 2027](https://2027.ieeeicme.org/authors/initial-author-instructions) và [sơ đồ trang](https://2027.ieeeicme.org/sitemap.xml) vẫn khớp SHA đã lưu. Chưa xác minh phiếu và thang lựa chọn thực của năm 2027. Các mức dưới đây chỉ dùng trong vòng phát triển.

| Mục | Đánh giá |
|---|---|
| Tự tin | Khá cao về đối chiếu bằng chứng. Chưa có phản biện ngoài nhóm. |
| Phù hợp ICME | Cao. Cách đánh giá phục hồi âm thanh hai kênh có thể thay đổi quyết định chọn hệ. |
| Độ mới | Trung bình. Việc mất kênh hiệu khi lấy trung bình đã rõ về đại số. Giá trị mới nằm ở phản ví dụ thực nghiệm có đối chứng và ở việc kiểm quyết định dùng hệ trên từng đoạn. |
| Độ đúng | Khá trong phạm vi phát triển. Cận dương có điều chỉnh trong một vòng. Chưa có bảo đảm cho toàn bộ lịch sử chọn hướng hay khi cặp tối ưu thay đổi. |
| Thực nghiệm và tái lập | Yếu về khái quát, mạnh về truy xuất. Mười nghiên cứu cùng 80 bản thu, một lõi và một teacher. Khoảng ước lượng không bao phủ thay đổi nghệ sĩ, hạt giống hay miền dữ liệu. |
| Trình bày | Khá. Đã kiểm 6 trang chính, 7 trang phụ lục, tóm tắt 121 từ. Sửa tiêu đề trong thuộc tính cả hai PDF. Hình ảnh kết xuất từng trang giữ nguyên. Bảng 5 đặt mức tăng và điều kiện trượt cạnh nhau. |
| Liên quan tài liệu | Khá. 20 mục khớp khóa, URL và phiên bản. Cần thêm đối chứng xử lý không gian, không suy ra cơ chế từ số đo tuyệt đối. |
| Tổng thể | Reject. Thiếu xác nhận mới và bằng chứng can thiệp trực tiếp. |
| Giải thưởng | Không đề xuất. |

## Những điểm có thể đảo kết luận

1. **Liệu so với hai đầu mút không đạt stereo có làm kết quả vô nghĩa?** Tại cùng PQ, mọi đối chứng thuộc biên đã đăng ký được giữ lại. Cả hai đầu mút của g100k5 đều trượt stereo. Biên vẫn kiểm độ khó của việc vượt SSIM, không bảo đảm có hệ đáp ứng các điều kiện trong triển khai. Bài chính §5.7 đã nêu giới hạn này.
2. **Một vài nguồn khó có chi phối kết quả?** [Bảng gốc](../../artifacts/10_extension/v5/post_c3b/r15/review_tables.md) và [bản đồ](paper/SOURCE_MAP.md) cho thấy khi bỏ từng bản thu, hiệu SSIM thấp nhất vẫn dương và tỷ số stereo nhỏ nhất còn vượt 0,32. Đây chỉ là kiểm độ nhạy trong cùng tập. Sai số tuyệt đối không cho biết ảnh stereo hẹp hay rộng.
3. **Nếu hiệu SSIM nhỏ, ý nghĩa thực tế ở đâu?** Mức tăng 0,000657 và cận 0,000138 chưa chứng minh cảm nhận tốt hơn. Đối chứng cùng chi phí còn thu hẹp khoảng cách. Việc thêm kiểm stereo loại đúng hệ duy nhất qua cận là quan sát trên tập phát triển. Để biến thành kết luận tổng quát phải có dữ liệu mới. Không coi 40 phép so ghép là 40 lần tái lập.
4. **So với các bài đã nhận?** Trong [năm công trình ICME 2026](ICME_COMPARISON_UDMGQ.md), SongFormer đặt chuẩn về nhiều tập và độ ổn định theo seed, GAANet về phân rã chi phí, SenSE về phép đo độc lập của nội dung bị mất. V có đối chứng cùng số lần gọi mạng như cách kiểm ngân sách của AudioMoG, vẫn thiếu nghe thật. Công trình về chất lượng âm thanh sinh nhắc phải kiểm chuyển miền của PQ. Khoảng theo nguồn của V không giải quyết những khoảng trống này.
5. **Đã tái lập đến đâu?** [Hướng dẫn](REPRODUCE.md) tách kiểm 104 phiên, 51 tệp sinh từ Git, PDF và ZIP trùng byte trên một máy khỏi tái tính tín hiệu ở Kaggle. Chưa xác minh byte của class gốc hay tái lập ở máy khác.

## Quyết định

Giữ nguyên điều kiện trượt và không dùng kết quả phát triển làm xác nhận. Tiếp tục R16 theo đăng ký. Hướng tiếp theo cần can thiệp tách riêng kênh tổng và kênh hiệu, đo sai lệch có dấu và có đối chứng thay từng thành phần. Mọi quyết định vẫn theo bộ tiêu chí cũ. Chưa lập SELF_REVIEW_FINAL.

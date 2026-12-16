# Tự phản biện bản 42 ứng viên

**Dự đoán reject tại ICME.** Lượt kiểm riêng sau khi đã dựng bài và đọc kết quả bất lợi của [R29](SELF_REVIEW_R29.md). Dùng [hướng dẫn phản biện kỳ trước](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) làm tham chiếu. Chưa có phiếu thật 2027 đã kiểm. Chưa thể viết SELF_REVIEW_FINAL.

[Bài chính](paper/main.pdf) · [Phụ lục](paper/supplement.pdf) · [Bản đồ](paper/SOURCE_MAP.md) · [Các bảng gốc](../../artifacts/10_extension/v5/post_c3b/r29/review_tables.md) · [Bản trước](SELF_REVIEW_REMATCH_DRAFT.md)

## Kiểm kết luận ở trang đầu

Qua 16 vòng có quyết định, đếm riêng 42 ứng viên, 29 qua điều kiện điểm, năm có cận dương ở cùng PQ và giao rỗng. Con số 37 trong phân tích chung thuộc nhóm cũ. Không diễn giải năm cận như năm khám phá có hiệu chỉnh chung sau toàn bộ tìm kiếm. Một lượt chẩn đoán R30 mới được ghim dữ liệu, chưa được dùng trong bài. Nếu người đọc chỉ nhìn SSIM, họ có thể bỏ qua việc cận dương trong R29 đi kèm tỷ số lỗi độ phẳng phổ 0,189428. Trang 6 đưa hai số cạnh nhau.

## Bảng 60 đến 62 có trả lời đúng câu hỏi không?

- Bảng 60 phân biệt số thuộc tính trượt và toàn bộ cổng điểm. A0 không có vi phạm thuộc tính nhưng không thể cao hơn chính nó về SSIM. flat29 đạt điểm nhưng chỉ là đối chứng.
- Bảng 61 có ba mốc. M1 có 9.677 lần hỗ trợ, 323 lần thiếu miền nên cận dùng cho quyết định là −2 dù khoảng có điều kiện dương. Khớp đủ 192 đối chứng có 10.000 lượt hỗ trợ. Khi đưa vào hai cách dùng cùng đề xuất, lợi thế toàn mẫu giảm từ 0,004008 xuống 0,001639. Đây là phép thử trên cùng Val với phạm vi lịch sử đã đăng ký trước khi có số R23.
- Bảng 62 so trực tiếp các hệ cố định. project29 kém free29 về SSIM nhưng có PQ cao hơn. Trộn free29 với flat29 làm giảm SSIM của đối chứng ở cùng PQ. Khoảng FAD dùng hiệu ghép theo bản của khoảng cách trên embedding gộp. Tách khỏi sai số stereo và độ phẳng phổ. Không suy ra sở thích nghe hoặc nguyên nhân.
- Đã kiểm nguồn ghi 1458848 tác động tới quyết định và 632410 tới bright. Trong phụ lục chỉ mô tả ảnh hưởng, không công bố mã bản thu. Số thấp hơn về dịch chuyển so với nền không đồng nghĩa với sai số thấp hơn so với bản sạch. Công thức bảo toàn áp dụng trước khi tổng hợp. Cần thử độc lập trên bản thu khác.

## Đối chiếu cùng venue

Đọc lại [hồ sơ năm bài](ICME_COMPARISON_UDMGQ.md). So yêu cầu bằng chứng giữa các tác vụ, không đối chiếu các thang điểm khác nhau.

| Bài ICME 2026 | Khoảng cách ở phiên bản này |
|---|---|
| SongFormer | Chưa có kiểm tra qua tập khác và nhiều khởi tạo cho phương pháp cuối. Thêm 560 đầu ra cùng tập không tạo nguồn độc lập |
| GAANet | Hai cách phân bổ cùng đề xuất là đối chứng gần. Thời gian tổng hợp số liệu không thể thay chi phí suy luận so theo cùng ngân sách |
| SenSE | Kiểm cả hai kênh, nhưng chưa xác minh tính trung thực của nốt và nội dung |
| AudioMoG | Có đối chứng cùng PQ. Thiếu đối chiếu với người nghe và chi phí đồng mức |
| Robust Generative Audio Quality Assessment | Đã nêu phụ thuộc mạnh vào mẫu số. Chưa chứng minh độ ổn định của dự đoán chất lượng trên một miền nhạc mới |

## Tự chấm giữa kỳ

Phù hợp khá. Độ mới trung bình vì phép chiếu là bình phương tối thiểu có trọng số và bằng chứng nằm ở tác động của nó lên hai phép so. Đúng kỹ thuật khá, còn rủi ro lặp lại Val. Thực nghiệm yếu do chưa có R3. Trình bày khá, nhiều ký hiệu và hệ. Khả năng tái lập khá trên cùng máy, chưa có SHA lớp gốc hoặc kiểm khác môi trường. Tự tin cao về những thiếu sót này. Không dự đoán khả năng được nhận từ số phép thử.

Ba bản band-iso-02, 03, 04 trùng byte cả hai PDF và ZIP. 123 tệp sinh, 18 CSV, 25 trích dẫn, tóm tắt 137 từ. Kiểm hình trang 1 đến 6 và các trang phụ lục 21, 24. Trang 9 phụ lục chỉ có bảng. Giữ cảnh báo khoảng trắng và epstopdf do tắt shell escape. Không tràn hộp, thiếu tham chiếu hay phát hiện chuỗi định danh theo bộ kiểm. Chưa có biên nhận đầu vào TeX trước khi đẩy.

Giữ R30 cho kiểm độ nhạy và xét joint31 rồi common32 theo đăng ký. Không chấm lại project29. Tìm nguồn có quyền và bằng chứng không trùng cho R3, kể cả khi bài thiên về phân tích phép đo.

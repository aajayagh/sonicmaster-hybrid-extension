# Phản biện riêng bản tích hợp phép can thiệp stereo

**Dự đoán reject ở ICME.** Phép can thiệp chỉ ra một sai lệch rõ trên tập phát triển. Khả năng tổng quát hóa và lợi ích trên dữ liệu hoàn toàn mới còn bỏ ngỏ. Đây là lượt tự phản biện riêng của tác vụ chính, không phải quyết định của hội nghị hay phiếu R6 cuối.

[Bài chính](paper/main.pdf) · [phụ lục](paper/supplement.pdf) · [bằng chứng C](SELF_REVIEW_R17.md) · [ánh xạ số](paper/SOURCE_MAP.md) · [đối chiếu ICME 2026](ICME_COMPARISON_UDMGQ.md).

## Kiểm bằng chứng trước khi viết kết luận

Đã rà lại 35 ứng viên có kết quả gộp. 28 đạt ngưỡng điểm, ba đạt cận điều chỉnh, hai nhóm không giao. Hai ứng viên mới của C đạt ngưỡng tuyệt đối và thiếu cận dương ngay cả khi có đủ miền. Ở L, điểm của một bản thu làm đổi quyết định trong phân tích độ nhạy. Không có lần bỏ riêng nào đổi quyết định tuyệt đối của hai ứng viên C. Không thể từ hai quan sát này suy ra C ổn định ngoài mẫu. Chẩn đoán tập trung vẫn là phân tích hậu kiểm trên 164 hệ L. Không gắn con số này cho 169 hệ C.

**Liệu phép can thiệp chỉ sửa đúng thước đo đang trượt?** Đã chủ động kiểm hai thước đo. Kết quả C cho thấy lỗi độ rộng giảm đồng thời lỗi ma trận phổ tăng khi giữ nguyên cách gộp công suất kênh tổng. Bài chính báo cả hai chiều và khoảng cho phép so bổ sung. Phụ lục ghi rõ các trường hợp so kênh hiệu, phần năng lượng bị mất, hiệu ứng sau hiệu chỉnh và ma trận đã chuẩn hóa. Các khoảng mô tả không được dùng để chọn. Điều này xác định một điểm yếu của việc chỉ đo độ rộng, chưa chứng minh cảm nhận tốt hơn.

**Có thể quy hết cho kiến trúc không?** Không. Giao thoa ở phép lấy trung bình là một giải thích khả dĩ cho dữ liệu trước hiệu chỉnh. So sánh sau xử lý còn bao gồm chỉnh phổ, chuẩn hóa và mã hóa. Đầu vào của teacher dùng mô tả suy hao. Cần tách riêng sai lệch do teacher, phần lai và bước lấy trung bình trên tín hiệu mới trước khi suy rộng. Khi có ứng viên, mọi đối chứng phải dựng trên đúng nguồn mới, không thay bằng các điểm Val.

## So với các bài đã nhận và điểm nội bộ

Đối chiếu các bản tác giả cùng DOI trong [bảng năm bài](ICME_COMPARISON_UDMGQ.md). So với SongFormer và GAANet, C có phép can thiệp có kiểm soát trên một nguồn dữ liệu, còn thiếu đối chiếu nhiều tập và hiệu quả triển khai. SenSE và AudioMoG đặt yêu cầu về mục tiêu nghe và đánh đổi mà đánh giá tự động này chưa trả lời được. Robust Generative Audio Quality Assessment đặc biệt liên quan đến độ tin cậy của PQ khi thay miền. Điểm mạnh còn lại là đối chứng tại cùng điểm vận hành và bất định ghép cặp. Không thể lấy số phép so thay cho số quần thể độc lập.

| Tiêu chí tham khảo kỳ 2026 | Mức | Lý do |
|---|---|---|
| Phù hợp | Cao | Khôi phục âm thanh stereo, quy trình đo và chẩn đoán theo bản thu |
| Độ mới | Trung bình | Phân tách ảnh hưởng kênh tốt hơn bản trước. Quy tắc lấy trung bình và khớp bao lồi đã có tiền lệ |
| Đúng kỹ thuật | Khá trong phạm vi Val | Đầu mút thay đổi theo mẫu. Tần suất chọn sau nhiều vòng và phụ thuộc nghệ sĩ chưa được xử lý bằng tập độc lập |
| Thực nghiệm | Chưa đạt | Thiếu R3, kiểm miền khác, bài dài cho hệ cuối và bằng chứng nghe |
| Tái lập | Khá cho bảng và PDF | Cần kho riêng nếu muốn tái tạo toàn bộ tín hiệu |
| Trình bày | Khá | Đã rút định nghĩa D, M và W sang phụ lục. Bảng 4 dùng các tập đối chứng khác nhau theo vòng. Còn nhiều mã hệ |
| Tiền lệ | Khá | 24 trích dẫn đã kiểm. Nên mở rộng đối chứng phục hồi stereo trước kết luận thực dụng |
| Độ tự tin | Khá | Có thể bác bỏ đề cử R17. Chưa dự báo được chuyển miền |
| Tổng thể và giải thưởng | Reject | Không đề nghị giải thưởng |

## Kiểm ẩn danh, hình thức và lần dựng

- Hai thư mục cross-05 và cross-06 cho [PDF chính](paper/main.pdf) 6 trang, tóm tắt 126 từ, SHA-256 b1c765656c411c5ed498a276f67ce463d9111a5028c6c1ae9774c1950f226a91. [PDF phụ lục](paper/supplement.pdf) 12 trang, SHA-256 b6a16a11676bb0fed463f334f35558df5f67c28249823f929c389a4799e262de. ZIP 290.946 byte có mã c263fb9457154282bf3f67d98857014c2ec2ac5ece950b6d26df54e0b0b4e567. Hai lượt dựng trùng byte. Kiểm 72 tệp sinh, khóa trích dẫn, kho tài liệu, danh tính ẩn, phông chữ và từng thành viên ZIP.
- Hai bản nháp đầu có bảng V tràn trang phụ lục. Đã rút chú thích và chuyển vị trí bảng. Bản cuối không tràn khung. Đã xem cả 18 trang qua ảnh, so lại các trang thay đổi sau lần sửa cắt câu và bổ sung bảng stereo. Một trang phụ lục chỉ chứa bảng, có khoảng trắng sau bảng 26. Không chỉnh lề hoặc cỡ chữ chính. Công bố AI còn nguyên. Chưa có sự duyệt của nhóm.
- Lúc 03:46 VN ngày 16/12/2026, [hướng dẫn 2027](https://2027.ieeeicme.org/authors/initial-author-instructions) vẫn khớp SHA 8a42afe26a0eb3dbb902955b0628113f0cf6b07ebbfc4cac7b23b9b3ceab932e. Chưa xác minh được phiếu qua [trang chủ](https://2027.ieeeicme.org/) và [sơ đồ công khai](https://2027.ieeeicme.org/sitemap.xml). Sơ đồ không liệt kê hết các trang tác giả. Không kết luận phiếu không tồn tại. [Nguồn mẫu Overleaf](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) vẫn có khối code HTML trùng từng byte với bản đã lưu. Chưa lấy được SHA tệp class gốc. Dùng [tiêu chí 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) cho tự kiểm tạm. Chưa nộp hoặc phát hành.

## Hành động

Giữ bản này ở trạng thái phát triển. Kiểm f100k5 rồi time20 theo đăng ký, không đổi điểm ưu tiên sau khi xem từng cánh. Dành tập xác nhận cho một ứng viên đủ điều kiện. Nếu chưa đạt, ưu tiên phương pháp làm thay đổi biểu diễn đầu ra trên nhiều nguồn, đồng thời giữ phép kiểm âm sắc và quan hệ stereo.

### Kiểm bổ sung về môi trường dựng

[Đối chiếu đầu vào](paper/build_inputs_r17.json) giữa cross-isolated-01 và cross-isolated-02 giữ nguyên tệp đầu ra của cross-05 và cross-06. Cả hai dùng thư mục người dùng trống, TeX Live 2026 trên cùng máy và cùng bản sao lớp SPS. Đã so các tệp nguồn xuất hiện trong lần chạy pdfTeX cuối, tên cơ sở BibTeX và các CSV bổ sung. Không chứng minh khớp mọi bản phân phối, các lượt biên dịch trước lượt cuối hoặc nguồn gốc byte của lớp mẫu chính thức. Kết luận khoa học và đánh giá tạm giữ nguyên.

# Bối cảnh nghiên cứu V38

Ưu tiên tài liệu gốc và bằng chứng có thể bác bỏ từng hướng. Không dùng nhận định về hạng venue chưa kiểm chứng để chốt paper.

## R1 · Soát ngày 15/12/2026

**Câu hỏi có thể kiểm bằng SC203 là liệu quyết định giữ đầu ra teacher ở cấp đoạn có bổ sung cho điều chỉnh âm sắc hay không khi đối chứng có cùng PQ.** Không có cơ sở gọi bất kỳ hệ nào là tốt nhất trên mọi miền. Mốc tra cứu này chỉ bao gồm công trình đã xác minh truy cập được tới ngày trên. Không coi một bài đăng trước phản biện như kết quả đã được nhận.

### Bài toán và tiền lệ

| Nguồn | Điều nguồn thực sự kiểm | Giới hạn đối với SC203 |
|---|---|---|
| [SonicMaster, §3.1, Bảng 1–3, 6](https://arxiv.org/abs/2508.03448) | Phục hồi và mastering theo văn bản trên Jamendo, bảy biến thể một nguồn, có kiểm nghe. | A0 có điều kiện bằng lời. Không được gọi toàn pipeline là không dùng thông tin suy hao. Chỉ router nhận tín hiệu mù. |
| [RESTORE, §2–3](https://arxiv.org/abs/2609.28683) | Điều khiển phục hồi dựa trên tách thành phần, có thể thay đổi mức can thiệp. | Là phản ví dụ với tuyên bố điều khiển mức can thiệp là mới. Tập đo khác. |
| [NPU-ASLP, tóm tắt](https://arxiv.org/abs/2610.15464), [MPASCNet, §2](https://arxiv.org/abs/2610.16416) | Ghi lại qua thiết bị vật lý và phục hồi nhạc nén, lần lượt. | Sai lệch phối hợp và sai lệch do nén không cùng điều kiện với SonicMaster. Không gộp bảng. |
| [DTT-BSR+, Interspeech 2026](https://doi.org/10.21437/Interspeech.2026-2291) | Khôi phục từng nguồn bằng mô hình sinh kết hợp hồi quy. | Chỉ ghép hai loại mô hình chưa đủ mới. Bản phối và từng stem là hai mục tiêu khác nhau. |
| [Low-Latency Neural Models, 2026](https://arxiv.org/abs/2607.12872) | Đánh giá mô hình nhân quả và chi phí thời gian thực. | Phương pháp dùng thống kê toàn đoạn không phải streaming. |
| [SelectiveNet, 2019](https://arxiv.org/abs/1901.09192), [Learning to Defer, 2020](https://arxiv.org/abs/2006.01862) | Chọn phạm vi tự xử lý và chuyển sang chuyên gia khác. | Phải tính lỗi trên phần giao cho A0 và tất cả đoạn còn lại. Luật ngưỡng không phải bộ dự báo rủi ro đã hiệu chuẩn. |

[Phạm vi](../../learn/v38_01_scope.md) · [Hướng phục hồi](../../learn/v38_02_restoration.md) · [Phép đo](../../learn/v38_03_estimands.md) · [Quyết định giao cho teacher](../../learn/v38_04_routing.md). Tìm qua OpenAlex và Crossref để định vị bài, đọc lại trang tác giả, bản gốc và tài liệu chính thức. [Bản kê nguồn và SHA](source_checks.csv) cho biết bản nào được đọc. Tài liệu đầy đủ được giữ ngoài Git. Không suy diễn hiệu quả nghe từ điểm Audiobox [§2.1](https://arxiv.org/abs/2502.05139), hoặc tính FAD từng đoạn rồi lấy trung bình [§3.3](https://arxiv.org/abs/2311.01616).

### Đọc lại bằng chứng SC203

Theo [bản đồ](EVIDENCE_MAP.md), phần lợi thế K1+ trùng với thay đổi cách xử lý phần đuôi đã có trong PR5. Kết quả phân rã codec trên một metric không xác định được tầng nên sửa trên giọng. Dấu của kết quả giọng thay đổi theo tập con. IAD có điểm dương khi đủ miền giao, nhưng không bảo đảm trên các nhóm thiếu giao. Vì vậy cần tính lại miền giao trong từng lượt lấy mẫu. Các kết quả có gốc Official Test chỉ là lịch sử.

Trên Val sạch dùng để phát triển, đổi độ sâu bit giảm nhưng không loại được vi phạm clip. Biến thiên giữa seed và phân tích bỏ từng nguồn cho thấy trung bình PQ không đủ để nhận biết lỗi cục bộ. M1 tăng vai trò teacher bằng một cường độ chung. M2 chuyển hẳn một số đoạn về teacher, trượt bright. EnvA0 sửa bright, vẫn trượt clip, không nội suy được ở PQ tương ứng. Hai cơ chế có thể sửa lỗi khác nhau nhưng cũng có thể hành xử như một hỗn hợp hằng. C3e/M3 cảnh báo rằng tín hiệu dự báo trên crop không mặc nhiên chuyển sang toàn đoạn. Chưa có chứng cứ cơ chế ghép thắng tại cùng PQ. Không dùng bất kỳ điểm xác nhận hoặc C5 cũ nào trong lựa chọn này.

### Hướng có thể bác bỏ

| Hướng | Giả thuyết và đối chứng | Dự toán | Rủi ro, điều kiện đóng |
|---|---|---|---|
| R06 ghép quyết định cấp đoạn với điều chỉnh phổ | Trên các đầu ra có thật đã chấm, ghép policy theo utility, so với biên trên ở cùng PQ của M1, từ chối đơn thuần và hiệu chỉnh đơn thuần. | 4 tài khoản, tối đa 12 CPU-giờ, 0 GPU-giờ. | Có thể chỉ là chỉnh cường độ. Dừng nếu thiếu giao hoặc không qua gate và CI sau kiểm đa biến thể. |
| Hướng dự phòng theo dải | Khi dự báo cấp đoạn bão hòa, đặt trọng số theo bất đồng giữa các dải trên chính X, A0, M0. So chuyển phổ toàn đoạn và cổng chỉ theo đoạn. | Dự kiến 3–8 giờ GPU, 10–30 giờ CPU. | Tương tác pha hoặc bám lỗi A0. Dừng ở smoke không hữu hạn, hỏng parity hoặc không thắng đối chứng, khóa ngưỡng trước khi thử. |
| Hướng dự phòng theo rủi ro ngoài nguồn | Học sai khác loss theo nguồn bằng dự báo chéo trên train sạch. Không dùng PQ hoặc nhãn suy hao khi fit. | Dự kiến 5–12 giờ GPU, 15–25 giờ CPU. | R1 đã hụt trên clip dài. Chỉ mở khi kiểm chuyển miền được đăng ký có tín hiệu mạnh hơn utility. |
| Đánh giá khả năng đảo quyết định | Đo độ nhạy của kết luận matched-PQ trước lựa chọn baseline, tỷ lệ giao và nhóm nguồn. | 2–6 giờ CPU. | Nếu chỉ lặp lại nhận xét về sai lệch mẫu thì không là đóng góp. Mọi phát hiện mới cần lặp trên tập chưa xem. Không thay điều kiện R3 bằng một bài mô tả. |

### R3 và chống rò rỉ

[Đối chiếu dữ liệu ngoài](../../learn/v38_05_cohort.md). Ưu tiên kiểm bộ stereo với quyền nghiên cứu rõ, không dùng lại bất kỳ đoạn, nguồn hoặc đo lường cũ. Phải xác định bản quyền từng nguồn, phạm vi sử dụng, loại trùng trước khi sinh theo tiêu chí đã đăng ký. Chưa công nhận bộ hay ứng viên nào, chưa sinh tập mới. Không dùng dữ liệu ngoài để train.

### Mục tiêu và giới hạn venue

Chọn [IEEE ICME, ICORE 2026 A](https://portal.core.edu.au/conf-ranks/664/) vì [CFP 2027](https://2027.ieeeicme.org/authors/call-for-papers) nhận speech and audio processing. [Lịch chính thức](https://2027.ieeeicme.org/about/important-dates) ghi hạn regular 30/12/2026, [trang chủ](https://2027.ieeeicme.org/) quy định AoE. [Hướng dẫn tác giả](https://2027.ieeeicme.org/authors/initial-author-instructions) dùng tối đa sáu trang gồm references, abstract khoảng 100–150 từ, double blind, tên tác giả “Anonymous ICME Submission”, một ZIP bổ sung 20 MB, không lộ tên hoặc đường dẫn định danh. Ghi mã nguồn bảng và SHA ở bảng ánh xạ nội bộ, dùng mã vô danh trong bản hai chiều. Không nộp. Không áp luật track demo/workshop cho regular. [Mẫu chính thức của SPS](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) yêu cầu ieeeconf.cls v1.1 doubleanonymous. Đã đọc nguồn mẫu, đang xác minh bản class, không thay bằng lớp LaTeX trùng tên. [Lưu ý venue](../../learn/v38_06_venue.md).

ISMIR 2027 có [lịch dự kiến](https://ismir2027.ismir.net/) và đúng chủ đề nhạc, nhưng [tra cứu ICORE](https://portal.core.edu.au/conf-ranks/?search=ISMIR&by=acronym&source=ICORE2026&sort=atitle&page=1) không trả kết quả, không dùng để kết luận đạt B+. ICMR có [hạng B](https://portal.core.edu.au/conf-ranks/?search=ICMR&by=acronym&source=all&sort=atitle&page=1) nhưng trọng tâm [retrieval](https://www.icmr2027.org/cfc) kém phù hợp hơn. Không chọn A* chỉ từ thứ hạng. Hướng dẫn phản biện 2026 là mốc soát tạm thời. Không xác nhận form 2027 khi chưa có tài liệu thật.

### R3 · Cập nhật kiểm nguồn

Đã kiểm [metadata FMA](fma_catalog.json) và [phạm vi giấy phép](../../learn/v38_11_fma.md), chưa mở audio hoặc lập cohort. FMA có khả năng cung cấp nhiều nghệ sĩ và nhiều kiểu nhạc, đổi lại là nguồn MP3. Việc tìm trong tài liệu, script đã commit của hai nhánh không thấy chuỗi tên archive FMA là bằng chứng âm tính yếu. Không suy ra mọi bản thu đều chưa từng dùng. [MoisesDB](https://github.com/moises-ai/moises-db) có dữ liệu đa nhạc cụ, thẻ CC BY-NC-SA và luồng tải riêng trên [trang nghiên cứu](https://music.ai/research/). Chưa xác nhận tải không cần gửi thông tin cho bên ngoài. Chưa đăng ký hay gửi form.

### R2 · Quy tắc đổi hướng

R06–r08 trượt biên mạnh. [R09](SELF_REVIEW_R09.md) cho thấy một điểm có cận lạc quan đủ lớn để khảo sát học một luật mới. [Tổng hợp ngoài fold](../../learn/v38_10_training.md) dùng đúng 420 nguồn train và hiệu MR-STFT của crop. Dịch phân phối từ crop ngắn sang cả đoạn vẫn là nguy cơ. Giữ mốc M3 cũ, không hồi quy theo PQ và không dùng oracle r09 để tạo nhãn.

### Từ quyết định theo đoạn sang điều khiển năng lượng

[Đối chiếu tài liệu và phép chấm](../../learn/v38_12_temporal.md). Các công trình trước đã nghiên cứu EQ và nén theo tham chiếu. Phép kiểm tiếp theo tách tác động của hướng đổi mức và độ phân giải theo tần số, ở cả ngưỡng cố định và cùng PQ. Giới hạn của R09 chỉ áp dụng cho hai đầu ra ban đầu. R11 thay đổi đầu ra nên phải đo thật, không nội suy điểm. Kết quả không được suy thành đánh giá chủ quan.

### Kiểm toán nguồn trước xác nhận

Trang [ICML 2026](https://icml.cc/virtual/2026/poster/63870) ghi SonicMaster đúng tiêu đề và bốn tác giả, có liên kết tới [OpenReview](https://openreview.net/forum?id=T0HjpdCPxU). Bản phân tích kỹ thuật đã đọc là arXiv v5. Chưa gán số trang hay DOI kỷ yếu.

[Phân biệt bản thu và nghệ sĩ](R3_SOURCE_AUDIT.md). Ngay trong tập sạch đã có tên ghi công chung. Nên sàng lọc cả tên và mã, kiểm trường hợp đổi nghệ danh. Kết quả âm khi tra tiêu đề hoặc một cửa sổ ngắn không đủ để loại trừ trùng. [Đọc về vân tay và độ nhạy](../../learn/v38_13_overlap.md). Cần kiểm đối chứng có dịch thời gian, thay mã hóa, thay tốc độ trên nguồn được phép rồi mới dùng để sàng lọc ngoài mẫu. Giữ riêng hạn chế về vùng âm thanh có thể so sánh.

### Hai việc sau R11

- [Kiểm vị trí chỉnh](../../learn/v38_14_harmonic.md). Thay vì đổi biên độ theo dải, có thể trộn hệ số phức giữa hybrid và teacher tại các ô có bằng chứng cấu trúc ở teacher nhưng mơ hồ ở đầu vào. So với ba điều khiển có cùng chuẩn thay đổi trong miền phức trước nghịch đảo. Nguy cơ lớn là triệt do pha và đưa chi tiết giả vào bản nhạc. Ước lượng sơ bộ 6–14 giờ máy CPU cộng dồn từ bốn phép đo 560 đoạn cùng phần FAD và bước gộp. Nếu mở vòng, không thay điều kiện thắng. Dừng họ này khi không vượt toàn bộ đối chứng ở cùng PQ sau đăng ký.
- [Đối chiếu độc lập bằng đường thẳng cố định](FIXED_SLOPE_CHECK.md) và [nguồn](../../learn/v38_15_dual.md). Khi có ứng viên, có thể ghi một hệ số duy nhất từ phát triển và hai đầu mút hỗ trợ. Dùng các hiệu ghép tuyến tính trên cohort mới để khảo sát kết luận có phụ thuộc việc đổi cặp sau lấy mẫu lại không. Cách này không đòi lượt chạy mô hình riêng. Sẽ không dùng nếu không khóa được hệ số hữu hạn cùng cặp thích hợp trước khi sinh cohort. Không thay tiêu chí chính hay phân tích lại R11 theo hướng chọn thêm kết quả.

### Một lựa chọn học có điều kiện

[Phân tích tiền lệ và thiết kế phân biệt với R10](../../learn/v38_16_crossfit_filter.md). Chỉ khi R12 trượt mới đánh giá có nên mở phép thử điều chỉnh phổ học theo vùng. Chi phí dự trù 1–5 giờ GPU cho 5 phần suy luận ngoài fold và học bộ hiệu chỉnh, 8–20 giờ CPU cho kết xuất, đối chứng và chấm, cần kiểm quota trước gửi. Phải so với hiệu chỉnh tĩnh, bản học rút gọn và biên trước đó. Nếu không hơn cùng PQ sau các cổng thì dừng, không quét thêm mô hình trên cùng Val.

### Phân tách nguồn sau khi đối chiếu kho ngoài

[Đối chiếu FMA](R3_SOURCE_AUDIT.md) cho thấy một cặp cùng checksum có thể mang mã nghệ sĩ khác nhau. Tách chỉ theo artist_id sẽ không bảo đảm độc lập. Khi có phương pháp qua R2, nên khóa trước cả điều kiện về nhóm checksum, tên ghi công, quyền từng bản, đối chiếu vân tay và cách giải quyết nghi vấn. Việc đọc tên hoặc checksum trong danh mục không phải xem điểm xác nhận.

[ICME 2027](https://2027.ieeeicme.org/authors/initial-author-instructions) dùng CMT. Sơ đồ trang công khai tại lần kiểm lại liệt kê các sự kiện. Chưa xác nhận được phiếu chấm của kỳ 2027 từ các trang thông tin công khai. Không coi sự vắng mặt trên sơ đồ là bằng chứng không có biểu mẫu. Phần View Source của [mẫu chính thức](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) vẫn khớp bản so trước ở cấp mã mẫu. Không suy ra SHA lớp gốc.

### Ngân sách điểm và các ràng buộc đồng thời

[Phép so mới](FEASIBLE_FRONTIER.md) giữ cùng PQ trong cả hai bài toán. Biên của cách chọn toàn cục có thể mất lợi thế khi thêm cổng. Giới hạn cho lựa chọn từng đoạn cũng có thể giảm. Phải báo từng mức giảm và chiều tác động của chúng. [Nghiên cứu trước](../../learn/v38_17_feasible.md) cho thấy không thể mặc định hai đầu mút đủ biểu diễn nghiệm có ràng buộc. Không dùng đối chứng chỉ gồm hệ đã qua cổng. Không gán FAD cho một hỗn hợp bằng cách nội suy hai điểm.

### Hướng dự phòng sau khi có kết quả R13

[Biến đổi đồng thời cả hai đầu vào](../../learn/v38_18_symmetry.md) là hướng thay đổi đầu ra có kiểm soát. Có thể phân tích sai số trung bình theo phép biến đổi bằng đẳng thức bình phương, nhưng không bảo đảm tăng PQ hoặc SSIM. Chi phí tối đa bốn lần suy luận hybrid cho cùng cặp X, S và còn chi phí chấm. Chưa đo hoặc mở R2 tiếp theo bằng hướng này. Ưu tiên xác nhận nếu R13 tạo được ứng viên đủ điều kiện.

### Chỉnh mức theo phân vị ở ô thời gian và tần số

[Tiền lệ](../../learn/v38_19_quantile.md) và [phản biện R16](SELF_REVIEW_R16_DESIGN.md). R13 chỉ dùng mức điều chỉnh tuyến tính theo dải, chưa tách trường hợp cần sửa ở từng vùng khỏi vùng có dự báo bất định. Dùng hai tín hiệu để dự báo trực tiếp ba phân vị mức sạch cục bộ từ các nguồn train. So với mạng một tín hiệu, phép sửa trung vị, độ rộng trung bình theo thời gian và toàn bộ hệ R15. Ước tính 1–6 giờ GPU và 6–18 giờ CPU theo tổng thời gian worker. Có thể dịch phân phối từ crop tới bài dài, làm hỏng nền yếu hoặc độ rộng chỉ đóng vai trò giảm can thiệp. Đóng hướng nếu cả hai ứng viên không vượt cận. Không diễn giải độ rộng thành xác suất bao phủ hoặc ưu thế nghe.

### Lỗi không gian có thể bị che khuất khi đánh giá mono

[Đối chiếu R15](SELF_REVIEW_R15.md) cho thấy cùng điểm PQ và cận SSIM dương vẫn chưa loại trừ vi phạm thuộc tính stereo. [Tài liệu về tổng, hiệu và hướng trái phải](../../learn/v38_20_spatial.md) cho thấy không thể tách vấn đề này chỉ bằng tỷ số RMS. [Thiết kế R17](SELF_REVIEW_R17_DESIGN.md) kiểm theo từng thành phần, giữ nguyên toàn bộ phép so cũ, thêm phép đo mô tả quan hệ pha và phân bố năng lượng giữa hai kênh. Chi phí ước 7–19 giờ CPU cộng dồn. Nếu chỉ sửa được stereo mà không vượt mốc SSIM ở cùng PQ thì không chọn. Không có kết quả trong ghi chú thiết kế này.

### Chia sẻ hệ số lọc giữa hai kênh

[Đối chiếu gần nhất](../../learn/v38_21_spatial_priors.md) và [cơ sở bộ lọc](../../learn/v38_22_shared_filter.md). Ước lượng hai hệ số phức dựa trên quan hệ pha và mức phổ. Vì hai đầu vào có thể có ảnh không gian khác nhau, dùng chung hệ số không bảo đảm an toàn stereo. Thử trên 420 nguồn học, đánh giá 80 nguồn phát triển, giữ 173 đối chứng và toàn bộ cổng. Chi phí dự kiến 1–6 giờ GPU, 7–20 giờ CPU cộng dồn. Dừng thiết kế nếu f100k5 không vượt tiêu chí chính. Chưa kết luận lợi ích của pha nếu thiếu tương phản trực tiếp đã đăng ký.

### Mẫu số trong tỷ số sai số

[Hill, Jost và Efron](../../learn/v38_23_denominator.md) cung cấp cách đọc mức tập trung và ảnh hưởng, không chứng minh thuộc tính nào cần loại. [Thiết kế R19](SELF_REVIEW_R19_DESIGN.md) kiểm liệu số bản thu có thể che khác biệt lớn về đóng góp vào mẫu số. Một CPU riêng tư tối đa một giờ. Chỉ báo mức tập trung và độ nhạy. Không biến chỉ số nồng độ thành cỡ mẫu thống kê, không chọn hệ bằng cách bỏ một nguồn.

### Phân bố thời gian trong từng dải

[Kiểm sau R19](SELF_REVIEW_R19.md) phân biệt sự tập trung của mẫu số và hướng thay đổi của tỷ số. Một quy tắc chọn theo sai số của bài đã nhận dạng sẽ không kiểm được trên dữ liệu mới. [Ghi chép về chuẩn hóa](../../learn/v38_24_time.md) dẫn tới [phương án R20](SELF_REVIEW_R20_DESIGN.md). Học phân bố theo thời gian và kiểm tác dụng của phép bảo toàn năng lượng bằng đối chứng cùng mạng. Chi phí dự kiến từ 1 đến 6 giờ GPU, 7 đến 20 giờ CPU. Rủi ro là giữ cả sai lệch màu phổ của nền và lệch độ dài. Dừng hướng nếu không đạt mọi điều kiện khi đối chiếu toàn bộ đối chứng.

## Ước lượng mức phổ khi giữ cả hai tổng biên

[Lý thuyết và tiền lệ](../../learn/v38_25_marginals.md) gợi ý tách cấu trúc hai chiều khỏi thay đổi chung của đường bao hoặc phân bố tần số. [R21](SELF_REVIEW_R21_DESIGN.md) tái dùng bộ dự báo đã khóa từ R16. Có thể không còn đủ khoảng thay đổi sau khi giữ cả hai biên, hoặc hệ số cuối trở nên quá mạnh. Ước tính 8–24 giờ CPU, tối đa 40, không học thêm. Một ứng viên và cả hai phép bỏ ràng buộc trên cùng dạng sóng nền. Đóng hướng khi trượt phép so đã đăng ký.

[Kiểm thông tin bộ nhiều nhạc cụ](SELF_REVIEW_AAM_FORMAT.md) và [tài liệu gốc](../../learn/v38_27_stereo_sources.md) cho thấy số kênh bản phối cần kiểm riêng với số nhạc cụ. Chưa có cơ sở thay bằng một tập mono để xác nhận khẳng định về stereo.

## Sai khác không gian và độ phẳng phổ

[Phản ví dụ](../../learn/v38_28_width_covariance.md) chỉ ra hai thông tin bị mất khi chỉ so độ rộng và tín hiệu trung bình. [R22](SELF_REVIEW_R22.md) cho thấy sai số độ rộng có thể giảm trong khi sai số ma trận tăng ngay trên cùng đoạn. Cần giữ phạm vi gắn nhãn và điều kiện độ lớn thay đổi. Không đồng nhất một trong hai với cảm nhận thính giác.

Sau [R18](SELF_REVIEW_R18.md), có cơ sở tìm cách giới hạn sự thay đổi phân bố công suất ở từng khung. [Ghi chép](../../learn/v38_29_flatness.md) phân biệt độ phẳng trên công suất stereo với đại lượng của bộ chấm. Kiểm riêng một phiên CPU tối đa một giờ bằng [trường hợp dựng](SELF_REVIEW_SCREEN12_DESIGN.md) trước khi đầu tư vào phép đo phục hồi. Rủi ro gồm đề xuất gần phẳng, chuyển tiếp đột ngột và biến đổi khi phân tích lại. Nếu sai công thức hoặc sai khi ép kiểu, chưa áp dụng trên nhạc.

[screen12](SELF_REVIEW_SCREEN12.md) đã qua phần số học. [R23](SELF_REVIEW_R23_DESIGN.md) có năm phương án được chuẩn bị trước khi xem kết quả gộp T, P. Khác P, dùng đích khoảng phân vị và giữ hai trung bình công suất trong từng khung. Chỉ chạy nếu hai hướng trước không có đề cử. Bác bỏ nếu không qua đủ cổng và so khớp. Chưa có bằng chứng trên nhạc cho phép chỉnh này.

### Đối chiếu các phiên bản trên cùng bản thu

[Đại lượng so sánh](../../learn/v38_31_recording_contrast.md) giúp phân biệt chênh lệch do cấu trúc tập bản thu với liên hệ trong bản. [R24](SELF_REVIEW_R24_DESIGN.md) khóa một cặp và hai biên trước khi tính. Chi phí một CPU tối đa một giờ. Chấp nhận kết quả âm hoặc bất định. Không tách tác động nhân quả của các suy hao đi kèm. [Kiểm danh mục OpenMIC](SELF_REVIEW_OPENMIC.md) cho thấy cần đối chiếu trước khi lọc trường giấy phép và kiểm thêm sự trùng âm thanh khi có nguồn mới.

## Sức mạnh của phép so với đầu vào

[Đối chứng X](../../learn/v38_33_input_control.md) có thể làm đường biên cao hơn ngay cả khi đã có nhiều phép xử lý. [R25](SELF_REVIEW_R25_DESIGN.md) kiểm điều này trên từng tập đối chứng lịch sử. Dùng lại các cặp số và một lần tính FAD cho X trên CPU. Trần một giờ. Báo thay đổi trong phần giao và thay đổi về phạm vi hỗ trợ. Giữ nguyên điều kiện chọn trước đây.

## Đối chứng trên dạng sóng

[Ba tiền lệ và điều kiện khôi phục cặp train](../../learn/v38_34_waveform_comparator.md) gợi ý một đối chứng từ X không nhận teacher, không nhận nhãn, học từ đầu trên crop SonicMaster. Có thể tách ảnh hưởng của họ mô hình khỏi lựa chọn mức xử lý. Dự kiến 1–6 giờ GPU và 6–24 giờ CPU cho huấn luyện, kết xuất và chấm. Rủi ro gồm lệch mẫu, phụ thuộc vị trí, kém đa dạng đoạn huấn luyện và khó có hỗ trợ ở cùng PQ. Nếu không có khoảng so sánh hợp lệ thì chỉ báo các điểm riêng. Chưa đăng ký và chưa đo.

## Nghệ sĩ và độ tin cậy của phép khớp

[Đối chiếu ghi công](SELF_REVIEW_CREDIT_LINKS.md) không tìm được nhóm có hai bản Val đã biết. Tách theo tên chưa giải quyết trùng tên với tập học. Giữ mọi bản và giới hạn kết luận. [Phép chiếu R27](SELF_REVIEW_R27_DESIGN.md) kiểm một rủi ro khác là độ nhạy với sai số trên cả hai trục khi nghiệm khớp đổi cạnh. Dùng một CPU tối đa một giờ trên kho R25. Không đủ kiểm kỹ thuật thì không diễn giải. Giữ lịch xét ứng viên độc lập.

## Có nên thay mức hiệu chỉnh theo tín hiệu?

[Động cơ](../../learn/v38_40_modulation_switch.md) và [phản biện R28](SELF_REVIEW_R28_DESIGN.md) xét hai phép sửa cùng mạng, không học thêm. Cặp quy tắc bù nhau có thể cải thiện một chỉ số bằng cách tập trung vi phạm ở ít bản. Cần so cả hai hướng với hai đầu cố định, biên đầy đủ và bỏ từng bản. Một CPU tối đa một giờ từ dữ liệu số đã có. Chỉ chiều đăng ký trước được xét, trượt thì không đổi dấu.

Kiểm 10:36 VN ngày 16/12. [Trang chủ](https://2027.ieeeicme.org/), [FAQ](https://2027.ieeeicme.org/about/general-faq) và [hướng dẫn tác giả](https://2027.ieeeicme.org/authors/initial-author-instructions) khớp mã băm đã lưu. Chưa xác minh phiếu review 2027. [Mẫu của ICASSP 2027](https://cmsworkshops.com/ICASSP2027/papers/PaperFormat/Template.tex) gọi article và spconf. Gói ZIP của kỳ đó không xác minh được lớp ieeeconf của ICME. Không thay mẫu ICME. Xem [danh mục](source_checks.csv).

## Thay đổi tương quan stereo khi hiệu chỉnh phổ

[Phân tích ba tọa độ của ma trận chuẩn hóa](../../learn/v38_41_covariance_gain.md) dựa trên [R16](SELF_REVIEW_R16.md) và [R17](SELF_REVIEW_R17.md). Kiểm trước khả năng giữ cấu trúc kênh của tín hiệu nền trong mỗi dải mà vẫn thay đổi phân bố công suất. [screen15](SELF_REVIEW_SCREEN15_DESIGN.md) dùng một CPU riêng tối đa một giờ. Đóng hướng nếu nghiệm phụ thuộc hoán vị kênh, không giữ ràng buộc hoặc chỉ trả được hệ số hằng trong các ca bắt buộc. Không tuyên bố tính nhất quán sau phép nghịch.

[Đăng ký R29](SELF_REVIEW_R29_DESIGN.md) chuyển giả thuyết từ tín hiệu dựng sang ba phân bổ cùng công suất dải trên nền b100k5. Hai đối chứng trực tiếp cho phép tách tác động của phép chiếu khỏi tác động trung bình dải. Mức thay đổi so với nền và sai số so với tham chiếu sạch là hai đại lượng khác nhau. Thiết kế này chưa cung cấp bằng chứng về ưa thích của người nghe hoặc khả năng khái quát.

Ngày 17/12, [hướng dẫn ICME 2027](https://2027.ieeeicme.org/authors/initial-author-instructions) bổ sung yêu cầu theo mẫu SPS mới, kể cả đánh số mục và kiểu tiêu đề. Phần văn bản chính bắt buộc 10pt, cấm lựa chọn 9pt. [Nguồn TeX](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) và [PDF mẫu](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj.pdf) khớp bản dùng cho [đối chiếu bố cục](paper/template_comparison.json). [Bài chính](paper/main.tex) đã dùng 10pt và doubleanonymous. Chưa đối chiếu trực tiếp tệp lớp gốc. [Sơ đồ trang](https://2027.ieeeicme.org/sitemap.xml) không đủ để xác minh phiếu chấm. Bốn lần lấy nguồn ghi trong [sổ SHA](source_checks.csv) với tiền tố r29-.

## Dự đoán riêng phân vị của sai phân theo dải và thời gian

[Ghi chú về sai phân có dấu](../../learn/v38_42_signed_contrasts.md) nêu phản ví dụ về phân vị biên và đề xuất bốn phép tổng hợp dùng chung một mạng. So sánh chỉnh mức, làm trơn, chỉ dùng cạnh và dùng cả hai để tách ảnh hưởng ở bước suy luận. Dự kiến một phiên học GPU và ba phiên CPU gồm hai phiên dựng và một phiên gộp. Kiểm nghiệm lưới nhỏ với hệ tuyến tính trực tiếp. Nếu hệ kết hợp trượt ngưỡng hoặc cận cùng PQ, không chuyển sang chọn đối chứng. Chưa có đăng ký hoặc kết quả.

## Pha chung của hai kênh sau khi thay mức

[Điều kiện tối ưu từng ô](../../learn/v38_45_shared_phase.md) cho thấy chỉ áp phép chiếu nhất quán một lần trước STFT nghịch không làm thay dạng sóng trong số học lý tưởng. Cần một bước phi tuyến. [Thiết kế kiểm kỹ thuật](SELF_REVIEW_SCREEN18_DESIGN.md) tách giữ mức, xoay pha chung, xoay ngược và thay độc lập. Một CPU tối đa một giờ, không dữ liệu. Nếu sai số vượt trần, chưa thử trên nhạc. Nếu đạt, vẫn phải đánh giá liệu có thay đổi thực, có gì mới so với khôi phục pha quen thuộc và cách bác bỏ bằng đối chứng ở cùng PQ. Không dùng kết quả dựng để chọn bộ dự báo hoặc tham số.

[Đối chiếu tên tệp piano](SELF_REVIEW_SMD_DIRECTORY.md) cho thấy nhiều định dạng có thể chỉ là một bản, và các bản khác tên có thể cùng người đàn. Giữ mã bản thu làm đơn vị bắt buộc khi đăng ký. Phải báo riêng mức tập trung theo nghệ sĩ và giới hạn của dữ liệu không lời.

## Kiểm pha bằng đối chứng cùng lệnh mức

[Đối chiếu bốn toàn văn](../../learn/v38_46_spatial_phase_controls.md) cho thấy đã có tiền lệ tìm góc chung từ tích trong đa kênh. Không nhận công thức góc làm đóng góp mới. [R32](SELF_REVIEW_R32_DESIGN.md) dùng cùng độ lớn trước tổng hợp với free29, thêm góc liên hợp và góc riêng để kiểm vai trò của dấu và ràng buộc trái phải. Cần đo lại chênh pha với bản sạch sau ghi PCM24 và ghi cả đoạn có trọng số tham chiếu bằng không. Chỉ báo kết quả phụ nếu đủ điều kiện diễn giải. Không thay đối chứng ở cùng PQ bằng chỉ số pha. Hai CPU dựng trên chủ nguồn, một CPU tổng hợp sau bằng chứng của [R29](SELF_REVIEW_R29_DESIGN.md) và [R31](SELF_REVIEW_R31_DESIGN.md), tối đa 18 giờ cộng dồn. Nếu trượt, dừng hướng một bước và không chỉnh số lần lặp.

[Kết quả đối chiếu tác phẩm](../../learn/v38_47_piano_repertoire.md) cho thấy một mã mục lục có thể gắn với nhiều tên tệp ở cả hai kho. Chọn theo điều kiện không trùng tên sẽ vừa bỏ sót vừa có thể làm lệch danh sách tác phẩm. Giữ riêng ba trường khi lập hồ sơ xác nhận gồm tác phẩm, lần diễn và bản thu hoặc bản sao.

[R33](SELF_REVIEW_R33_DESIGN.md) kiểm xem việc tính lại đối chứng có liên quan đến đảo dấu so với hỗn hợp cố định trong đa số lần chênh lệch tối ưu không dương hay không. Dùng hai đầu mút giữ nguyên làm trung gian khi có nghiệm. Một CPU tối đa một giờ. Phép so chỉ mô tả R23 đã biết. Nếu không tái hiện được cận và các lần bỏ nguồn, không diễn giải cơ chế.

[Đã kiểm R33](SELF_REVIEW_R33.md). Trong các lần F dương và M không dương, cặp cũ mất khả năng khớp ở 2.208 trên 2.224 lần. Không thay cặp tối ưu bằng đối chứng cố định hoặc bỏ các lần không thể giữ hai đầu mút. Hai cách tính khoảng giữ cùng dấu cận dưới cho ba phép so có đủ hỗ trợ. Chưa giải quyết thiên lệch do chọn mô hình trên cùng dữ liệu.

[R30](SELF_REVIEW_R30.md) tách thay đổi độ rộng hiệu chỉnh khỏi thay đổi danh sách đối chứng. Cùng độ rộng, cả hai cận R16 vẫn dương khi có X, đều mất khi so với mọi hệ khác. Các ứng viên tiếp theo phải xét toàn bộ danh sách đã biết theo thiết kế. Giữ đối chứng đơn giản cùng cơ chế để có thể bác bỏ vai trò của thành phần bổ sung.

[Suy ra từ phân tích cực](../../learn/v38_49_local_stereo.md), có thể chiếu một đề xuất về cùng Gram thực của hai kênh ngay trong miền thời gian. Điều kiện này không kiểm soát độ phẳng phổ, đỉnh hay chất lượng nghe. [screen20](SELF_REVIEW_SCREEN20_DESIGN.md) chỉ kiểm 12 tín hiệu dựng trên một CPU tối đa một giờ trước khi cân nhắc giả thuyết thực nghiệm.

[Kết quả R31](SELF_REVIEW_R31.md) cho thấy so với chính bộ dự báo bỏ một thành phần có thể cho hiệu SSIM dương đồng thời PQ giảm. Tại cùng PQ với 201 đối chứng, hiệu là −0,001817 [−0,002783, −0,001111]. Vì vậy các phép tháo thành phần tiếp theo cần cả so trực tiếp và đường biên tại cùng PQ.

[Kiểm screen20](SELF_REVIEW_SCREEN20.md) đạt 36 trường hợp trên tín hiệu dựng. Ở ca quá tải, sai lệch Gram toàn sóng sau ghi lớn hơn 0,0148 với cả ba cách. Cần phân biệt chặn đỉnh lúc xuất tệp và [thuộc tính clip](../../learn/v38_29_flatness.md) dựa trên độ phẳng phổ. Không có bằng chứng cho phép dự đoán đại lượng sau từ đại lượng trước. [Điều khoản truy cập FMA](../../learn/v38_50_fma_permissions.md) cũng hạn chế cách kiểm hàng loạt. Ba trang mẫu chỉ hỗ trợ kiểm định danh, chưa có căn cứ dùng các bản đó trong R3.

[R34](SELF_REVIEW_R34_DESIGN.md) hỏi liệu áp điều kiện sau bước tổng hợp, trên các đoạn ngắn, có giữ đủ cải thiện SSIM ở cùng PQ trong khi đạt cả ngưỡng thuộc tính. Rủi ro chính là giữ cả sai số của nền và phát sinh sai số mới tại biên. Ba phiên dựng và một lần gộp, tối đa 18 giờ CPU cộng dồn. Chỉ xét lapped34. Không xem quan hệ hai kênh tốt hơn với nền hoặc qua kiểm đồng nhất như bằng chứng tăng chất lượng.

[Đối chiếu các ấn bản](../../learn/v38_51_bach_editions.md) cho thấy đơn vị bản thu, tệp, tác phẩm và mã lưu trữ khác nhau. Cần kiểm riêng dấu vết phiên thu, các cách ghép hoặc tách bài và khả năng phụ thuộc theo người biểu diễn trước khi dùng khoảng lấy mẫu lại theo bản cho một tập mới.

[AlbumDB và ChoraleBricks](../../learn/v38_52_album_units.md) giúp phân biệt bản phối hoàn chỉnh được phát hành với các cách phối lại dựa trên cùng một nhóm thành phần. [Kiểm 10 tên bài AlbumDB](SELF_REVIEW_ALBUM_CATALOG.md) chưa thấy trùng tên rút gọn trong 500 bản lịch sử. Còn thiếu thông tin nghệ sĩ, nguồn ngoài và đối sánh tín hiệu. Không dựa vào mười tên để chốt R3.

[R32](SELF_REVIEW_R32.md) cho một trường hợp sai số chênh pha giảm sau xuất nhưng sai số độ rộng tăng, trong khi cận dưới SSIM tại cùng PQ vẫn âm. Một cải thiện về pha riêng lẻ chưa cho thấy lợi ích nghe hoặc ưu thế trên tập mới. Cần giữ riêng từng thuộc tính và đo lại trên cả nền lẫn bản sạch trong R34.

[R34](SELF_REVIEW_R34.md) cho thấy có thể thay đổi dấu của chênh SSIM chỉ bằng hai đối chứng mới khi vẫn có đủ hỗ trợ ở cùng PQ. Đồng thời, giữ mômen của đầu ra nền làm tăng khoảng cách tới bản sạch so với đề xuất ban đầu. Dừng hướng này. Một kiểm tra tiếp theo cần phân biệt thay đổi do thêm hệ xử lý thực sự mạnh hơn với tác dụng mở rộng dải PQ. [Hai danh mục giọng hát](../../learn/v38_54_stereo_takes.md) cho thấy sự khác biệt giữa số bản phối và số lần thu độc lập.

[Dự đoán cân bằng bản sạch](../../learn/v38_55_clean_balance.md) kiểm giả thuyết về độ tin cậy phụ thuộc mức của hai quan sát đầu vào. Đối chiếu một quy tắc không học, một hồi quy cộng và một hồi quy có tích chéo trên cùng đề xuất free29, giữ công suất từng ô trước tổng hợp. Kiểm trên tệp PCM24 vì không có bảo đảm đạt đích theo dải sau xuất. [R35](SELF_REVIEW_R35_DESIGN.md) giới hạn năm phiên trong 24 giờ CPU cộng dồn, không dùng GPU. Rủi ro là các ô gần im lặng có trọng số lớn trong sai số và mức cân bằng không dự đoán được chất lượng. Đóng hướng khi trượt ngưỡng điểm hoặc cận so ghép. Không nhận tính mới cho ridge hay biểu diễn mid/side.

[Phản biện phép học](SELF_REVIEW_R35_FIT.md) tách nghiệm của hệ phương trình khỏi hiệu quả sau xuất. Phép kiểm thứ hai phải tách các lần ghép PQ mới có nghiệm khỏi thay đổi SSIM của đối chứng trong miền đã có nghiệm, chỉ xét đảo dấu khi cả hai chênh lệch cách không trên 1e−9. [Sáu tập hành khúc](../../learn/v38_56_sousa_formats.md) cũng minh họa vì sao tên tệp, tên bài và lần thu phải được kiểm riêng trước khi tính quy mô tập xác nhận.

[Đối chiếu ấn bản Musopen](../../learn/v38_57_musopen_editions.md) cho thấy cả hai nguy cơ khi kiểm trùng. Hai bản ghi có thể có chung gói dù khác tên và URL quyền. Hai kho cùng chương trình vẫn có thể không trùng cặp kích thước và CRC32 nào. Không dùng kiểm âm tính ở cấp byte để chứng minh độc lập giữa các lần thu.

## Thay đổi theo thời gian khi các dự đoán đồng thuận

[Ghi chép](../../learn/v38_58_view_agreement.md) và [phản biện trước đo](SELF_REVIEW_R36_DESIGN.md). Giữ ngữ cảnh phổ của free29 để kiểm xem phân bố theo thời gian của cùng một năng lượng hiệu chỉnh có thay đổi chất lượng hay không. Một đường dùng tích chéo của bốn dự đoán quanh A0, đường kia giữ hằng số theo đoạn. Chỉ đường đầu được xét. Sai lệch chung của các dự đoán và mất hiệu chỉnh ở đoạn khó là hai rủi ro chính. Hai phiên dựng và một phiên gộp, trần cộng dồn 16 giờ CPU. Đóng nếu thiếu bất kỳ điều kiện điểm hoặc so sánh cùng PQ. Không hiệu chỉnh thêm theo điểm R35.

## Mức thấp và các dải chồng lấn

[Suy dẫn](../../learn/v38_60_band_response.md) cho hệ ba đường chéo xác định dương và một chặn hệ số tiến về 0 khi giảm đều công suất. Đây là giả thuyết kỹ thuật cho mục tiêu bậc hai. [Kiểm riêng](SELF_REVIEW_SCREEN21_PREFLIGHT.md) cần phân biệt giữa ảnh hưởng chồng lấn và điều tiết theo mức. So với phép thay đường chéo bằng tổng hàng trên cùng lệnh. Trần một giờ CPU. Chặn từng ô không bảo đảm độ phẳng mono sau tổng hợp. Chỉ xem xét phát triển nếu mọi kiểm tra đạt. Nếu chuyển sang học, cần chỉ rõ đại lượng của bản sạch được dự báo, đối chứng cùng đích và cùng chi phí, điều kiện bác bỏ về dự báo sau xuất cùng với các điều kiện chọn chưa đổi.

[Kiểm nhạc công](SELF_REVIEW_ENSEMBLE_CATALOG.md) cho thấy phân hoạch theo tiêu đề không tách được ban nhạc. Bằng chứng xác nhận phải ghi rõ đơn vị suy rộng. Các bản phối của một buổi thu cần giữ cùng nhóm khi xác định đơn vị nguồn và báo độ nhạy.

## Sai số của lệnh và sai số sau xuất

[Phân tích cận](../../learn/v38_61_mel_after_export.md) chỉ ra trường hợp hai phép giải có cùng giá trị dù dải chồng lấn. Để thử giả thuyết dự báo đường bao mono, dự kiến một CPU học, ba CPU dựng và một CPU tổng hợp, ngân sách tối đa dự kiến 24 giờ CPU cộng dồn theo quy mô [R35](SELF_REVIEW_R35_DESIGN.md). Hai đối chứng riêng giữ nguyên dự báo hoặc giữ nguyên phép giải. Rủi ro chính là dự báo phân bố dải tốt hơn nhưng sai số không giảm sau xuất, hoặc thay đổi thành phần hiệu khi mono triệt tiêu. Nếu không giảm sai số sau xuất với độ bất định theo nguồn, không quy lợi ích cho cơ chế. Không mở phép học nếu kiểm kỹ thuật thất bại. Chưa có quyết định R2 mới.

[Kiểm buổi diễn](SELF_REVIEW_CONCERT_CATALOG.md) phát hiện hai mã trỏ cùng trang và khác biệt nhãn quyền theo phiên bản. Tiếp tục kiểm nguồn ở cấp bản phát hành và bản ghi. Chưa chọn R3.

## Phiếu phản biện và phụ thuộc bản thảo

Ngày 17/12, kiểm [trang chủ](https://2027.ieeeicme.org/), [FAQ](https://2027.ieeeicme.org/about/general-faq) và [tài liệu của SPS](https://signalprocessingsociety.org/events/conference-workshop-author-resources). Phần chữ của trang chủ sau bỏ script, style, thẻ HTML và gộp khoảng trắng khớp lần kiểm ngày 16/12 dù byte khác nhau. FAQ trùng cả byte. Chưa có phiếu phản biện ICME 2027 trong những trang này. Trang SPS và [hướng dẫn tác giả](https://2027.ieeeicme.org/authors/initial-author-instructions) trỏ cùng tên rút gọn SPSpapertemplate. Nguồn công khai của [Overleaf](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj) cho nội dung tệp ví dụ. Không có liên kết trực tiếp tới tệp lớp trong các địa chỉ đã đọc. Kiểm liên kết rút gọn gặp lỗi TLS, địa chỉ thử thêm hậu tố .zip trả 404. Giữ [đối chiếu bố cục](paper/template_comparison.json) riêng khỏi yêu cầu đối chiếu mã băm của lớp gốc. Chưa có căn cứ nâng mức tự đánh giá.

## Sai số tính toán và độ lớn hiệu ứng

[Screen21](SELF_REVIEW_SCREEN21.md) xác nhận có thể giải hệ dải bằng khử tam đường chéo. Chênh lớn nhất với phép giải dày trên các khung kiểm là 6,66134 × 10⁻¹⁶. Hiệu ứng trên hàm mục tiêu ở hai ca nhiễu chỉ cỡ 10⁻⁴ tại khung có lợi nhất. Đổi bộ giải chưa có căn cứ là đóng góp chính. Tách tác dụng của đích học khỏi việc thực thi lệnh bằng hai phép giải với cùng dự báo, kiểm lại sau ghi và giữ đối chứng không học. Cần đăng ký trước cho mọi phép đo trên nhạc.

## Phân biệt mức chung và hình dạng phổ

[Phân tích mới](../../learn/v38_63_bounded_shape.md) cho thấy trừ trung bình rồi chặn riêng từng dải có thể tạo thành phần mức chung. Chiếu một lần lên giao của hai ràng buộc cho nghiệm duy nhất về lệnh, kể cả khi mức chung không duy nhất. Không có bảo đảm giữ công suất dạng sóng. Cần kiểm sai lệch sau xuất với cùng dự báo và đo riêng đóng góp của bộ giải. Nếu lệnh không thỏa ràng buộc hoặc hai đường không phân biệt được trên cả tín hiệu nhiễu đã dựng, chưa có căn cứ chi phí cho hai nhánh dựng trên nhạc.

Đối với xác nhận, [screen22](SELF_REVIEW_SCREEN22.md) đối chiếu được thống kê theo bản với cách cộng số nguyên trước trên tám hệ mỗi ca. Kiểm lỗi thứ tự đòi hỏi chữ ký danh mục ban đầu độc lập với bảng đo, chưa bảo đảm mã đó đại diện đúng buổi thu. Giữ riêng điều kiện trùng bản, quyền xử lý, số liệu FAD và kiểm thống kê thực tế.

## Sai số trung bình theo dải và lỗi độ rộng

[R35](SELF_REVIEW_R35.md) cho thấy hai hiệu trái chiều trên cùng cặp share35 và free29 sau xuất. Giảm sai số tuyệt đối của tỷ lệ công suất trung bình trên dải và khung có thể đi kèm tăng sai số độ rộng ở mức đoạn. Trọng số theo ô và cách gộp năng lượng khác nhau. Chưa tách được đóng góp của bước chặn lệnh, làm trơn và tổng hợp. Không dùng việc giảm sai số trên linear35 để chọn hệ.

[Screen23](SELF_REVIEW_SCREEN23.md) cho thấy có thể đo chênh lệch sau xuất khi giữ nguyên lệnh. Cần giữ riêng ba so sánh khi nghiên cứu hình dạng Mel. Đối chiếu đích dự báo với bản sạch để kiểm năng lực dự báo. Đối chiếu yêu cầu và lệnh sau chiếu để đo phần bị cắt. Đo lại bản xuất với cả đích khả thi và bản sạch để tách lỗi thực thi khỏi sai số cuối. Đánh giá clip và stereo riêng ngay cả khi tổng lệnh bằng 0.

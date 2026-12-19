# Hồ sơ nghiên cứu D01–D025 (bản lưu cũ, cập nhật ghi chú trạng thái)

**Phạm vi:** chuyển toàn bộ 5 phần cẩm nang chi tiết ngày 16/12/2026 sang Markdown để có thể đọc trên GitHub. Từng chương ghi giả thuyết, triển khai, kết quả và bước kế. Các kết quả lịch sử dựa trên hồ sơ thí nghiệm đã có; tên nguồn được giữ ở cuối mỗi phần. Không đồng nhất giao thức/metric khác nhau.

> **Cập nhật ngày 19/12/2026:** Các câu nói “chưa có B20” ở phần lịch sử là trạng thái cũ: B20 đã hoàn thành. Xem [báo cáo tổng hợp mới](RESEARCH_REPORT_D01_D028.md) và [D026/D027/TRACE](D026_D027_TRACE.md). Giữ nguyên nhận xét nghe lịch sử có nhãn; không phải blind MOS.

## DOC — Cách đọc 25 chặng nghiên cứu

> Nếu chỉ nhớ một điều, hãy nhớ rằng mỗi lần đổi câu hỏi, ta cũng phải đổi cách đọc con số. Một bản nhạc nhỏ tiếng có thể ít sai số hơn mà vẫn làm mất tiếng violin.

### Ba câu hỏi đi xuyên suốt

**Bản thu có còn là chính nó?** Từ D01 đến D012, ta kiểm tra xem sau khi cắt đoạn, nén, giải mã và ghép lại, tiếng trống có còn đúng thời điểm, giọng hát có còn rõ, kênh trái và phải có còn đúng tương quan. Muốn biết mô hình sửa nhạc có tốt không, trước hết phải biết bản thân đường xử lý đã làm hỏng bao nhiêu.

**Bản sửa có thêm giá trị gì?** Từ D013 đến D018, ta thử lấy lại phần thông tin mất đi bằng phép cộng đơn giản, mạng học được và bộ lọc DSP. Các đối chứng buộc mạng phức tạp phải giải thích vì sao nó tốt hơn một phép trộn rẻ tiền.

**Có thể dùng cùng một hệ thống cho bài lạ?** Từ D019 đến D025, ta kiểm tra riêng phục hồi và mastering, nhiều loại hỏng, độ mạnh khác nhau, lỗi chồng nhau, bản dài và đầu vào gần sạch. Chọn được một phương pháp tốt sau khi nghe GT vẫn chưa giải quyết được việc tự xử lý bài mới.

### Chọn lối đọc

| Bạn đang cần | Đọc trước | Câu hỏi nên giữ trong đầu |
| --- | --- | --- |
| Hiểu SonicMaster | Cơ chế → D01–D06 | Âm thanh thay đổi ở khâu nào? |
| Hiểu KVAE và WRP | D08–D015 | Giữ chi tiết bằng cách gì? |
| Hiểu DSP và Hybrid | D017–D023 | Thành phần nào thực sự giúp? |
| Đọc kết quả mới | D024–D025 và phần nghe | Có đánh đổi âm sắc lấy âm lượng? |
| Tra cứu con số | Phụ lục chỉ số và nguồn | Đo với ai, trên bao nhiêu bài? |

### Quy ước để tránh đọc nhầm

Mã D012 tương ứng cách viết D0.12. Hậu tố A, B, C hay .1 là nhánh của cùng câu hỏi. Thứ tự dưới đây theo quan hệ ý tưởng, một số nhánh được chạy song song. **D01** là mục tra cứu cho hồ sơ mở đầu D0 và khoảng trống D0.1. D09 và D016 có mức bằng chứng khác các chương còn lại.

> **Lưu ý:** Các mục “kỳ vọng” diễn giải giả thuyết từ thiết kế khi không có dự đoán định lượng lưu trước. Chỉ các mục kết quả có báo cáo đi kèm mới được coi là số đã đo. Số thập phân dùng dấu phẩy.


**Hồ sơ nguồn:** SonicMaster_D0_Official_VAE_Diagnostics.zip; SonicMaster_D0_2_Timebase_Reports.zip; D017B1_FAST_FULL_Reports.zip; D025B19_FULL_Reports.zip.

## SM — Một đoạn nhạc đi qua SonicMaster thế nào?

> Hãy hình dung một câu hát có tiếng trống ở giây 22. Hai cửa sổ 0–30 và 20–50 giây cùng nghe thấy tiếng trống đó. Đầu ra cuối cùng cần giữ đúng một lần đánh tại giây 22.

### 1. Đọc và chia âm thanh

Tệp stereo có hai dãy số mô tả biên độ theo thời gian. Với 44.100 mẫu mỗi giây, một giây stereo chứa 88.200 giá trị. Ký hiệu **x** là bản đầu vào bị hỏng, **g** là bản sạch đi kèm (GT, ground truth), **y** là đầu ra. Trong bài toán thực tế mô hình chỉ được biết x và những điều kiện đã cho phép, chẳng hạn câu lệnh mô tả mong muốn.

### 2. Nén bằng VAE

Encoder biến nhiều mẫu âm thanh thành dãy số gọn hơn gọi là **latent**. Decoder chuyển dãy này trở lại âm thanh. Cặp này gọi là VAE. Trong nghiên cứu có thể giữ cách mã hóa cố định để hạn chế ngẫu nhiên. Một kênh latent là một chiều đặc trưng học được. Không thể mặc định kênh số 7 là tiếng trống hay giọng hát.

`VAE_ONLY(x) = Decoder(Encoder(x))`

Nếu chỉ đi một vòng như trên mà tiếng “s” đã đục, ta biết một phần tổn thất xuất hiện ngay trong quá trình biểu diễn. Cần thử riêng bước phục hồi để xem nó bù lại được bao nhiêu.

### 3. Sửa latent bằng Flow

Mạng dự đoán một hướng thay đổi dựa trên trạng thái hiện tại, thời điểm của quá trình và điều kiện. Văn bản được mã hóa thành đặc trưng. Ở nhiều phép thử đầu kỳ, nghiệm được cập nhật bằng 10 bước Euler. Mỗi bước cộng một lượng thay đổi nhỏ theo hướng dự đoán. Một phần thông tin đoạn trước có thể đi vào đoạn sau, gọi là **carry**.

`z tiếp theo = z hiện tại + bước thời gian × vận tốc dự đoán`

### 4. Giải mã và ghép

Decoder trả lại sóng âm. Phần hai đoạn cùng phủ được tăng dần trọng số đoạn mới và giảm dần đoạn cũ. Cuối cùng mới so với GT. D02 phát hiện và sửa sai lệch thời gian ở khâu này.

> **Lưu ý:** E0 là mốc SonicMaster trong từng giao thức. Tên đầy đủ như E0_OFFICIAL, E0_FIXED, E0_GENERIC_30 rất quan trọng vì chúng có thể khác cách ghép, cửa sổ, prompt hoặc điều kiện suy luận.


**Hồ sơ nguồn:** SonicMaster_D0_Official_VAE_Diagnostics.zip; SonicMaster_D0_2_Timebase_Reports.zip; SonicMaster_D063_FullTrack_Reports.zip.

## D01 — Điều gì làm bản dài mất độ trung thực?

> Hồ sơ gốc mang mã D0, nhánh chẩn đoán VAE theo đúng đường suy luận chính thức. Mình chưa tìm được gói kết quả riêng xác nhận D0.1, nên đặt D0 ở đây để mở đầu và giữ rõ tên gốc.

### Bối cảnh và kỳ vọng

Trước chuỗi D, các thử nghiệm A1/A1.1 và A2 đã thay cách cắt, nối, trộn hoặc cân âm. Lợi ích nhỏ và chưa ổn định. Nếu cải tiến chỗ nối mà cả nội dung bên trong đoạn cũng đã biến dạng, ta khó biết nên sửa tiếp ở đâu. D0 tách lỗi do mã hóa, bước phục hồi và cách ghép.

### Thiết kế bốn đường đi

Dùng **Longform32**, gồm 32 cặp bản hỏng và bản sạch dài 90 giây, stereo 44,1 kHz. Giữ cùng cách chia và nối khi so các nhánh dùng VAE. COPY trả nguyên x để biết lỗi đã có trước khi can thiệp. E0_OFFICIAL chạy cả SonicMaster. VAE_INPUT bỏ bước Flow. VAE_GT đưa bản sạch qua VAE để đo mức hỏng phát sinh ngay cả khi đầu vào sạch.

| Đầu ra so với GT | MSE ↓ | MR-STFT ↓ | SI-SDR ↑ dB |
| --- | --- | --- | --- |
| COPY | 0,00422 | 0,20992 | 15,68 |
| E0_OFFICIAL | 0,05892 | 0,77056 | −18,04 |
| VAE_INPUT | 0,07451 | 0,68177 | −17,14 |
| VAE_GT | 0,08073 | 0,66710 | −17,16 |

Bản official lưu PCM16, trong khi các bản VAE ở dạng số thực. D0 còn phải cắt độ dài E0 để chấm. D02 dùng các đoạn giải mã chung ở dạng số thực nhằm loại bớt hai khác biệt kỹ thuật này.

### Kết quả có gì lạ?

VAE_GT đã được cho bản sạch nhưng vẫn lệch rất xa bản sạch. Thậm chí MSE cao hơn E0. Có thể là VAE làm mất thông tin, cũng có thể bản tái tạo đang bị đặt sai thời điểm. Một tiếng trống giống hệt nhưng trễ vài chục mili giây vẫn bị phép trừ từng mẫu phạt nặng.

### Đóng góp và hướng tiếp

D0 tạo bộ đối chứng có khả năng phát hiện lỗi nằm ngoài mạng phục hồi. Việc tiếp theo là giữ nguyên các đoạn đã giải mã rồi ghép bằng hai cách. Nếu điểm thay đổi nhiều, ta có bằng chứng trực tiếp cho vai trò của bước ghép.

> **Lưu ý:** VAE_GT chỉ dùng chẩn đoán. Không được đưa GT vào thuật toán phục hồi bài mới. Những số âm ở bảng thuộc phiên bản ghép ban đầu.


**Hồ sơ nguồn:** SonicMaster_D0_Official_VAE_Diagnostics.zip; SonicMaster_Q1_Quality_Gating_Reports.zip; SonicMaster_D0_2_Timebase_Reports.zip.

## D02 — Đặt lại từng đoạn đúng thời điểm

> Một sai lệch ngắn ở mỗi đoạn có thể tích lũy thành tiếng trống đến sớm rõ rệt ở cuối bài. D02 giữ nguyên âm thanh đã giải mã và chỉ thay cách đặt chúng lên trục thời gian.

### Từ 30 giây đến sai số 2.040 mẫu

Cửa sổ 30 giây tại 44.100 Hz theo lý thuyết có 1.323.000 mẫu trên mỗi kênh. Một đầu ra điển hình của bộ giải mã có 645 × 2.048 = 1.320.960 mẫu. Chênh 2.040 mẫu tương ứng **46,26 ms**. Đây là chênh lệch kích thước lý thuyết. Ước lượng độ lệch bằng tương quan bao năng lượng trong hồ sơ ở mức khoảng 40 ms mỗi bước.

Nếu lấy độ dài thực trả về, trừ 10 giây chồng lấn rồi nối tiếp, đoạn kế tiếp có thể bắt đầu sớm. Với bốn bước, phép tính minh họa cho mức lệch gần 185 ms. Không phải mọi điểm đo thực đều lệch đúng giá trị này.

### Thuật toán ghép theo mốc đầu vào

**MATCHED** tái hiện cách nối cũ bằng chính các đoạn dùng so sánh. **FIXED** đặt đoạn thứ k tại mẫu k × 882.000, tức 0, 20, 40, 60, 80 giây. Cộng tín hiệu có trọng số tại từng mẫu được phủ, chia cho tổng trọng số ở đó rồi lấy đủ chiều dài đích. Giữ nguyên trọng số mạng, prompt, seed và dữ liệu dạng số thực.

| Cùng 32 bài, so với GT | MSE ↓ | MR-STFT ↓ | SI-SDR ↑ dB |
| --- | --- | --- | --- |
| E0_MATCHED | 0,05892 | 0,77056 | −18,04 |
| E0_FIXED | 0,02614 | 0,61460 | 2,32 |
| VAE_INPUT_FIXED | 0,01824 | 0,36474 | 4,52 |
| VAE_GT_FIXED | 0,01711 | 0,30964 | 5,21 |

### Kết quả và quyết định

MSE của E0 giảm khoảng **55,6%**, điểm Mel-SSIM tăng từ 0,42002 lên 0,55591. Hướng cải thiện MSE xuất hiện trên 32/32 bài. Dù đã sửa đồng hồ, VAE_GT vẫn khác 0 và E0_FIXED vẫn thua COPY về độ gần GT.

> **Lưu ý:** Từ đây, mọi so sánh về chất lượng cần ghi phiên bản ghép. D03 chuyển sang hỏi phần sai số còn lại có bao nhiêu đến từ âm lượng và phổ tần.


**Hồ sơ nguồn:** SonicMaster_D0_2_Timebase_Reports.zip; SonicMaster_D0_Official_VAE_Diagnostics.zip.

## Q11 — Nhánh Q1.1 và bẫy của phép trộn

> Q1 là nhánh song song. Q1.1 chạy lại ý tưởng sau khi đã sửa thời gian. Nó đặt ra câu hỏi quan trọng cho D011, WRP và Hybrid sau này.

### Vì sao thử cổng trộn?

Mô hình có thể cải thiện tiếng nền trong một câu hát nhưng làm đục tiếng chũm chọe ngay sau đó. Nếu ta nhận ra lúc nào nên tin đầu ra, ta có thể ưu tiên nó ở chỗ tốt và giữ nhiều đầu vào ở chỗ còn lại. Đại lượng điều khiển mức tin tưởng gọi là **gate**.

`Ví dụ trộn sóng âm y = (1 − w) × x + w × E0_FIXED`

Với w = 0,5, mỗi mẫu nhận một nửa từ mỗi bên. Nếu tiếng trống đã lệch pha, hai tín hiệu có thể triệt tiêu nhau. Bởi vậy D02 là điều kiện quan trọng để đánh giá phép trộn công bằng.

### Những cách đã thử

**TIME** thay mức trộn theo thời gian. **MAG** làm việc với độ lớn phổ để có thể tin một số dải hơn các dải khác. **DSP** dùng các quy tắc xử lý tín hiệu. Đối chứng GLOBAL50 ở nhánh này dùng trọng số cố định trên sóng âm. Giả thuyết là chọn thích nghi sẽ giúp hơn cách chia đều.

| Mốc và biến thể | MSE ↓ | Cách đọc |
| --- | --- | --- |
| COPY | 0,00422 | Sai số vốn có của đầu vào |
| GLOBAL50 | 0,00981 | Trộn sóng âm cố định |
| Q1.1 TIME | 0,02329 | Điều chỉnh theo thời gian |
| Q1.1 MAG | 0,02404 | Điều chỉnh trong miền phổ |
| Q1.1 DSP | 0,02393 | Điều chỉnh bằng quy tắc |
| E0_FIXED | 0,02614 | Sau sửa trục thời gian |

### Điều rút ra

Ba cổng đều cải thiện MSE so với E0_FIXED nhưng kém phép chia đều. MAG chỉ vượt GLOBAL50 về Mel-SSIM trên 1/32 bài. Một cổng thường xuyên đặt trọng số quá cao cho E0 sẽ rất khó giữ được chi tiết của đầu vào.

> **Lưu ý:** Tên GLOBAL50 được dùng lại ở các nhánh sau cho cách giảm bước thay đổi của Flow. Hai phép tính ở hai vị trí khác nhau và cho ra hai tín hiệu khác nhau.


**Hồ sơ nguồn:** SonicMaster_Q1_Quality_Gating_Reports.zip; SonicMaster_Q1_1_FIXED_Quality_Gating_Reports.zip; SonicMaster_D0_2_Timebase_Reports.zip.

## D03 — Âm lượng hay cách chia đoạn làm sai số tăng?

> Sau D02, hình dạng thời gian đã đúng hơn. Nếu phần lớn chênh lệch chỉ là bản ra nhỏ tiếng, tăng một hệ số chung có thể hạ MSE mà không cần huấn luyện lại.

### Thử nghiệm A · cân mức trên các đoạn trích

RMS là căn trung bình bình phương các mẫu, phản ánh độ lớn tín hiệu. Nhân đầu ra với RMS(x) chia RMS(y), giới hạn ±12 dB. Một nhánh khác dùng RMS(g) để biết điều gì xảy ra nếu được biết mức sạch. EQ chia phổ thành dải và hạn chế mức bù. D03 chấm ba đoạn 8 giây tại 8, 38 và 72 giây mỗi bài.

| Biến thể | MSE ↓ | MR-STFT ↓ | SI-SDR ↑ dB |
| --- | --- | --- | --- |
| E0_FIXED | 0,02571 | 0,61676 | 3,10 |
| Cân RMS theo x | 0,02192 | 0,47617 | 3,10 |
| Cân RMS theo GT | 0,02211 | 0,45560 | 3,10 |
| EQ theo x, giới hạn 3 dB | 0,02275 | 0,53127 | 3,04 |
| COPY | 0,00414 | 0,20746 | 16,37 |

MSE giảm sau cân RMS, trong khi SI-SDR giữ nguyên. Đó là tính chất của chỉ số cho phép hiệu chỉnh hệ số chung khi so hai tín hiệu. Dải 8–22 kHz vẫn hụt khoảng 7,22 dB sau cân mức. Tăng âm lượng toàn bài không thể tự dựng lại chi tiết đã mất.

### Thử nghiệm B · VAE tự tái tạo

Lấy 32 bài × 3 mốc 5, 35, 65 giây × 2 nguồn sạch/hỏng × 4 cấu hình, tổng 768 lượt. Với đoạn đánh giá 20 giây, so một lượt liền, cửa sổ 10 giây không chồng và hai cấu hình chồng nửa cửa sổ. Đích lần này là **chính nguồn đã đưa vào VAE**.

| Cửa sổ và độ chồng | MSE nguồn sạch ↓ | MSE nguồn hỏng ↓ |
| --- | --- | --- |
| Một đoạn 20 giây | 0,01877 | 0,01469 |
| 10 giây, chồng 0 | 0,01879 | 0,01474 |
| 20 giây, chồng 10 | 0,01702 | 0,01333 |
| 10 giây, chồng 5 | 0,01621 | 0,01273 |

> **Lưu ý:** Chồng lấn giúp tái tạo trong bài thử này. D04 cần kiểm tra mức bù khi phải giữ đỉnh an toàn. Hiệu quả phục hồi lỗi thực vẫn là câu hỏi riêng.


**Hồ sơ nguồn:** SonicMaster_D0_3_Loudness_VAE_Isolation_Reports.zip; SonicMaster_D0_2_Timebase_Reports.zip.

## D04 — Có thể bù phần mất bằng bộ lọc đơn giản?

> D03 cho thấy khớp năng lượng giúp nhiều. Nhưng nếu tăng âm lượng làm đỉnh tiếng trống vượt ngưỡng, biên độ sẽ bị cắt. D04 đưa giới hạn đỉnh vào phép thử.

### Cách xử lý một bản E0_FIXED

Dùng các WAV có sẵn của 32 bài. Có thể xử lý trên CPU, nhờ vậy mọi cách bù cùng bắt đầu từ đúng một bản. **RMS_SAFE** tính mức khuếch đại cần thiết rồi giảm nếu đỉnh vượt giới hạn. **RMS_EQ3/6** bù thêm bốn dải tần theo đầu vào, mỗi dải được phép đổi tối đa 3 hoặc 6 dB.

**HF_BLEND** lấy phần chênh ở dải cao trên 8 kHz giữa x và bản đã sửa rồi cộng trở lại một phần. Bộ lọc thông cao giữ chủ yếu tiếng xì, cạnh âm và phần sáng của nhạc cụ. Nếu x có nhiễu, nhiễu cũng có thể quay lại.

`Minh họa · đỉnh hiện tại 0,8, muốn nhân 2 thì đỉnh thành 1,6. Nếu giới hạn là 1, hệ số an toàn lớn nhất chỉ là 1,25.`

### Kết quả trên cùng phạm vi đánh giá

| Phương pháp | MSE ↓ | Ý nghĩa của phép thử |
| --- | --- | --- |
| E0_FIXED | 0,02571 | Chưa bù |
| RMS_SAFE | 0,02471 | Chỉ bù mức có bảo vệ đỉnh |
| RMS_EQ3 | 0,02524 | Cho phép sửa phổ nhẹ |
| RMS_EQ6 | 0,02592 | Cho phép sửa phổ mạnh hơn |
| RMS_HF_BLEND | 0,02442 | Bù mức và thêm dải cao |
| RMS_EQ3_HF | 0,02498 | Kết hợp cả hai |
| GLOBAL50 sóng âm | 0,00970 | Đối chứng giữ nhiều x |

### Kỳ vọng và điều thực sự học được

Chặn đỉnh làm mức bù phải lùi trung bình khoảng 4,05 dB. Bù dải cao có ích nhỏ trong nhóm này. Cho EQ nhiều tự do hơn thậm chí có thể làm MSE xấu đi. Mức tốt khi cân RMS đơn thuần ở D03 vì thế khó giữ nguyên dưới ràng buộc thực tế.

> **Lưu ý:** D04 khiến câu hỏi đổi hướng. Thay vì tiếp tục vặn EQ sau cùng, D05 đo chính xác khâu nào đã làm mất năng lượng.


**Hồ sơ nguồn:** SonicMaster_D0_4_Gain_EQ_HF_Reports.zip; SonicMaster_D0_3_Loudness_VAE_Isolation_Reports.zip.

## D05 — Âm lượng giảm ở đâu trong hệ thống?

> Có ít nhất ba nghi phạm. VAE có thể trả ra tín hiệu nhỏ, Flow có thể thay đổi nội dung quá mạnh, hoặc thao tác chặn đỉnh ở cuối có thể làm hụt năng lượng.

### Thiết kế đo tại từng khâu

Cho cùng đầu vào đi qua các đường xử lý của SonicMaster. Đo RMS theo dBFS ở đoạn vào, sau vòng VAE không phục hồi, sau giải mã latent đã phục hồi và sau khi cắt các mẫu vượt biên. Bảng theo khâu có 928 bản ghi, gồm nhiều điểm đo của cùng 32 bài. Đơn vị độc lập vẫn là bài hát.

**dBFS** lấy toàn thang số làm mốc. Một giá trị âm hơn có nghĩa mức tín hiệu thấp hơn. Khi giảm xấp xỉ 6 dB thì biên độ còn khoảng một nửa. Cảm giác nghe to nhỏ còn phụ thuộc phổ tần và thời gian.

| Điểm đo | RMS trung bình | So với đầu vào |
| --- | --- | --- |
| INPUT_CHUNK | −16,2904 dBFS | Mốc |
| VAE_ONLY_RAW | −16,0422 dBFS | +0,2482 dB |
| RESTORED_RAW | −21,1364 dBFS | −4,8460 dB |
| RESTORED_CLAMP | −21,1377 dBFS | −4,8473 dB |

### Đọc bằng một ví dụ

Giả sử mức RMS đầu vào bằng 0,10. Mức giảm 4,846 dB tương ứng hệ số biên độ khoảng 0,57. Một tín hiệu như vậy chỉ còn RMS khoảng 0,057. Đó là khác biệt đáng kể trước khi xét chất lượng giọng hát.

### Kết quả và giới hạn suy luận

Bản chỉ qua VAE có mức trung bình hơi lớn hơn đầu vào. Chặn đỉnh sau phục hồi chỉ đổi trung bình khoảng 0,0013 dB. Mức hụt lớn đã xuất hiện khi giải mã **latent đi qua Flow**. Điều này xác định nhánh cần điều tra, chưa tách được đóng góp của cách Flow đổi latent và cách decoder phản ứng với latent mới.

> **Lưu ý:** D06 lấy các trạng thái trung gian ra giải mã. Nếu mức giảm tăng dần theo bước, ta có thể thử giảm mức thay đổi ngay trong latent trước khi tạo sóng âm.


**Hồ sơ nguồn:** SonicMaster_D05_Energy_Root_Cause_Reports.zip; SonicMaster_D0_4_Gain_EQ_HF_Reports.zip.

## D06 — Flow nên thay đổi bản nhạc đến mức nào?

> Một bước phục hồi mạnh có thể loại được lỗi, đồng thời làm biến mất một phần giọng hát vốn đã tốt. D06 hỏi có điểm nào giữa đầu vào và đầu ra giúp giữ chi tiết hơn.

### Theo dõi và can thiệp

Với 32 bài, xem trạng thái đầu và các bước của quá trình Flow 10 bước, chủ yếu trên đoạn đầu. Hồ sơ chứa 736 hàng đo. Ký hiệu z₀ là latent ở đầu, z₁₀ là latent đã phục hồi. Có thể giải mã nhiều vị trí trên đường thẳng nối hai trạng thái mà chỉ chạy Flow một lần.

`z(α) = z₀ + α × (z₁₀ − z₀)`

α bằng 0 giữ latent đầu. α bằng 1 sử dụng toàn bộ thay đổi. α bằng 0,25 giữ một phần tư độ dịch chuyển. Cách này khác với dừng Euler ở bước thứ 2 hay 3 vì quỹ đạo thật có thể cong.

| Mức dùng thay đổi cuối | MSE với GT ↓ | Nhận xét |
| --- | --- | --- |
| 0% | 0,01532 | Mốc đi qua VAE |
| 25% | 0,01462 | Trung bình thấp nhất trong dãy |
| 50% | 0,01604 | Đã tăng trở lại |
| 75% | 0,01850 | Mất thêm độ gần GT |
| 100% | 0,02131 | Dùng toàn bộ thay đổi |

### Tách độ lớn khỏi hướng thay đổi

RMS sau giải mã đi từ khoảng −16,70 xuống −22,33 dBFS qua 10 bước. Chỉnh độ lớn toàn latent về mức cũ cho MSE 0,02093. Khớp cả trung bình và độ phân tán cho 0,02061. Các phép này không đưa MSE về mức của α nhỏ. Thử có/không carry cho hai giá trị gần nhau, khoảng 0,02663 và 0,02681 trong phép thử riêng.

### Điều có thể kết luận

25% là gợi ý để khảo sát, khoảng tin cậy của chênh lệch với 0% còn chứa 0. Chưa thể gọi đó là tỉ lệ tối ưu. D06.1 chuyển sang hỏi liệu một vài kênh latent bị thay quá mạnh mới là nguyên nhân chính.

> **Lưu ý:** Khi α quá thấp, hệ thống cũng có thể để nguyên lỗi. D07–D08 sẽ kiểm tra xem bộ dữ liệu có vô tình thưởng cho việc sửa ít hay không.


**Hồ sơ nguồn:** SonicMaster_D06_Latent_Root_Cause_Reports.zip; SonicMaster_D05_Energy_Root_Cause_Reports.zip.

## D061 — D06.1–D06.2 · Chọn kênh hay giảm đều?

> Nếu 16 trong 64 kênh latent thay đổi mạnh nhất, việc trả riêng 16 kênh này về đầu vào có tốt hơn thay ngẫu nhiên 16 kênh khác?

### D06.1 · đo độ trôi của từng kênh

Với mỗi kênh, lấy RMS của chênh lệch trước và sau Flow chia RMS ban đầu, có chặn mẫu số nhỏ. Xếp hạng theo tỉ lệ đó. **TOP25** thay 16 kênh trôi nhiều nhất bằng giá trị đầu vào. **BOTTOM25** chọn 16 kênh ít trôi nhất. **RANDOM** lấy cùng số kênh ngẫu nhiên. Cách chọn chỉ dùng latent.

Một phép thử bổ sung chia kênh thành nhóm, dịch mỗi nhóm một lượng nhỏ theo hai chiều, giải mã cả hai rồi lấy hiệu chia cho hai lần bước dịch. Nếu một thay đổi rất nhỏ khiến biên độ đầu ra đổi mạnh, decoder nhạy với hướng đó.

| D06.1, đoạn đầu | MSE ↓ | D06.2, khống chế độ lớn | MSE ↓ |
| --- | --- | --- | --- |
| Đủ Flow | 0,02131 | TOP25 | 0,01715 |
| BOTTOM25 | 0,02081 | RANDOM_L2, 25% | 0,01997 |
| RANDOM cùng số kênh | 0,02014 | GLOBAL_L2 | 0,01468 |
| TOP25 | 0,01715 | Mốc thử | 32 bài |

### D06.2 · làm đối chứng công bằng hơn

TOP25 có thể thắng vì đã kéo latent về đầu vào **xa hơn**. Để kiểm tra, tính L2, tức căn tổng bình phương của toàn bộ lượng dịch TOP. Với cùng độ dài ấy, thử đi theo hướng ngẫu nhiên đã chọn hoặc theo hướng từ latent phục hồi về latent gốc trên mọi kênh. Lặp ở các mức xấp xỉ 10%, 25%, 50% số kênh.

`GLOBAL_L2 = z phục hồi + λ × (z gốc − z phục hồi)`

`λ = độ dài dịch TOP / độ dài đường về z gốc`

### Đóng góp

TOP thắng ngẫu nhiên, nhưng kéo đều trên mọi kênh còn có MSE thấp hơn. Dữ liệu chưa ủng hộ ý tưởng tách được một nhóm kênh chuyên gây hại. D06.3 phải kiểm tra đủ 90 giây vì đoạn đầu chưa có tích lũy qua carry.

> **Lưu ý:** Một giá trị L2 bằng nhau chỉ làm độ lớn can thiệp latent bằng nhau. Decoder phi tuyến có thể biến hai hướng đó thành hai mức thay đổi âm thanh rất khác.


**Hồ sơ nguồn:** SonicMaster_D061_Decoder_Sensitivity_Reports.zip; SonicMaster_D062_Latent_Attribution_Reports.zip.

## D063 — D06.3–D06.4 · Kiểm tra đủ 90 giây

> Một phép sửa chạy tốt trong 30 giây đầu có thể thay đổi điều kiện của đoạn sau. D06.3 giữ lịch sử như E0, còn D06.4 cho phép đầu ra đã sửa ảnh hưởng đến lượt xử lý tiếp.

### D06.3 · chung lịch sử, khác latent đem giải mã

Mỗi bài chạy năm cửa sổ tại 0, 20, 40, 60, 80 giây. Giữ điều kiện carry theo E0 để so các biến thể trên cùng trạng thái. Tính hệ số GLOBAL_L2 riêng cho mỗi cửa sổ. Giải mã bằng cùng VAE rồi ghép theo D02. Có 7 × 32 = 224 bản chấm.

| Biến thể | MSE ↓ | Can thiệp |
| --- | --- | --- |
| COPY | 0,00422 | Xác định sai số sẵn có |
| E0_FIXED | 0,02614 | Dùng đủ thay đổi |
| VAE_ONLY | 0,01824 | Bỏ bước phục hồi |
| TOP25 / TOP50 | 0,01993 / 0,01911 | Trả về 16 / 32 kênh |
| HYBRID của D06.3 | 0,01806 | Trung bình latent TOP25 và GLOBAL_L2 |
| GLOBAL_L2 | 0,01733 | Dịch đều với độ dài khớp TOP25 |

### D06.4 · để từng biến thể tự tạo lịch sử

Lặp 8 cấu hình × 32 bài. Với lịch sử riêng, GLOBAL_L2 đạt 0,01726 so với 0,01733 khi giữ lịch sử E0. Chênh lệch rất nhỏ so với khoảng cách tới COPY. Các hệ số giữ thay đổi cố định 0,60, 0,75 và 0,90 trong nhánh dùng lịch sử E0 cho MSE lần lượt 0,02024, 0,02229 và 0,02456.

### Điều gì đã được xác nhận?

Hướng kéo đều vẫn đáng giữ khi ra khỏi đoạn đầu. Thay carry trong thiết lập này không đảo ngược kết luận chính. Tuy vậy 32 bài đã góp phần hình thành giả thuyết, nên đây là kiểm tra độ bền trong cùng tập. MR-STFT của nhánh này dùng cách tính riêng, cần hiệu chuẩn trước khi so số tuyệt đối với D02.

> **Lưu ý:** HYBRID ở D06.3 là phép trộn hai latent. Hybrid ở D018 trở đi thường là kết hợp DSP và nhánh học sâu trên sóng âm. Không nên gộp chúng dưới một cột.


**Hồ sơ nguồn:** SonicMaster_D063_FullTrack_Reports.zip; SonicMaster_D064_ClosedLoop_Reports.zip.

## D07 — Vì sao giữ nguyên bài lại có điểm cao?

> Nếu đầu vào đã rất gần bản sạch, một thuật toán can thiệp mạnh có thể thua ngay khi làm biến dạng chút ít. Trước khi đổi mạng, phải kiểm tra bộ đề.

### Câu hỏi và tài nguyên

Trở lại đúng 32 cặp Longform32. Không cần tạo thêm dự đoán bằng mạng. Kiểm tra ghép cặp, độ tương đồng của hai tín hiệu, chênh RMS, dải cao và độ trễ qua tương quan của đường bao năng lượng. Đường bao cho biết khi nào âm thanh mạnh lên hoặc yếu đi, ít nhạy hơn phép so từng đỉnh sóng.

### Kết quả kiểm tra cặp

| Kiểm tra | Quan sát | Nên hiểu thế nào |
| --- | --- | --- |
| Số cặp đã kiểm | 32/32 | Đủ phạm vi tập này |
| MSE trung vị | 0,002543 | Ít nhất nửa tập có lỗi nhỏ quanh mức này hoặc thấp hơn |
| Chênh RMS trung vị | −0,26 dB | Chênh mức điển hình nhỏ |
| Chênh dải cao trung vị | Xấp xỉ 0 dB | Không phải bài nào cũng mất dải cao |
| Độ trễ bao từ 20 ms | 0 bài | Không thấy lệch lớn theo phép đo này |

### Vì sao trung bình và trung vị khác nhau?

Trung bình cộng tất cả sai số rồi chia số bài. Trung vị xếp chúng từ nhỏ tới lớn và lấy giá trị ở giữa. Một vài bài hỏng nặng có thể đẩy trung bình COPY lên 0,00422, dù trung vị chỉ 0,002543. Không có mâu thuẫn giữa hai báo cáo.

### Đóng góp và hướng tiếp

Trên toàn bộ 32 bài, E0_FIXED chưa thắng COPY ở bài nào về MSE. D07 cho lý do để ghi COPY trong mọi bảng như **mức hỏng ban đầu**. COPY không phải một hệ thống biết phục hồi. Nếu thử toàn bài gần sạch, thứ hạng có thể nghiêng về thuật toán sửa ít. Cần tạo lỗi có loại, độ mạnh và nguồn sạch xác định để kiểm tra khả năng sửa thật.

> **Lưu ý:** D08 chuyển sang cùng một đoạn sạch nhưng tạo nhiều phiên bản hỏng. Sau này D017 xây tập cân bằng hơn, còn D025 đo riêng từng loại lỗi và hỗn hợp.


**Hồ sơ nguồn:** SonicMaster_D07_Dataset_Audit_Reports.zip; SonicMaster_D063_FullTrack_Reports.zip.

## D08 — D08A–B · Tách loại hỏng khỏi mức âm

> Hai đoạn đều bị cắt đỉnh, nhưng một đoạn sau đó được tăng âm lượng trở lại. Nếu VAE tái tạo hai đoạn khác nhau, nguyên nhân có thể là mức vào chứ chưa chắc do hình dạng đỉnh.

### D08A · tạo lỗi có kiểm soát

Lấy 32 bài × 3 vị trí. Mỗi vị trí có một bản sạch và 8 loại hỏng × 3 mức, tổng **2.400 trường hợp**. Các loại gồm cắt đỉnh, đổi gain, nén động, nghiêng phổ EQ, lọc mất cao, thêm nhiễu, thêm vang và thu hẹp stereo. Dùng Oobleck FP32, lấy biểu diễn xác định để giảm dao động do lấy mẫu.

Gọi D(g) là bản tạo lỗi từ GT, V là vòng mã hóa và giải mã. Trừ mức hỏng có sẵn để xem VAE đã làm tăng thêm bao nhiêu MSE. Sau đó trừ luôn sai số VAE trên bản sạch của cùng vị trí.

`E = MSE(V(D(g)), g) − MSE(D(g), g)`

`Tương tác = E − MSE(V(g), g)`

Cắt đỉnh mức 3 có tương tác khoảng +0,02410, trong khi nhiễu mức 3 khoảng −0,00032. Dấu âm nhỏ ở đây chưa đủ kết luận VAE đã khử nhiễu. MSE có thể giảm nếu năng lượng tín hiệu cũng giảm.

### D08B · đổi đúng một yếu tố

Tiếp tục 2.400 trường hợp. So cắt cứng để nguyên mức với cắt cứng đã khớp RMS, cắt mềm khớp RMS, nén động có hoặc không cân mức, bộ lọc FIR và IIR không lệch pha cùng một mốc nhiễu. Cắt cứng làm đỉnh phẳng. Cắt mềm bo dần biên độ lớn. Máy nén thay hệ số theo độ lớn và thời gian.

Ở clipping mức 2, chênh MSE của đầu ra VAE so với GT giữa cắt cứng thô và cắt cứng khớp RMS là **+0,093612** theo thứ tự thô trừ đã khớp. Chỉ thay cách cân mức đã làm thay đổi mạnh kết luận.

> **Lưu ý:** Từ đây phải báo cáo rõ mức trước và sau xử lý. D08C hỏi trực tiếp một việc đơn giản hơn. Vặn nhỏ trước khi mã hóa rồi vặn lớn lại có trả về cùng âm thanh không?


**Hồ sơ nguồn:** SonicMaster_D08A_Controlled_Degradation_VAE_Reports.zip; SonicMaster_D08B_Isolated_Degradation_VAE_Reports.zip.

## D08C — D08C · VAE có nhạy với nút âm lượng?

> Nếu bộ mã hóa hoạt động như một phép tuyến tính hoàn hảo đối với độ lớn, chia nhỏ âm lượng rồi nhân bù sau giải mã sẽ cho kết quả gần như cũ.

### Cách kiểm tra

Dùng cùng đoạn, lần lượt thay đổi gain trước VAE, giải mã rồi hoàn lại gain để so cùng mức. Chạy bốn bộ mã hóa Oobleck, KVAE Stereo, EAR-VAE2 và SAME-S. Có nhánh thay gain cố định và nhánh đưa về mức RMS mục tiêu. Tách 8 bài phát triển và 24 bài kiểm tra nội bộ. Mức RMS mục tiêu chọn từ phần phát triển là −24 dB cho EAR-VAE2 và −12 dB cho ba mô hình còn lại.

`Vòng thử với hệ số a = VAE(a × x) / a`

### Điều quan sát được

Bảng lấy từ nhánh NATURAL nguồn DEG, phần INTERNAL_TEST. Cột −12 dB và −18 dB là số dB **thay đổi so với tín hiệu gốc**, khác với đặt RMS tuyệt đối về một mức mục tiêu. NMSE đo lỗi tự tái tạo sau khi chuẩn hóa theo năng lượng tham chiếu.

| Bộ mã hóa | 0 dB ↓ | −12 dB ↓ | −18 dB ↓ |
| --- | --- | --- | --- |
| EAR-VAE2 | 0,1944 | 0,1907 | 0,1948 |
| KVAE Stereo | 0,0724 | 0,0854 | 0,0921 |
| Oobleck | 0,2694 | 0,2965 | 0,3205 |
| SAME-S | 0,1461 | 0,1500 | 0,1543 |

### Từ số liệu đến quyết định

Khi giảm 18 dB, NMSE của Oobleck tăng khoảng 0,0511. EAR-VAE2 gần như trở về mức gốc. KVAE vẫn có NMSE thấp trong bảng nhưng cũng nhạy với tín hiệu rất nhỏ. Vì vậy một mức chuẩn chung cho mọi codec cần được kiểm chứng.

Trên 24 bài giữ riêng, chính sách đặt mức mục tiêu làm NMSE của EAR-VAE2 giảm 0,00581. Với KVAE, mức thay đổi +0,00095 có khoảng tin cậy chứa 0. Cân RMS trước codec không giúp đồng đều.

### Hai hướng phát sinh

Một hướng giữ Oobleck và đưa trở lại chi tiết nó bỏ sót, dẫn đến D09 và D011. Hướng còn lại thử bộ mã hóa giữ chính tín hiệu tốt hơn, dẫn đến D010 và D012. Hai hướng có thể cùng hữu ích nhưng cần kiểm tra với đích là GT.

> **Lưu ý:** Giữ nguyên một đầu vào đã méo có thể cho NMSE tự tái tạo xuất sắc. Điều đó chưa nói bản méo đã được sửa.


**Hồ sơ nguồn:** SonicMaster_D08C_Reports.zip.

## D09 — D09A · Bù lại phần VAE làm mất

> Tình trạng hồ sơ là có notebook Kaggle, Colab và hướng dẫn. Chưa tìm thấy báo cáo chạy riêng đủ để công bố con số cho D09A. Chương này mô tả thiết kế và phép kiểm định dự kiến.

### Tại sao xuất hiện ý tưởng residual?

Giả sử trong câu hát, chữ “s” và cạnh đầu tiếng trống bị mờ sau một vòng VAE. Lấy sóng âm đầu vào trừ đi bản qua VAE sẽ cho phần chênh, gọi là **residual** hay phần dư. Nếu phần chênh chủ yếu là chi tiết hữu ích, cộng lại một phần có thể giúp đầu ra rõ hơn.

`r = x − VAE(x)              y mới = y nền + λ × r`

Ví dụ minh họa ở một mẫu, x = 0,50 và VAE(x) = 0,42 nên r = 0,08. Với λ = 0,25 và y nền = 0,38, kết quả thành 0,40. Đây chỉ là một phép cộng. Nó chưa phân biệt được 0,08 đó là chi tiết nhạc hay tiếng xì.

### Các nhánh được thiết kế

| Phương án | Thuật toán | Điều muốn phân biệt |
| --- | --- | --- |
| FULL 0,25 | Cộng 25% phần dư toàn dải | Phần dư chung có hữu ích? |
| HF 0,25 / 0,50 | Chỉ giữ từ khoảng 8 kHz trở lên | Có lấy lại phần sáng? |
| Transient | Ưu tiên lúc năng lượng đổi nhanh | Có giữ cạnh đánh trống? |
| HF có bảo vệ | Giới hạn bù dải cao | Có tránh đẩy nhiễu lên? |
| MIX_INPUT_MATCHED_HF | Kéo về x với cùng L2 can thiệp | Lợi ích có riêng cho HF? |

### Kế hoạch đo và phần còn thiếu

Thiết kế đầy đủ là 32 bài × 13 biến thể = **416 đầu ra dự kiến**. Cần kiểm tra phổ cao, sai số, đỉnh và đoạn nối. Phép trộn khớp L2 chỉ đúng khi hệ số không bị chặn ở 1. Chưa có căn cứ để điền số thắng hay thua cho từng nhánh. D011 có báo cáo của phép thử gần về ý tưởng nhưng dùng cả nguồn codec khác và đối chứng riêng.

> **Lưu ý:** Đóng góp xác nhận được ở đây là thiết kế đối chứng cùng lượng can thiệp. Nếu tìm lại báo cáo D09A, cần kiểm tra mã chạy, danh sách bài và các hệ số trước khi nhập vào lịch sử.


**Hồ sơ nguồn:** SonicMaster_D09A_Residual_Preservation_Kaggle.ipynb.

## D010 — D010 và .1 · Chọn bộ mã hóa giữ nhạc tốt

> Oobleck là bộ mã hóa trong đường SonicMaster đang nghiên cứu. Nếu codec khác giữ giọng và nhạc cụ tốt hơn, ta có thể dùng nó làm nguồn chi tiết hoặc đích cho một bộ chuyển đổi.

### D010 · cho từng codec tự tái tạo

Dùng 32 bài, mỗi bài 3 đoạn, hai nguồn GT và DEG, hai codec, tổng 384 lượt. Cùng một đoạn x đưa vào cả KVAE Stereo lẫn Oobleck, sau đó so đầu ra với **x**. Lặp lại tương tự cho đoạn sạch g. Đây là bài kiểm tra chất lượng biểu diễn, không dùng Flow sửa nhạc.

| Nguồn tự tái tạo | MSE KVAE ↓ | MSE Oobleck ↓ | SI-SDR KVAE / Oobleck ↑ |
| --- | --- | --- | --- |
| Bản hỏng | 0,004195 | 0,014705 | 13,31 / 5,35 dB |
| Bản sạch | 0,005380 | 0,018788 | 12,22 / 5,02 dB |

KVAE giảm mạnh sai số dạng sóng trong thí nghiệm này. Tuy vậy mức hụt dải cao ở một phép đối chiếu vẫn khoảng −1,94 dB so với −1,50 dB của Oobleck. Một mô hình tốt hơn về MSE có thể chưa giữ được độ sáng tốt hơn.

### D010.1 · đổi đích so sánh sang bản sạch

Mở rộng nhóm có EAR-VAE2 và SAME-S. Dùng bản hỏng làm đầu vào và so đầu ra với GT. Câu hỏi mới là codec nào ít làm khoảng cách đến bản sạch tăng thêm.

| Phương pháp | MSE với GT ↓ | Vai trò |
| --- | --- | --- |
| COPY | 0,00423 | Lỗi có sẵn |
| KVAE Stereo | 0,00828 | Mốc codec nhiều triển vọng |
| SAME-S | 0,01276 | Đối chiếu codec |
| EAR-VAE2 | 0,01522 | Đối chiếu codec |
| Oobleck | 0,01955 | Codec của hệ đang xét |
| E0_FIXED | 0,02641 | Có bước phục hồi |

> **Lưu ý:** Ngay cả KVAE cũng còn cách COPY về độ gần GT. Muốn biết KVAE thắng nhờ đâu cần nhìn pha, stereo và khả năng giữ chất lượng trên cả 90 giây.


**Hồ sơ nguồn:** SonicMaster_D010_VAE_Comparison_Reports.zip; SonicMaster_D0101_Reports (1).zip.

## D010B — D010.2–.3 · Kiểm tra pha và bản dài

> Hai âm có thể cùng lượng năng lượng ở mỗi tần số nhưng các đỉnh sóng xuất hiện khác thời điểm. Tai có thể nhận thấy tiếng đánh thiếu nét và không gian thay đổi.

### D010.2 · độ lớn và pha

Biến đổi Fourier ngắn hạn (STFT) tách mỗi khung nhạc thành nhiều tần số. Mỗi ô có độ lớn và góc pha. Pha cho biết dao động đang ở vị trí nào trong chu kỳ. **IPD** là chênh pha giữa tai trái và phải tại cùng ô. Sai số IPD bổ sung thông tin mà phép đo phổ biên độ có thể bỏ qua.

| Sai số ở nguồn DEG so với chính nó | KVAE ↓ | Oobleck ↓ |
| --- | --- | --- |
| Pha dải thấp | 0,00051 | 0,05655 |
| Pha dải trung | 0,03859 | 0,19558 |
| Pha dải rất cao | 0,94535 | 1,01074 |
| IPD theo phép đo của nhánh | 0,02024 | 0,07342 |

Các số pha là điểm lỗi của mã đo, không tự đổi chúng thành độ hoặc mili giây. Khác biệt rất rõ ở thấp và trung. Cả hai vẫn khó tái tạo pha dải rất cao.

### D010.3 · thử cả bản 90 giây

Cùng bộ 32 bài dài, nguồn vào là DEG và đích chấm là GT. So các codec với E0 đã sửa mốc và GLOBAL_L2. Bảng ghi đúng phiên bản chỉ số của lần chạy này.

| Phương pháp | MSE ↓ | SI-SDR ↑ dB |
| --- | --- | --- |
| COPY | 0,00422 | 15,68 |
| KVAE Stereo | 0,00824 | 9,46 |
| SAME-S | 0,01189 | 7,15 |
| EAR-VAE2 | 0,01518 | 5,66 |
| GLOBAL_L2 | 0,01733 | 4,47 |
| Oobleck | 0,01819 | 4,54 |
| E0_FIXED | 0,02614 | 2,38 |

> **Lưu ý:** Lợi thế tái tạo của KVAE còn xuất hiện trên bản dài. D011 thử lấy phần khác biệt của codec để bù. D012 kiểm tra liệu pha và khả năng chuyển giữa hai không gian latent có giải thích được lợi thế ấy.


**Hồ sơ nguồn:** SonicMaster_D0102_Reports.zip; SonicMaster_D0103_Reports.zip.

## D011 — D011A · Chi tiết từ codec khác có đáng giá?

> Nếu KVAE tái tạo tốt hơn Oobleck, liệu có thể chỉ lấy phần hơn đó để cộng vào bản phục hồi và giữ cả hai ưu điểm?

### Ba hướng can thiệp

Gọi G là đầu ra GLOBAL_L2, O là bản qua Oobleck và K là bản qua KVAE từ cùng x. Với hệ số 0,25, có thể thêm phần **K − O** vào G. Đối chứng RAW dùng **x − O**. Một đối chứng quan trọng khác dùng **x − G**, tức trực tiếp kéo bản nền về đầu vào.

`Kết quả thử = G + 0,25 × lọc theo dải(K − O)`

`Đối chứng cùng L2 = G + r × [L2(lượng thêm thử) / L2(r)]`

Thử cả toàn dải và từng dải. Có nhánh lấy thấp từ KVAE và cao từ SAME-S. Với lượng thêm được khớp L2, hai hướng dịch có cùng độ lớn để hạn chế lợi thế do một bên chỉ đơn giản là trộn mạnh hơn. Bộ chấm bao phủ 31 phương pháp ở nhánh đánh giá này.

| Đầu vào DEG, đích GT | MSE ↓ | Phần đưa lại |
| --- | --- | --- |
| GLOBAL_L2 | 0,01732 | Chưa thêm |
| KVAE_STEREO_FULL_025 | 0,01541 | 25% chênh hai codec |
| RAW_FULL_025 | 0,01413 | 25% phần dư gốc |
| RAW_MATCH_KVAE_STEREO_FULL | 0,01422 | Phần dư gốc khớp L2 |
| MIX_INPUT_MATCH_KVAE_FULL | 0,01157 | Kéo về x khớp L2 |
| KVAE riêng | 0,00822 | Mốc tái tạo |
| COPY | 0,00434 | Mức hỏng đầu vào |

### Kỳ vọng bị giới hạn ở đâu?

Thêm chênh hai codec có giúp so với G, nhưng hai đối chứng đơn giản hơn còn hạ MSE nhiều hơn. Không thể quy toàn bộ lợi ích cho kiến thức riêng của KVAE. Trên tập gần sạch, hướng đi về x đặc biệt mạnh.

> **Lưu ý:** Đây là kết quả âm có ích cho nghiên cứu. Muốn biện minh cho mạng mới, phải vượt một phép giữ đầu vào có cùng lượng tác động. D012 chuyển sang thử pha và học chuyển đổi, còn D013–D014 phát triển đường phần dư trực tiếp.


**Hồ sơ nguồn:** SonicMaster_D011A_Reports.zip; SonicMaster_D0103_Reports.zip.

## D012 — D012A–B · Đọc pha và nối hai codec

> KVAE giữ dạng sóng tốt, trong khi Flow của SonicMaster làm việc với biểu diễn Oobleck. Có thể tận dụng cả hai bằng cách học một phép chuyển giữa hai biểu diễn không?

### D012A · thử đọc thông tin đã mã hóa

Dùng các đoạn 4 giây, 11 vị trí mỗi bài trong Longform32, có cả GT và DEG. Giữ bộ mã hóa cố định. Huấn luyện các mạng nhỏ đọc đặc trưng pha từ latent Oobleck. LINEAR trộn tuyến tính các chiều, CNN học mẫu cục bộ, TEMPORAL nhìn thêm quan hệ theo thời gian. So với việc cho decoder gốc giải mã rồi mới đọc pha.

| Nguồn DEG | Lỗi pha thấp ↓ | Lỗi pha trung ↓ |
| --- | --- | --- |
| LINEAR | 0,87960 | 0,93621 |
| CNN | 0,79613 | 0,91547 |
| TEMPORAL | 0,80637 | 0,92135 |
| Decoder Oobleck gốc | 0,09295 | 0,13120 |

Một mạng đọc đơn giản không lấy ra được pha tốt bằng decoder gốc. Điều này chưa chứng minh latent không chứa thông tin pha. Cách đọc, dữ liệu hoặc thời lượng học có thể chưa đủ.

### D012B · học chuyển latent

Với cùng một đoạn, dùng cả hai encoder để có cặp zO và zK. Mạng B học dự đoán zK từ zO. Sau khi khớp độ dài, dùng decoder KVAE cố định để giải mã dự đoán. Biến thể CNN_WAVE thêm tín hiệu học từ lỗi dạng sóng. Chưa đưa Flow đầy đủ vào phép thử này.

`Đường thử x → encoder Oobleck → B → decoder KVAE → y`

| Tự tái tạo DEG | MSE với x ↓ | SI-SDR với x ↑ dB |
| --- | --- | --- |
| KVAE gốc | 0,00285 | 14,93 |
| Oobleck gốc | 0,01114 | 6,30 |
| BRIDGE_LINEAR | 0,04820 | −46,68 |
| BRIDGE_CNN | 0,05114 | −51,01 |
| BRIDGE_CNN_WAVE | 0,04296 | −45,84 |

> **Lưu ý:** Phép chuyển trực tiếp thất bại rõ trong cấu hình đã chạy. D012C kiểm tra xem có phải do lấy sai vị trí, sai bộ giải mã hoặc đường truyền gradient bị hỏng.


**Hồ sơ nguồn:** SonicMaster_D012A_Reports.zip; SonicMaster_D012B_Reports.zip.

## D012C — D012C · Vì sao bộ chuyển đổi thất bại?

> Trước khi loại một hướng, cần phân biệt lỗi lắp ghép kỹ thuật với việc mạng chưa học được quan hệ giữa hai không gian.

### Bốn phép thử chẩn đoán

**Giải mã đúng latent.** Nạp lại bốn bộ trọng số của D012B. Cho phần sau của hệ thống nhận latent KVAE thật để kiểm tra đường giải mã. Phép này mang tên ORACLE vì nó được cấp đúng đáp án của bước chuyển.

**Dịch thời gian.** Thử lệch ±1 và ±2 bước latent. Nếu lỗi nằm ở vị trí khớp khung, một độ dịch nhỏ có thể cải thiện mạnh. **Kiểm tra gradient.** Xem sai số ở đầu ra có truyền ngược về tham số cần cập nhật. **Học thuộc một đoạn.** Dùng lại một mẫu nhiều lần để xem bài toán tối thiểu có giải được hay không.

| Tự tái tạo bản DEG | MSE ↓ | SI-SDR ↑ dB |
| --- | --- | --- |
| KVAE_NATIVE | 0,00285 | 14,97 |
| CNN_WAVE_ORACLE | 0,00285 | 14,97 |
| OOBLECK | 0,01122 | 6,27 |
| CNN_WAVE | 0,04334 | −47,80 |
| CNN_WAVE dịch +1 | 0,04335 | −48,97 |
| Im lặng hoàn toàn | 0,04118 | Không xác định |

### Điều đáng chú ý

Đưa latent đúng vào thì bộ giải mã hoạt động. Dịch một bước không cứu được CNN_WAVE. MSE của bản dự đoán còn lớn hơn xuất toàn số 0. Đó là lý do phải nhìn thêm SI-SDR và âm thanh thực, vì im lặng cũng có thể nhận MSE hữu hạn.

Sau 200 bước trên một đoạn, lỗi latent từ 1,04993 còn 0,42502 và SI-SDR từ −48,40 lên −5,04 dB. Mạng có học, nhưng ngay cả bài toán nhỏ này vẫn còn xa tái tạo gốc. Đây là chẩn đoán một đoạn, không phải kết quả tổng quát.

> **Lưu ý:** Quyết định tiếp theo là giữ đường KVAE vốn đã tốt, chỉ học mức điều chỉnh nhỏ. D013 không bắt mạng dự đoán lại toàn bộ biểu diễn từ đầu.


**Hồ sơ nguồn:** SonicMaster_D012C_v2_FULL_Reports.zip; SonicMaster_D012B_Reports.zip.

## D013 — D013C · Học phần cần sửa trên nền KVAE

> Nếu đã có bản tái tạo rõ, ta có thể yêu cầu mạng chỉ mô tả điều cần đổi. Phương án này giảm gánh nặng so với dự đoán cả bài bằng latent của một codec khác.

### Thuật toán Residual Adapter

Với cùng x, lấy k từ KVAE và o từ Oobleck. Chạy SonicMaster dạng đoạn 4 giây để có latent f, lấy d = f − o. Chuẩn hóa các chiều theo dữ liệu huấn luyện. Vì hai codec có nhịp khung khác nhau, nội suy d theo thời gian cho khớp k. Ghép đặc trưng rồi để mạng nhỏ gọi là **adapter** dự đoán phần sửa cho k.

`k mới = k + α × Adapter(k, d)       y = Decoder KVAE(k mới)`

**RESIDUAL_FLOW** nhận cả k lẫn thông tin thay đổi từ Flow. **KVAE_ONLY_ADAPTER** cho phép mạng học từ nhánh KVAE mà không cần tín hiệu hữu ích từ Flow. **KVAE_NATIVE** bỏ adapter. **KVAE_GT_ORACLE** mã hóa bản sạch để có mốc tham khảo. Dùng 20 bài huấn luyện, 4 chọn cấu hình, 8 kiểm tra nội bộ.

### Kỳ vọng và kết quả

Nếu d thực sự mang thông tin sửa lỗi phù hợp, RESIDUAL_FLOW phải vượt cả KVAE_NATIVE lẫn adapter chỉ nhận KVAE. Bảng dưới là kết quả đoạn trích trên phần kiểm tra, so với GT.

| Phương pháp | MSE ↓ | SI-SDR ↑ dB | MR-STFT ↓ |
| --- | --- | --- | --- |
| COPY | 0,00253 | 12,89 | 0,25547 |
| KVAE_NATIVE | 0,00521 | 9,30 | 0,34760 |
| KVAE_ONLY_ADAPTER | 0,00586 | 9,09 | 0,35727 |
| RESIDUAL_FLOW | 0,00646 | 9,05 | 0,37759 |
| OOBLECK_NATIVE | 0,01342 | 4,49 | 0,47304 |
| SONICMASTER_CLIP | 0,02400 | 2,31 | 0,85888 |

### Đóng góp

Đường KVAE giúp tránh mức thất bại của bridge. Phần học thêm vẫn làm MSE cao hơn KVAE gốc. Biến thể SonicMaster 4 giây là cấu hình thí nghiệm, chưa đại diện cho E0 chuẩn 30 giây.

> **Lưu ý:** D013C.1 xem lại nguồn Flow. D013C.2 đổi cách huấn luyện adapter. D013C.4 thử loại bỏ hoặc tráo tín hiệu để đo đóng góp thật của Flow.


**Hồ sơ nguồn:** SonicMaster_D013C_v2_FULL32_Reports.zip; SonicMaster_D012C_v2_FULL_Reports.zip.

## D013X — D013C.1 và .2 · Mở rộng ngữ cảnh, đổi hàm lỗi

> Đoạn 4 giây có thể quá ngắn để nhận ra một câu nhạc. Cũng có thể mạng tối ưu latent tốt mà sau khi giải mã, tiếng hát vẫn khác xa GT.

### C.1 · thử Transformer trong nhiều điều kiện

Transformer dùng quan hệ giữa các vị trí trong chuỗi để quyết định thay đổi hiện tại. Cùng vùng nghe ở giữa được đặt trong các cửa sổ 4, 10, 20 và 30 giây. Thử thêm thông tin đoạn trước, đổi câu lệnh và tăng số bước. Có 32 × 3 = 96 đoạn, chia 60/12/24 theo nhóm bài. Chỉ dùng validation để chọn.

| Nhánh thử, phần test nội bộ | MSE ↓ | SI-SDR ↑ dB |
| --- | --- | --- |
| T1 Oobleck 4 giây | 0,01301 | 4,64 |
| T2 Flow 4 giây | 0,02157 | 2,60 |
| T3 / T4 / T6, 10 / 20 / 30 giây | 0,02418 / 0,02352 / 0,02373 | 1,75 / 3,11 / 3,24 |
| T7 có carry cục bộ | 0,02459 | 3,26 |
| T8 đổi prompt | 0,02101 | 3,03 |
| T9 tăng lên 20 bước | 0,02313 | 3,40 |

Thêm thời gian không tự động giảm MSE. T9 có SI-SDR cao hơn T2 dù MSE kém hơn. Có thể thay đổi hình dạng tín hiệu và thay đổi mức âm tạo thứ hạng khác nhau.

### C.2 · điều chỉnh adapter bằng lỗi sau giải mã

Khởi động từ trọng số D013C, dùng 11 đoạn mỗi bài và 3 vòng học bổ sung. R1 là mốc cũ. R2 thêm xử lý theo thời gian. R3_WAVE tính thêm lỗi sóng âm sau giải mã. R4_STFT tính lỗi phổ. R5/R6 kết hợp thời gian với từng loại lỗi. R7 thêm RMS, R8 phối hợp nhiều mục tiêu, R9 bỏ tín hiệu Flow trong nhánh nhiều mục tiêu.

| Thử riêng của C.2 | R1 Flow | R3 | R5 | R8 | KVAE gốc |
| --- | --- | --- | --- | --- | --- |
| MSE ↓ | 0,00646 | 0,00613 | 0,00612 | 0,00632 | 0,00521 |

> **Lưu ý:** R3 và R5 cải thiện so với R1 nhưng chưa qua KVAE gốc. Không so trực tiếp số giữa C.1 và C.2 do vị trí trích khác nhau. Bước kế tiếp là thử bỏ nguồn thông tin Flow trong cùng một cấu hình.


**Hồ sơ nguồn:** D013C1_FULL32_Reports.zip; D013C2_FULL32_Reports.zip.

## D013Y — D013C.4 · Khi đưa nhầm bài, mạng còn hoạt động?

> Nếu mạng dùng thông tin của đúng câu hát, thay phần thay đổi của bài A bằng bài B phải khiến kết quả xấu đi rõ rệt. Nếu không, lời giải thích “nhờ Flow” cần được xem lại.

### Cách làm đối chứng âm

Lưu 96 đoạn từ D013C.1. Giữ cùng kiến trúc adapter, cách khởi tạo, số bước học và cách chọn hệ số trên validation. Mỗi lượt thay nguồn residual. **ZERO** cấp đầu vào phụ bằng 0. **SHUFFLED_T2** lấy residual từ bài khác cùng nhóm dữ liệu và cùng vị trí. Cách tráo này tránh đưa thông tin giữa tập học và tập kiểm tra.

Dùng kiến trúc bắt đầu từ mức sửa gần bằng 0 và hàm lỗi có thành phần sóng âm. Các nguồn còn lại gồm thời lượng, carry, prompt và số bước đã thử ở C.1, thêm T10 với prompt cho cửa sổ 4 giây.

| Trên 24 đoạn test nội bộ | MSE ↓ | SI-SDR ↑ dB |
| --- | --- | --- |
| COPY | 0,00232 | 12,95 |
| KVAE_NATIVE | 0,00488 | 9,45 |
| ZERO | 0,00496 | 9,46 |
| T2 đúng bài | 0,00508 | 9,43 |
| SHUFFLED_T2 | 0,00517 | 9,44 |
| T3 ngữ cảnh 10 giây | 0,00501 | 9,42 |
| T8 prompt | 0,00542 | 9,39 |
| T10 prompt 4 giây | 0,00508 | 9,44 |

### Kết luận vừa đủ

Đúng bài có MSE thấp hơn tráo bài một chút, nhưng ZERO lại thấp hơn cả hai. Chưa thấy lợi ích nhất quán đủ mạnh để quy công cho thông tin từ Flow trong thiết kế này. Kết quả không loại trừ khả năng một kiến trúc khác hoặc dữ liệu hỏng nặng hơn sẽ tận dụng được d.

### Điểm chuyển sang D014

Ngay cả khi sửa latent chỉ một chút, toàn bộ bản nghe vẫn phải đi qua decoder. D014 thử dùng sóng đầu vào làm nền và cộng đúng chênh lệch do adapter tạo ra.

> **Lưu ý:** Không tìm thấy báo cáo độc lập mang mã C.3 trong bộ hồ sơ đã đối chiếu. C.4 được giữ nguyên số gốc để tiện truy ngược.


**Hồ sơ nguồn:** D013C4_FULL32_Reports.zip; D013C1_FULL32_Reports.zip.

## D014 — D014A · WRP giữ phần nào của bản nhạc?

> WRP viết đầy đủ là **Waveform Residual Preservation**. Mục đích là giữ sóng âm đầu vào làm nền, rồi đưa vào phần thay đổi đo được giữa hai lần giải mã.

### Cách tính từng bước

**Bước 1.** Với x, tạo N là bản KVAE tự tái tạo. **Bước 2.** Từ cùng nguồn, tạo R qua KVAE có adapter, chẳng hạn R3_WAVE. **Bước 3.** Lấy R − N. Những méo giống nhau ở hai bản có thể triệt tiêu một phần. **Bước 4.** Cộng lượng sửa đã co giãn bằng β vào x.

`WRP(x) = x + β × (R − N)`

### Ví dụ một mẫu để thấy điểm khác với trộn

Giả sử x = 0,70, bản KVAE gốc N = 0,60, bản có sửa R = 0,64. Phần thay đổi riêng của adapter là +0,04. Với β = 0,5, WRP trả 0,72. Nếu trộn đều x với R thì chỉ được 0,67. Một cách giữ lại hướng điều chỉnh +0,04, cách kia kéo x về toàn bộ bản giải mã, kể cả sai khác do codec.

| Khi nào | Điều xảy ra | Hệ quả |
| --- | --- | --- |
| R = N | Phần dư bằng 0 | Sóng đầu ra bằng x |
| β = 1 | Cộng đầy đủ R − N | Không có nghĩa đầu ra bằng R |
| β quá lớn | Tăng cả sai số trong phần dư | Có thể méo hoặc vượt đỉnh |
| N và R lệch thời gian | Phép trừ tạo hai cạnh trái dấu | Có thể nghe nhòe, lặp cạnh |

### Ba cách đặt mức sửa

**WRP_R3_WAVE** dùng một β cố định, chọn 1,0 trên validation. **WRP_R3_FREQ** dùng ba vùng tần số có chuyển tiếp mềm quanh 250 Hz và 4 kHz. Học hệ số từng dải để hạn chế đưa phần dư sai vào vùng khác.

**WRP_R3_ADAPTIVE** dùng đặc trưng từ x gồm năng lượng, độ thay đổi mẫu, tỉ lệ Side/Mid và tỉ lệ đỉnh/RMS để dự báo β. Mạng hồi quy chỉ học quan hệ từ các bài huấn luyện. Khi nghe bài mới, không cần biết GT hoặc tên lỗi.

> **Lưu ý:** WRP có thể giữ rất tốt những gì vốn đã có, kể cả lỗi gốc nếu R và N quá giống nhau. Phải kiểm tra nó trên cả bài gần sạch và bài hỏng nặng.


**Hồ sơ nguồn:** D014A_FULL32_Reports.zip; D013C2_FULL32_Reports.zip.

## D014B — D014A · Học hệ số và đối chiếu 90 giây

> Một bài có tiếng hi-hat rõ có thể chỉ chịu được mức sửa nhẹ. Một bài bị nén nặng lại cần điều chỉnh lớn. D014 hỏi liệu bốn đặc trưng của đầu vào có đủ để tự chọn β.

### Cách học mà tránh nhìn đáp án ở bài mới

Trên từng bài huấn luyện, gọi e = g − x là điều cần sửa thật và r = R − N là hướng có thể sửa. Hệ số làm sai số bình phương nhỏ nhất được tính bằng tích vô hướng giữa e và r chia cho năng lượng r. Chặn trong khoảng 0 đến 1,5. Nếu hai hướng ngược nhau, mức sửa tối ưu trong khoảng này có thể bằng 0.

`β tham khảo = giới hạn[0, 1,5] của tổng(e × r) / tổng(r²)`

Sau đó huấn luyện **ridge**, một phép hồi quy tuyến tính có phạt hệ số quá lớn, để dự đoán β từ bốn đặc trưng đã chuẩn hóa. Mức phạt chọn trên validation. Khi chạy thật chỉ dùng bộ dự đoán đã cố định. Đường xử lý dùng cửa sổ 4 giây chồng 2 giây, chấm cả 90 giây. Không huấn luyện lại mạng âm thanh.

### Kết quả trên 8 bài giữ riêng trong Longform32

| Phương pháp | MSE ↓ | SI-SDR ↑ dB | MR-STFT ↓ |
| --- | --- | --- | --- |
| COPY | 0,00253 | 12,78 | 0,25311 |
| KVAE_NATIVE | 0,00517 | 8,66 | 0,35075 |
| R3_WAVE | 0,00607 | 8,54 | 0,37875 |
| WRP_R3_WAVE | 0,00376 | 11,88 | 0,30833 |
| WRP_R3_FREQ | 0,00417 | 11,83 | 0,32281 |
| WRP_R3_ADAPTIVE | 0,00308 | 12,44 | 0,28039 |
| WRP_KVAE_ONLY_ADAPTER | 0,00356 | 11,87 | 0,29839 |

### Đóng góp và giới hạn

WRP thích nghi giảm MSE khoảng 49% so với dùng R3 trực tiếp, nhưng vẫn cao hơn COPY. Trên 8 bài nội bộ, một thay đổi nhỏ có thể ảnh hưởng trung bình nhiều. D015 chuẩn hóa mốc E0 và thêm đánh giá cảm nhận tự động.

> **Lưu ý:** WRP ở D014 dựa trên chênh hai bản KVAE. Một tên có chữ WRP ở giai đoạn sau cần đọc lại công thức, nhất là khi đã có nền DSP.


**Hồ sơ nguồn:** D014A_FULL32_Reports.zip.

## D015 — D015A và A.1 · Đặt E0 và điểm cảm nhận đúng chỗ

> D014 ưu tiên giữ dạng sóng. Liệu một bản lệch sóng hơn có thể được bộ chấm chất lượng đánh giá cao hơn? Trước khi trả lời cần bảo đảm E0 không bị phạt vì ghép sai thời gian.

### D015A · chạy lại cả bài

Dùng checkpoint D013C và 32 bài dài 90 giây. Trên 8 bài giữ riêng, E0_OFFICIAL với đường ghép cũ có MSE 0,05770, SI-SDR −20,01 dB. SONICMASTER_MATCHED chạy theo giao thức đoạn khớp của thí nghiệm cho 0,02357 và 1,38 dB. Hai cấu hình khác nhiều thứ, không dùng chênh lệch đó để quy hết cho mạng.

### D015A.1 · sửa mốc và thêm hai phép đo

Chạy E0 theo mốc chính xác D02 và giữ cơ chế carry gốc. So hai prompt MATCHED và TONAL. Mỗi bản 90 giây được chia thành 9 đoạn 10 giây để lấy đặc trưng. **PQ** do bộ chấm AudioBox dự đoán. **FAD-CLAP** so phân bố đặc trưng cả nhóm với GT. Bảng trên cùng 8 bài nội bộ, số FAD là một điểm của tập.

| Phương pháp | MSE ↓ | SI-SDR ↑ dB | PQ ↑ | FAD ↓ |
| --- | --- | --- | --- | --- |
| COPY | 0,00253 | 12,78 | 7,712 | 0,00774 |
| GT | 0 | ∞ | 7,736 | 0 |
| E0_FIXED_MATCHED | 0,02567 | 1,92 | 7,736 | 0,22749 |
| E0_FIXED_TONAL | 0,02143 | 2,26 | 7,752 | 0,18923 |
| KVAE_NATIVE | 0,00517 | 8,66 | 7,704 | 0,04791 |
| KVAE_ONLY_ADAPTER | 0,00582 | 8,48 | 7,740 | 0,04645 |
| RESIDUAL_FLOW | 0,00640 | 8,40 | 7,716 | 0,04798 |

### Điều phát hiện

TONAL có PQ cao hơn GT trong bảng nhưng xa GT hơn nhiều về MSE và FAD. PQ cao có thể phản ánh đặc điểm mà bộ chấm ưa thích. Nó không chứng minh giọng ca sĩ giống bản gốc hơn. FAD cũng dễ dao động với số bài nhỏ.

> **Lưu ý:** D015 giữ mốc E0 đã sửa thời gian và mở đường cho D017 kiểm tra bộ chấm. Khi trích số, cần phân biệt tập 8 bài với ALL_EVALUATED gồm cả dữ liệu học.


**Hồ sơ nguồn:** SonicMaster_D015A_FULL32_Reports.zip; D015A1_FULL32_Reports.zip.

## D016 — D016 · Khoảng trống về tối ưu tốc độ

> D016 xuất hiện như một hướng tối ưu chi phí xử lý bản dài trong lộ trình. Trong hồ sơ đã đối chiếu chưa có notebook và gói số liệu độc lập đủ để xác nhận đó là một lượt benchmark đã hoàn thành.

### Vì sao câu hỏi này hợp lý sau D015?

Một bản 90 giây có thể phải qua nhiều cửa sổ, mỗi lần gọi lại encoder, Flow và decoder. Các phần chồng lấn còn được tính nhiều lần. Lúc thêm nhiều codec hay nhánh WRP, thời gian và bộ nhớ có thể tăng ngay cả khi điểm chất lượng nhích rất ít.

### Thiết kế có thể dùng để phục dựng nghiên cứu

Đây là đề xuất để kiểm chứng về sau. Dùng cùng danh sách bản 90 giây, cùng trọng số và seed. Lưu mốc thời gian riêng cho nạp mạng, đọc âm thanh, mã hóa, suy luận, giải mã, ghép và ghi tệp. Đo cả lượt khởi động đầu tiên lẫn các lượt đã có mô hình trong bộ nhớ.

| Yếu tố thay đổi | Cách đối chiếu | Nguy cơ phải canh |
| --- | --- | --- |
| Độ dài cửa sổ | Giữ cố định đoạn đầu ra được chấm | Thiếu ngữ cảnh |
| Độ chồng và trọng số | So cùng vị trí nối | Click hoặc trống bị nhân đôi |
| Độ chính xác số | So với mốc FP32 cùng đầu vào | NaN, tràn số, méo nhỏ |
| Phân hai GPU | Chia bài độc lập, giữ seed theo bài | Đếm nhầm tốc độ cả lô |
| Tái sử dụng trạng thái | Đo thời gian nạp một lần | Lẫn carry giữa hai bài |

`RTF = số giây tính toán / số giây âm thanh`

Ví dụ giả định mất 45 giây xử lý 90 giây thì RTF = 0,5. Đó là minh họa phép tính, không phải kết quả D016. Khi so VRAM cần nêu đỉnh bộ nhớ mỗi GPU và số bài chạy đồng thời.

### Kết quả và đóng góp có thể ghi

Chưa xác minh được hệ số tăng tốc, mức tiết kiệm VRAM hay phương án thắng của D016. Không chuyển các con số FP16/BF16 từ nghiên cứu khác vào mã này. Giá trị còn lại của câu hỏi là yêu cầu phân biệt tốc độ xử lý với chất lượng phục hồi.

> **Lưu ý:** Mốc có báo cáo kế tiếp là D017. Nếu tìm lại log D016, cần có cấu hình máy, thời lượng, phương pháp đối chứng và tập chấm trước khi điền kết quả.


**Hồ sơ nguồn:** Chưa tìm thấy báo cáo độc lập D016.

## D017 — D017A và A.1 · Bộ đề và người chấm tự động

> Một bản mất hẳn stereo mà điểm PQ vẫn như cũ thì nên tin vào điểm hay tin vào điều mình nghe? Trước hết cần biết PQ nhận được thông tin nào.

### D017A · kiểm tra độ khó giữa các nhóm bài

Đo chênh lệch giữa bản hỏng và sạch của Longform32 theo nhóm train, validation, test nội bộ. Ngoài MSE còn có mức âm, xung đầu nốt, phổ, độ rộng và độ trễ. Ghép với metadata khi có thể. Các thống kê bên dưới lấy từ bảng trung bình theo nhóm.

| Nhóm | MSE ↓ | SI-SDR ↑ dB | Sai lệch RMS tuyệt đối ↓ dB |
| --- | --- | --- | --- |
| 20 bài train | 0,00449 | 17,00 | 1,39 |
| 4 bài validation | 0,00626 | 14,71 | 2,07 |
| 8 bài test nội bộ | 0,00253 | 12,78 | 0,82 |

Validation có sai số mức âm lớn hơn test. Test có MSE thấp nhưng SI-SDR cũng thấp hơn. Độ khó thay đổi theo thước đo, vì bài ít năng lượng có thể có MSE nhỏ dù sai số tương đối đáng kể.

### D017A.1 · kiểm tra PQ bằng thay đổi đã biết

Dùng 8 mẫu thăm dò. Tạo các bản chỉ đổi stereo mà giữ Mid, đổi trái phải, hạ âm lượng, nén, cắt đỉnh, lọc cao. Chấm lại cả GT để biết độ lặp. Kỳ vọng nếu bộ chấm nhạy với stereo, bỏ Side phải làm thay đổi điểm.

| Thay đổi so với GT | ΔPQ trung bình |
| --- | --- |
| Đảo kênh, Side còn 0%, 30% hoặc 65% | 0,00000 |
| Mono một hoặc hai kênh | 0,00000 |
| Cắt đỉnh ở phân vị 80 | −1,11075 |
| Lọc thông thấp 2 kHz | −1,92250 |
| Hạ mức 18 dB | +0,03419 |

### Hệ quả

Mã tiền xử lý lưu trong hồ sơ lấy trung bình hai kênh về mono, khiến phần Side triệt tiêu. Trong thiết lập này PQ phản ứng rõ với mất phổ và méo mạnh, nhưng gần như bỏ qua thay đổi chỉ nằm ở Side. Cần đo riêng Side/Mid, tương quan hoặc IPD và nghe bằng stereo. Chênh số nhỏ ở PQ không tự có nghĩa người nghe phân biệt được.

> **Lưu ý:** D017B1 giải quyết vấn đề còn lại bằng dữ liệu có loại hỏng được tạo và ghi nhận rõ ràng.


**Hồ sơ nguồn:** D017A_FULL32_Reports.zip; D017A1_FULL32_Reports.zip.

## D017B — D017B1 · Từ Longform32 sang Restoration64

> Dùng lại 32 bài quá nhiều lần khiến mọi lựa chọn có nguy cơ thích ứng với bộ bài đó. Restoration64 tạo một môi trường mới để theo dõi loại lỗi và độ mạnh.

### Tài nguyên và cách tổ chức

64 nguồn nhạc, chia theo bài thành 40 huấn luyện, 12 validation, 12 giữ riêng. Mỗi bài có 6 tình huống trong kế hoạch, tổng 384. Nguồn tham chiếu được dựng từ MP3, độ sạch bản master gốc chưa được xác thực. Việc kiểm tra trùng dựa trên mã nguồn và dấu vân tay tại cùng vị trí vẫn có giới hạn.

Bản FAST dùng **72 ca validation**, mỗi ca có ngữ cảnh 30 giây và chấm 10 giây giữa. Có 13 nhãn xuất hiện trong bảng, gồm clean, mono, destereo, clipping, compression, punch, volume, brightness, darkness, clarity, muddiness, small_room và mixed3. Mỗi ca chỉ mang nhãn kịch bản tương ứng.

### Kỳ vọng và kết quả

Nếu WRP trước đó chỉ tốt nhờ x gần GT, lợi thế có thể suy giảm khi đưa lỗi rõ vào. So phương pháp trên cùng ca, dùng NMSE để giảm tác động của bài to hoặc nhỏ. Bảng là trung bình theo ca tính lại từ 720 dòng, bao gồm cả GT.

| Phương pháp | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,30890 | 0,44543 |
| E0_SPECIFIC | 0,69986 | 0,91516 |
| KVAE_NATIVE | 0,33216 | 0,52009 |
| R3 | 0,34664 | 0,55044 |
| WRP_R3 | 0,32215 | 0,49320 |
| WRP_FREQ | 0,32704 | 0,49549 |
| WRP_ADAPT | 0,31275 | 0,46762 |

### Vì sao chưa đủ?

WRP thích nghi giảm sai số so với R3 nhưng chưa vượt COPY trung bình ở hai cột. E0_SPECIFIC có câu lệnh theo lỗi mà vẫn thua. Điều đó thúc đẩy ba việc song song ở D018, gồm huấn luyện lại adapter, cô lập thay đổi của Flow và dựng đối chứng DSP đủ mạnh.

> **Lưu ý:** 72 ca thuộc 12 bài. Khi tính độ bất định, lấy mẫu lại theo bài giúp giữ quan hệ giữa các lỗi phát sinh từ cùng bản nhạc.


**Hồ sơ nguồn:** D017B1_FAST_FULL_Reports.zip; D018B1_FULL_Reports.zip.

## D018 — D018A, A.1 và C · Mạng thực sự học gì?

> D017 cho thấy một hệ thiên về giữ tín hiệu chưa chắc biết sửa lỗi. D018 huấn luyện trên lỗi cân bằng hơn và kiểm tra riêng tác dụng của Flow.

### A → A.1 · ổn định quá trình học

D018A so đầu ra đầy đủ với WRP nhận Flow và WRP nhận tín hiệu phụ bằng 0. Bảng chọn cấu hình giữ **epoch 0** cho cả ba. Đó là trạng thái trước khi học thêm có ích theo tiêu chí chọn. Không được gọi mức này là thành công của huấn luyện.

D018A.1 thử lại tốc độ học, chọn 0,00003 và lưu cả hai nhánh ở bước 180. Trên các đoạn 4 giây của 72 ca validation, so nhánh nhận thông tin Flow với ZERO có cùng mục tiêu. Nếu chỉ có Flow mới giúp phục hồi, khoảng cách với ZERO phải rõ.

| Nhánh A.1 | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,29208 | 0,44071 |
| KVAE_NATIVE | 0,31369 | 0,51471 |
| STABLE_WRP_ZERO | 0,29029 | 0,43804 |
| STABLE_WRP_FLOW | 0,28881 | 0,43629 |

Chênh NMSE giữa FLOW và ZERO chỉ 0,00148. Có cải thiện trung bình nhỏ, chưa đủ để khẳng định phần thông tin riêng của Flow là yếu tố quyết định.

### C · mức thay đổi trong Transformer

Trên các cửa sổ chấm 10 giây của nhánh C, thay mức nội suy latent, prompt, số bước hoặc khớp năng lượng. Dùng cùng tổng hợp theo ca trong nhánh này. Hệ số α so với bước sửa đầy đủ ở đây không phải β của WRP.

| Mốc nhánh C | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,30890 | 0,44543 |
| α = 0 / 0,25 / 1 | 0,42703 / 0,41464 / 0,70085 | 0,59688 / 0,64033 / 0,91542 |
| Khớp trung bình và độ lệch chuẩn | 0,42936 | 0,61590 |
| E0_SPECIFIC | 0,69986 | 0,91516 |

> **Lưu ý:** α nhỏ hạ NMSE so với α = 1 nhưng không thắng COPY. Đừng so ngang hai bảng do độ dài đoạn khác nhau. Nhánh D thử dùng hiểu biết trực tiếp về từng loại lỗi.


**Hồ sơ nguồn:** D018A_BALANCED_FULL_Reports.zip; D018A1_FULL_Reports.zip; D018C_FULL_Reports.zip.

## D018D — D018D và D.1 · DSP sửa âm thanh bằng cách nào?

> DSP là xử lý tín hiệu số. Ở nhánh này ta biết loại hỏng, viết phép biến đổi phù hợp rồi kiểm tra cường độ nào giúp đưa âm thanh về gần bản sạch.

### Bộ phép sửa theo lỗi của D018

**Mức âm.** Nhân mọi mẫu với 10 mũ (gain dB / 20). Tăng 6 dB gần gấp đôi biên độ. **Màu âm.** Tách dải 250–700 Hz để giảm đục khi xử lý muddiness, hoặc phần trên 4 kHz để tăng hay giảm độ sáng. Trộn phần đã tăng giảm vào tín hiệu và giữ đỉnh trong giới hạn.

**Stereo.** Tách M = (L + R)/2 và S = (L − R)/2. Với destereo, khuếch đại S rồi tạo L mới = M + S mới, R mới = M − S mới. Khi đã mono hoàn toàn thì S bằng 0. Một thử nghiệm tạo S giả bằng phần cao của M trễ 53 mẫu chỉ có thể tạo cảm giác rộng, không suy ra chính xác trái phải cũ.

**Động học.** Theo dõi năng lượng ngắn hạn so với mức tham chiếu để thay gain theo thời gian. Với punch, so cửa sổ nhanh khoảng 3 ms với mức chậm khoảng 80 ms để ưu tiên cạnh đánh. **Clipping** dùng mẫu còn lành quanh đỉnh phẳng để nội suy. **Vang ngắn** so bao nhanh và chậm, giảm phần năng lượng đang tắt. Đây là phép xấp xỉ.

### D.1 · chọn cường độ từ bài tương tự

Ở 240 ca train, thử một lưới mức sửa và ghi NMSE của từng mức. Với bài mới, lấy đặc trưng phù hợp với lỗi, tìm các mẫu gần sau chuẩn hóa. Trung bình chi phí của hàng xóm với trọng số lớn hơn khi gần, trộn với chi phí trung bình toàn nhóm để bớt phụ thuộc vài mẫu, chọn mức chi phí thấp nhất. Dùng validation 72 ca.

| Phương pháp | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,30890 | 0,44543 |
| DSP_FIXED | 0,19042 | 0,30884 |
| DSP_ADAPTIVE | 0,18399 | 0,29635 |
| DSP_CV_SELECTED | 0,18379 | 0,29550 |

> **Lưu ý:** DSP là đối chứng mạnh khi biết lỗi. D025 cũng có một phương án tên DSP_ADAPTIVE nhưng nó chuyển phổ từ tín hiệu hướng dẫn của Flow. Hai thuật toán khác nhau.


**Hồ sơ nguồn:** D018D_FULL_Reports.zip; D018D1_FULL_Reports.zip.

## D018B — D018B1–B2 · Hybrid xuất hiện như thế nào?

> DSP có thể cân mức và sửa màu âm rất hiệu quả. Mạng có thể bổ sung một phần thay đổi khó viết bằng công thức. Kết hợp chúng ra sao để biết phần nào đóng góp?

### B1 · chọn một đường xử lý

Với từng nhãn lỗi, xét COPY, DSP và các nhánh mạng sẵn có. Loại cấu hình vi phạm giới hạn NMSE, lệch phổ, Mel-SSIM hoặc cắt đỉnh. Xếp theo cải thiện NMSE và mức giảm lỗi đích RI. Thử bỏ từng bài để xem thứ hạng có nhạy với một bài đặc biệt. **Router** ở đây là bảng quy tắc chọn đường theo loại lỗi đã biết.

### B2 · thực sự kết hợp sóng âm

Gọi D = DSP(x), N(x) là đầu ra mạng và a bằng 0,25 hoặc 0,50. **Song song** chạy hai nhánh trên cùng x, lấy thay đổi N(x) − x cộng vào nền D. **Nối tiếp** cho mạng nghe bản D đã sửa, chỉ lấy thêm một phần thay đổi mới. Hai kết quả khác nhau vì mạng có thể phản ứng khác với đầu vào D.

`PARALLEL = D + a × [N(x) − x]`

`SEQUENTIAL = D + a × [N(D) − D]`

| 72 ca validation | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| DSP_PRACTICAL | 0,19042 | 0,30884 |
| NEURAL theo nhóm | 0,23141 | 0,35749 |
| ROUTER_ONLY | 0,18197 | 0,28980 |
| PARALLEL25 / 50 | 0,17951 / 0,18538 | 0,30310 / 0,31145 |
| SEQUENTIAL25 / 50 | 0,18109 / 0,18947 | 0,30860 / 0,32195 |
| HYBRID_LOCKED | 0,16429 | 0,27437 |

### Đọc chữ LOCKED cho đúng

B2 cố định lựa chọn tốt theo từng nhãn **sau khi so trên validation**. Ví dụ clipping dùng PARALLEL50, muddiness dùng SEQUENTIAL50, volume dùng DSP. Bảng lịch sử còn chọn COPY cho clean, clarity và mono. Đây là đặc điểm của thí nghiệm lúc đó. Mục tiêu cuối của dự án loại việc dùng COPY như phương án dự thi.

> **Lưu ý:** Điểm LOCKED có lợi thế vì được chọn trên chính validation. D018E và D019 phải kiểm tra méo, mức đỉnh và tính ổn định trên phạm vi khác.


**Hồ sơ nguồn:** D018B1_FULL_Reports.zip; D018B2_FULL_Reports.zip.

## D018E — D018E · Cải thiện có đi kèm méo?

> Khi cộng hai nhánh, đỉnh có thể vượt ngưỡng dù từng nhánh riêng đều an toàn. Ngược lại, các thành phần lệch pha có thể làm tiếng trống biến mất. Chỉ nhìn NMSE trung bình sẽ không thấy hết hai rủi ro này.

### Thiết kế kiểm tra

Dùng một tập con **24 ca khớp phương pháp** để so công bằng với nhánh mạng. Có thêm bảng DSP trên 72 ca. Tách bản kết hợp ban đầu RAW và các biến thể can thiệp vào đỉnh, năng lượng, pha, dải tần hoặc nhiều điều kiện cùng lúc. Ghi dấu hiệu triệt tiêu, sai số dạng sóng và phổ.

**Bảo vệ đỉnh** giới hạn mức của bản kết hợp khi có nguy cơ vượt biên. **Bảo vệ năng lượng** kiểm tra mức sau sửa. **Bảo vệ pha** quan tâm các thành phần có thể triệt nhau. Mỗi can thiệp có thể giảm một kiểu lỗi đồng thời làm yếu âm sắc hoặc động lực cần giữ.

| Bảng matched24 | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,26413 | 0,42346 |
| DSP_PRACTICAL | 0,15301 | 0,26426 |
| NEURAL | 0,16042 | 0,31417 |
| RAW | 0,13717 | 0,27444 |
| PEAK_GUARD | 0,12413 | 0,25187 |
| ENERGY_GUARD / PHASE_GUARD | 0,13717 | 0,27444 |
| BAND_GUARD | 0,15648 | 0,29699 |
| COMBINED_GUARD | 0,14351 | 0,27418 |

### Kỳ vọng và phát hiện

Giới hạn đỉnh giúp ở cả hai cột so với RAW. Thêm tất cả cơ chế kiểm tra cùng lúc không cho kết quả tốt nhất. ENERGY và PHASE trùng điểm trung bình với RAW ở độ chính xác hiển thị. Không thể suy ra chúng có ích ở mọi loại lỗi hoặc mọi mức mạnh.

### Điều còn thiếu

Tệp trạng thái FAD của D018E ghi lỗi SystemExit(2). Vì vậy không ghi FAD là 0 hay dùng nó để xếp hạng. D019–D020 cần kiểm tra lại trên các bộ ca có nguồn, độ dài và cách xử lý rõ ràng.

> **Lưu ý:** Khi một biện pháp bảo vệ giúp nhiều, cần chạy lại chính biện pháp đó trên cả DSP riêng. Nếu DSP cũng tăng tương tự, phần lợi ích riêng của phối hợp sẽ nhỏ hơn tưởng ban đầu.


**Hồ sơ nguồn:** D018E_FULL_Reports.zip; D018B2_FULL_Reports.zip.

## D019 — D019A · Khóa phương pháp rồi mới mở tập test

> Đây là một trong những mốc quan trọng nhất của chuỗi. Hybrid còn giữ lợi thế trước DSP khi gặp những bài chưa dùng để chọn công thức D018 hay không?

### Đặt bài kiểm tra

Cố định bảng phương án lấy từ D018. Mở 12 bài test Restoration64, 6 ca mỗi bài, tổng 72 ca × 9 phương pháp = 648 dòng. Nhãn hỏng thật được cung cấp. GT chỉ dùng chấm. Việc được biết “đây là clipping” đã là thông tin quan trọng mà hệ tự động thực tế có thể không có.

**HYBRID_LOCKED** dùng bảng phối hợp D018B2. **MASTER_ROUTE** thay một số lựa chọn như chuyển clipping và punch sang nhánh mạng. **TASK_FIRST** ưu tiên cách sửa nhãn đích, ví dụ dùng E0_SPECIFIC cho một số lỗi phổ và không gian. Tên MASTER_ROUTE ở đây là bảng chọn, chưa phải chuỗi cân LUFS của D024.

| Test theo bài, biết nhãn | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,3065 | 0,4623 |
| E0_SPECIFIC | 1,2203 | 0,9697 |
| DSP_PRACTICAL | 0,1918 | 0,3381 |
| NEURAL | 0,3418 | 0,4101 |
| ROUTER_ONLY | 0,2758 | 0,3413 |
| TASK_FIRST | 0,2926 | 0,4747 |
| MASTER_ROUTE | 0,1828 | 0,3166 |
| HYBRID_LOCKED | 0,1815 | 0,3122 |

### Chênh lệch có đủ chắc không?

Tính lại từ từng cặp trong case_metrics. Với NMSE, Hybrid thắng DSP ở 35 ca, thua 19, hòa 18 theo ngưỡng 0,000000001. Trung bình DSP trừ Hybrid là +0,01027, tương đương giảm khoảng **5,4%**. Lấy mẫu lại 12 bài có hoàn lại 10.000 lần, giữ sáu ca đi cùng bài, cho khoảng 95% từ −0,03460 đến +0,04338. Khoảng này chứa 0.

> **Lưu ý:** Đối chiếu manifest D019A với split của A19, K19 và C0 cho thấy cả 12 mã bài test ở đây đều trùng nhóm test_reserved của các lượt D025 đó. D025 vẫn tách chúng khỏi phát triển. Do đã xem kết quả D019A, cần tập nguồn mới để xác nhận kết luận hình thành sau đó.


**Hồ sơ nguồn:** D019A_FULL_Reports.zip; D018B2_FULL_Reports.zip; D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025C0_FULL_Reports.zip.

## D019B — D019B–C · Giữ đỉnh và tính liên tục của bản dài

> D018E cho thấy giới hạn đỉnh giúp trên 24 ca. D019B mở rộng phạm vi, còn D019C kiểm tra điều gì xảy ra nếu ghép và xử lý cả 90 giây.

### D019B · độ bền của bảo vệ đỉnh

Trên 72 ca validation, chạy các bản LOCKED, MASTER_ROUTE và TASK_FIRST có hoặc không thêm bước giới hạn đỉnh. Việc giảm toàn bộ biên độ để giữ một đỉnh ngắn an toàn có thể kéo mức của cả câu nhạc xuống. Kỳ vọng là giảm lỗi đỉnh với tổn thất ở các mặt khác đủ nhỏ.

| 72 ca validation | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| HYBRID_LOCKED | 0,1643 | 0,2744 |
| HYBRID_LOCKED_PEAK | 0,1670 | 0,3030 |
| MASTER_ROUTE | 0,1659 | 0,2816 |
| MASTER_ROUTE_PEAK | 0,1681 | 0,3081 |
| TASK_FIRST | 0,2803 | 0,4516 |
| TASK_FIRST_PEAK | 0,2796 | 0,4686 |

Sau khi bảo vệ đỉnh, sai số phổ tăng ở cả ba cặp. Điều đó giải thích vì sao kết quả tốt của PEAK_GUARD trên tập con D018E chưa thể áp dụng cho mọi bản.

### D019C · chạy dài

Dùng 4 bài validation với 24 tình huống, 9 đầu ra mỗi ca. Chạy đường xử lý 90 giây và kiểm tra thêm hành vi ở chỗ nối. Đây là tập con theo bài, nên độ bất định lớn hơn số hàng gợi ý.

| 24 ca dài | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,2614 | 0,4168 |
| E0_SPECIFIC | 0,6796 | 0,8977 |
| DSP_PRACTICAL | 0,1535 | 0,2704 |
| HYBRID_LOCKED | 0,1196 | 0,2321 |
| MASTER_ROUTE / có PEAK | 0,1218 / 0,1315 | 0,2421 / 0,2850 |

### Hướng tiếp

Mức trung bình của LOCKED tốt trên bốn bài này. Vẫn phải nghe sát vị trí nối và đo độ ổn định mức âm. Một chỉ số toàn bài có thể che tiếng hụt chỉ dài 100 ms.

> **Lưu ý:** D020 tách riêng màu âm, stereo, mức phát hành và chuẩn suy luận gốc. Mỗi nhánh chỉ thay một nhóm yếu tố để giải thích được đánh đổi.


**Hồ sơ nguồn:** D019B_FULL_Reports.zip; D019C_FULL_Reports.zip; D018E_FULL_Reports.zip.

## D020 — D020A và B · Màu âm, stereo và mức phát hành

> Có cần lấy toàn bộ đầu ra SonicMaster nếu ta chỉ muốn mượn độ sáng hoặc độ rộng của nó? Có nên chấm một bản được đưa về −14 LUFS trực tiếp với GT chưa đổi mức?

### A · chỉ lấy đặc điểm cần dùng

Trên 72 ca validation, lấy H là Hybrid đã khóa. Cân mức tín hiệu hướng dẫn E0 hoặc NEURAL với H. Nhánh **TONAL** dùng thông tin dải tần để đổi màu âm. **SIDE** giữ Mid của H và đưa một phần Side từ bản hướng dẫn, ở hệ số 0,5 hoặc 1. **JOINT** kết hợp cả hai. Cách này cố gắng giữ giọng ở giữa, chỉ thay thông tin hai bên khi cần.

| Nhánh A | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| HYBRID_LOCKED | 0,1643 | 0,2744 |
| SIDE_NEURAL 0,5 | 0,1653 | 0,2740 |
| SIDE_E0 1,0 | 0,1728 | 0,2872 |
| JOINT 0,5 / 1,0 | 0,1691 / 0,1923 | 0,2858 / 0,3139 |

Mượn thêm Side có thể giúp một mặt mà làm sai mặt khác. Nếu Side mang tiếng chũm chọe hoặc bè phối khác, dùng quá mạnh có thể thay cả nhạc cụ.

### B · tách gain và limiter

**Gain** đưa mức tổng về gần −14 LUFS, giới hạn thay đổi ±6 dB. **Limiter** nhìn trước vùng có đỉnh lớn, hạ chung hai kênh rồi nhả dần, thử thời gian nhả 80 và 200 ms. Lấy mẫu nội suy 4 lần để kiểm tra đỉnh giữa các mẫu, trần đặt gần −1 dBTP. Mức đích là lựa chọn thử nghiệm của dự án.

| Nhánh B | NMSE ↓ | Lệch LUFS với GT ↓ | Lệch đích −14 ↓ |
| --- | --- | --- | --- |
| HYBRID_LOCKED | 0,1643 | 1,42 | 4,28 |
| GAIN_ONLY | 0,3162 | 3,48 | 1,11 |
| GAIN_LIMITER | 0,3162 | 3,48 | 1,12 |
| LIMITER_80 | 0,1646 | 1,46 | 4,24 |

> **Lưu ý:** Cùng một thao tác giúp bản nghe sát mức phát hành nhưng xa bản sạch chưa chuẩn hóa. Vì vậy cần hai bảng riêng cho phục hồi và mastering, cùng một cách chuẩn hóa cho các phương pháp trong mỗi bảng.


**Hồ sơ nguồn:** D020A_FULL_Reports.zip; D020B_FULL_Reports.zip.

## D020X — D020C–E · Kiểm tra E0 gốc và FAD

> Nếu chương trình gốc trả về file dài hơn đầu vào, tự cắt đủ 90 giây có làm nó trở thành một mốc so sánh công bằng? D020D đo trực tiếp để trả lời.

### C · thử phối hợp theo cảm nhận

Trên 72 ca validation, trộn một phần bản hướng dẫn vào Hybrid đã khớp mức. PERCEPT_BLEND với tỉ lệ 25%, 50%, 75% cho NMSE lần lượt 0,1773, 0,2228 và 0,3009, so với 0,1643 của Hybrid gốc. Bước FAD của C lỗi vì bộ xử lý âm thanh không còn nhận tên tham số cũ. Không có giá trị FAD hợp lệ cho lần ấy.

### D · chạy nguyên đường suy luận để đo kích thước

Sáu lần chạy, gồm hai ca 30 giây, đều có kết quả. Tệp được đo trước mọi thao tác cắt. Bảng này mô tả phiên bản mã đã cố định trong thí nghiệm.

| Độ dài vào | Độ dài trả ra | Số mẫu dư mỗi kênh |
| --- | --- | --- |
| 10 giây | 29,95374 giây | 879.960 |
| 20 giây | 29,95374 giây | 438.960 |
| 30 giây, hai ca | 49,90748 giây | 877.920 |
| 45 giây | 69,86122 giây | 1.096.380 |
| 90 giây | 109,76871 giây | 871.800 |

Phần dư cuối file và sự trôi mốc bên trong là hai hiện tượng khác nhau. Cắt phần đuôi có thể làm đúng tổng số mẫu nhưng vẫn để tiếng trống và lời ca ở sai thời điểm. D021B đo lại độ trễ tại nhiều vị trí.

### E · chạy lại đánh giá cảm nhận

Trên 24 ca khớp thuộc 4 bài, FAD-CLAP của COPY là 0,11910, E0_SPECIFIC 0,28166, DSP 0,05830, HYBRID_LOCKED 0,04928 và TONAL_GAIN_1.0 0,04871. Nhánh chỉ đổi Side gần như trùng Hybrid vì đặc trưng dùng bản mono. Một thay đổi nhỏ như 0,00057 chưa đủ để kết luận nghe hay hơn.

> **Lưu ý:** Đặc trưng có 512 chiều trong khi 24 mẫu chỉ cho hạng hiệp phương sai tối đa 23. D021C tăng độ phủ và vẫn báo số bài riêng để tránh thổi phồng lượng bằng chứng.


**Hồ sơ nguồn:** D020C_FULL_Reports.zip; D020D_FULL_Reports.zip; D020E_FULL_Reports.zip.

## D021 — D021A–C · Ghép các cải tiến và kiểm tra lại

> Các sửa đổi từng phần tốt ở D020 có cộng dồn khi dùng cùng một hệ thống không? D021 cố định quy tắc rồi kiểm tra ba mặt.

### A · quy tắc tích hợp khi biết nhãn

Bắt đầu từ Hybrid đã khóa. Với brightness và clarity, lấy tỉ lệ RMS dải trên 4 kHz của E0 đã cân mức so với Hybrid, chặn tỉ lệ 0,25–4 rồi thay độ lớn dải đó. Với mono dùng Side từ E0, với destereo lấy trung bình hai Side. Punch và clipping dùng nhánh NEURAL. Còn lại dùng nền Hybrid.

**INTEGRATED_PERCEPT** thử thêm 25% E0 đã cân mức cho punch và phòng nhỏ. **LIMITER** kiểm soát đỉnh. **DELIVERY** còn thay mức về gần −14 LUFS. Đây vẫn là quy tắc dựa vào nhãn, chưa tự hiểu loại hỏng.

| 72 ca validation | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| HYBRID_LOCKED | 0,1643 | 0,2744 |
| INTEGRATED_TONAL | 0,1643 | 0,2747 |
| INTEGRATED_CORE | 0,1671 | 0,2850 |
| INTEGRATED_PERCEPT | 0,1652 | 0,2896 |
| INTEGRATED_DELIVERY | 0,3100 | 0,5145 |

### B · đo độ trôi theo thời gian

Đo độ trễ ở nhiều cửa sổ, khớp đường xu hướng rồi quy đổi ra 90 giây. Trung bình trên 4 nguồn, Oobleck RAW ước tính −194,33 ms, bản ANCHOR khoảng −0,008 ms. Cả hai nhánh KVAE gần 0 theo phép đo này. Ở bảng dài 24 ca, HYBRID_LOCKED đạt NMSE 0,1196 và CORE 0,1221. OFFICIAL_RAW_PREFIX chỉ có 2 hàng, không đem so trung bình với 24 ca.

### C · 216 cửa sổ từ 12 bài

LOCKED có NMSE 0,1622 và FAD-CLAP 0,03690. CORE đạt 0,1683 và 0,03536. FAD thấp hơn nhưng sai số dạng sóng cao hơn. Hai chỉ số trả lời hai câu hỏi khác nhau.

> **Lưu ý:** Việc ghép mọi tinh chỉnh không tạo chiến thắng đồng loạt. D022 tách theo nhóm lỗi và bắt đầu bỏ giả định được cho biết nhãn đúng.


**Hồ sơ nguồn:** D021A_FULL_Reports.zip; D021B_FULL_Reports.zip; D021C_FULL_Reports.zip.

## D022 — D022A–C · Mở rộng lỗi phổ, stereo và tiếng vang

> Một phương pháp có thể xử lý được phòng nhỏ nhưng phá hỏng bản thu phòng lớn. D022 kiểm tra liệu cùng công thức có chuyển được sang tình huống mới.

### A · sửa phổ và độ rộng có điều kiện

90 cửa sổ gồm brightness, clarity, darkness, destereo, mono và clean. Thử hiệu chỉnh phổ, chuyển Side đầy đủ hoặc giảm mức theo độ tin cậy, dùng mạng cho bản tối và ghép các cách lại. NMSE của COPY 0,1004, DSP 0,0800, HYBRID_LOCKED 0,0780, A_SIDE_CONF 0,0806, A_COMBINED 0,0807. Có cải thiện so với đầu vào nhưng chưa vượt nền khóa ở trung bình nhóm.

### B · dự đoán đuôi vang bằng WPE

**Weighted Prediction Error** làm việc theo thời gian và tần số. Ở mỗi tần số, dùng các khung quá khứ từ cả hai kênh để ước lượng phần hiện tại có thể do tiếng vang muộn. Chừa khoảng trễ để giảm nguy cơ trừ mất âm trực tiếp. Tìm hệ số dự đoán bằng bình phương tối thiểu có trọng số, trừ phần dự đoán rồi ước lượng lại trọng số.

Ở nhánh này cấu hình mặc định dùng 5 khung dự đoán, trễ 3 khung và 2 vòng. B_WPE dùng WPE cho small_room, ca khác giữ đường nền theo thiết kế. Trên cả 81 cửa sổ có 5 nhãn, NMSE của COPY 0,1598, LOCKED 0,1557, B_WPE 0,2119 và B_WPE50 0,1636. Không quy trung bình này riêng cho phòng nhỏ.

### C · mở rộng và phục hồi lần chạy

Bảng đầu có 144 ca, gồm các nhãn cũ và airiness, boominess, warmth, vocals, xband, microphone. Bản ROOM_ONLY sau sửa kiểu số có 24 ca big_room và mixed_room. Giữ riêng hai bảng để thấy khác biệt.

| Phạm vi | COPY ↓ | DSP ↓ | C_TRANSFER ↓ | C_CONSERVATIVE ↓ |
| --- | --- | --- | --- | --- |
| 144 ca đầu, NMSE | 0,2437 | 0,1584 | 0,1533 | 0,1784 |
| 24 ca phòng bổ sung | 0,2750 | 0,6702 | 0,3116 | 0,2569 |

> **Lưu ý:** Bản chuyển mạnh giúp trung bình ở nhóm đầu nhưng làm nhóm phòng xấu đi. Giảm cường độ giúp ở nhóm phòng. D023D và LC kiểm tra liệu có thể giảm đuôi mà giữ âm nhạc.


**Hồ sơ nguồn:** D022A_FULL_Reports.zip; D022B_FULL_Reports.zip; D022C_FULL_Reports.zip; D022C_ROOM_ONLY_Reports.zip.

## D022E — D022D–E · Khi không còn biết lỗi thật

> Bản thu đến từ người dùng thường không kèm nhãn “phòng nhỏ, mức 3”. Việc phải tự tìm lỗi làm thay đổi hoàn toàn độ khó.

### D · đổi câu lệnh, giữ cùng âm thanh

Giữ 72 ca, ngữ cảnh 30 giây, chấm giữa 10 giây, 10 bước và seed 0. Thay mô tả chính xác bằng câu chung, câu diễn đạt khác, chuỗi rỗng hoặc câu sai. Chuỗi rỗng vẫn đi qua bộ mã hóa văn bản. Đối chứng VAE_RECON bỏ Flow.

| Cách chạy | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY / VAE_RECON | 0,3089 / 0,4270 | 0,4454 / 0,5969 |
| E0_SPECIFIC / EMPTY | 0,6999 / 0,7501 | 0,9152 / 0,9298 |
| E0_GENERIC / PARAPHRASE | 0,8815 / 0,8860 | 0,9611 / 0,9679 |
| E0_WRONG | 1,4067 | 1,0055 |

### E · tự phân loại rồi chọn bộ sửa

Huấn luyện **ExtraTrees**, tập hợp nhiều cây quyết định dùng các phép chia ngẫu nhiên trên đặc trưng âm thanh. Dự đoán loại lỗi và độ tin cậy. Hiệu chuẩn ngưỡng trên phần tách từ tập train. Nếu dự đoán vượt ngưỡng thì cho phép dùng tuyến xử lý tương ứng.

Trên 72 ca, độ chính xác là 69,44%, macro-F1 0,6555. Với ngưỡng 0,25, hệ chấp nhận 83,33% ca và đúng 75% trong phần đã nhận. Nhưng NMSE là **4,9633** với AUTO_ROUTE và **3,0215** với AUTO_GATED, trong khi ORACLE_CORE biết nhãn đạt 0,1671.

### Một trường hợp làm sai số tăng mạnh

Ở song_009_compression_2, bộ phân loại đoán volume. Bản AUTO_ROUTE nhận NMSE khoảng 139,91. Song_009_punch_2 cũng bị đoán volume với độ tin cậy 0,270, vừa đủ qua ngưỡng. NMSE của AUTO_ROUTE ở ca này là 85,48. Đó là lý do chỉ đếm số lần đoán đúng chưa đủ.

> **Lưu ý:** D023 chuyển từ hỏi “đoán đúng nhãn không” sang hỏi “nếu sửa sai thì thiệt hại bao nhiêu”. Chữ blind ở đây nói về thông tin thuật toán được phép biết, độc lập với việc nghe có hiện tên hay không.


**Hồ sơ nguồn:** D022D_FULL_Reports.zip; D022E_FULL_Reports.zip.

## D023 — D023A và B · Giảm thiệt hại khi đoán sai

> Sau D022E, một phán đoán sai có thể lấn át hàng chục lần sửa đúng. D023 tách bài toán kiểm soát rủi ro khỏi bài toán hiểu nhiều lỗi cùng lúc.

### A · giới hạn hành động

Chạy 216 cửa sổ từ 72 ca validation. **A_CLASS_GATE** đặt ngưỡng theo từng nhãn. Ví dụ volume cần độ tin cậy 0,40, muddiness 0,25. Ngưỡng 1,01 khiến một số nhãn không được tự động chấp nhận. Các nhánh khác giới hạn thay đổi gain khoảng 6 dB, mức RMS phần dư khoảng 45% đầu vào, hoặc yêu cầu các nguồn đồng thuận.

| Phương án | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| AUTO_ROUTE / AUTO_GATED | 5,1799 / 3,3664 | 0,8231 / 0,6244 |
| COPY | 0,3052 | 0,4352 |
| A_CLASS_GATE | 0,1849 | 0,3041 |
| A_ADAPTIVE_STRENGTH | 0,2811 | 0,4169 |
| A_FULL_CONTROLLER | 0,2953 | 0,4280 |
| HYBRID_LOCKED có nhãn thật | 0,1622 | 0,2699 |

Ngưỡng riêng theo lớp kiểm soát được nhiều ca tai hại. Xiết đồng thời quá nhiều giới hạn có thể ngăn cả các thay đổi có ích. Các cơ chế trả về đầu vào ở nghiên cứu lịch sử là công cụ chẩn đoán.

### B · nhận nhiều lỗi trên cùng bản nhạc

Sinh 1.800 cửa sổ fit, 600 hiệu chuẩn và 360 validation. Với mỗi loại lỗi, mô hình ước lượng xác suất riêng, dùng ngưỡng theo lớp và dự đoán thêm mức mạnh. So cây trên đặc trưng thủ công, đặc trưng mở rộng, CLAP đóng băng và tổ hợp nhiều bộ dự đoán.

B_ENSEMBLE được chọn theo macro-F1 trên hiệu chuẩn. Validation đạt macro-F1 0,5156, mAP 0,5497, nhưng **đúng trọn bộ nhãn chỉ 9,72%**. Trên 84 tổ hợp chưa thấy, tỉ lệ đúng trọn bộ còn 5,95%. B_EXTRATREES có macro-F1 0,5055 và đúng trọn bộ 17,50% trên toàn validation.

> **Lưu ý:** F1 theo từng loại và xác suất đúng hết cùng lúc là hai mục tiêu khác nhau. Nhánh B chỉ dự đoán lỗi. Chưa có bằng chứng rằng cứ tăng F1 sẽ làm nhạc hay hơn.


**Hồ sơ nguồn:** D023A_FULL_Reports.zip; D023B_FULL_Reports.zip.

## D023C — D023C–E · Màu âm, phòng và yêu cầu người nghe

> Ba nhánh cùng kiểm tra cách sửa đúng phần cần sửa. Nếu yêu cầu giảm tiếng ù, một hệ có thể vẫn bị đánh giá kém vì làm mờ tiếng hát hoặc làm yếu trống.

### C · học theo phổ của bản hướng dẫn

10 loại EQ × 18 cửa sổ = 180. Lấy chênh mức theo dải giữa x và bản hướng dẫn từ mô hình. Làm trơn, giới hạn hệ số rồi áp vào x. **Availability** giảm tăng cường ở dải hầu như trống vì chỉ khuếch đại nhiễu sẽ vô ích. **Agreement** giảm mức bù khi DSP và bản hướng dẫn đề xuất hai hướng ngược nhau.

NMSE của COPY 0,2118, DSP 0,1584, C_MULTIBAND 0,1606, C_AVAILABILITY 0,1605, C_FULL 0,1673. DSP vẫn là mốc rất cạnh tranh. Hồ sơ còn so độ nhạy định nghĩa chỉ số phổ, chưa xác nhận trùng mã chấm gốc của bài báo.

### D · khử vang có xét nhạc cụ

126 cửa sổ small_room, big_room, mixed_room và clean. Tách tương đối vùng âm kéo dài và vùng gõ bằng mặt nạ hài âm/bộ gõ (HPSS). Thử bảo vệ đầu nốt, thay đổi lượng giảm đuôi và trộn tín hiệu khử vang ở nhiều mức. Mặt nạ chỉ gợi ý vùng cần giữ. Nốt violin kéo dài cũng có thể trông giống đuôi phòng.

| Mức trộn trong D | COPY | 15% | 30% | 50% | 75% | 100% |
| --- | --- | --- | --- | --- | --- | --- |
| NMSE ↓ | 0,3258 | 0,3163 | 0,3204 | 0,3471 | 0,4145 | 0,5197 |

### E · sửa theo ý định

Dùng 72 ca gốc và 24 nguồn hỗn hợp phát sinh thêm. Thử câu đúng, sai, chung, diễn đạt lại, mâu thuẫn, nhiều yêu cầu và chỉ sửa một phần. Bộ phân tích dùng quy tắc ngôn ngữ cố định. Tái tạo đích riêng cho yêu cầu chọn lọc bằng cùng seed và thứ tự tạo lỗi.

Với câu đúng, NMSE của E_FULL là 0,2916 so với COPY 0,3089. Với câu sai, E_FULL là 0,3195 so với COPY 0,3089. Trên yêu cầu chọn lọc, E_FULL 0,2441, COPY 0,2731. Các kịch bản sáng tạo có đích khác, cần đọc riêng.

> **Lưu ý:** D023C–E cho thấy phải xét đúng mục tiêu của từng lần sửa. Con số chung gộp câu sai, câu sáng tạo và yêu cầu phục hồi toàn bộ rất khó diễn giải.


**Hồ sơ nguồn:** D023C_FULL_Reports.zip; D023D_FULL_Reports.zip; D023E_FULL_Reports.zip.

## D023T — D023TA–TC · Can thiệp ngay trong Flow

> D06 từng cho thấy kéo latent về gần đầu vào có ích. D023T hỏi liệu từng bước hoặc từng khối trong Transformer đang thay đổi quá mạnh.

### TA · đi theo quỹ đạo thật

Giữ Oobleck 645 khung, ngữ cảnh 30 giây, chấm 10 giây giữa trên 72 ca. Giải mã sau từng bước Euler. So thêm Euler 5, 20 bước và RK4. Euler dùng hướng tại một điểm. RK4 kết hợp bốn lần đánh giá hướng trong mỗi bước để xấp xỉ đường đi chính xác hơn, nên 10 bước RK4 tốn nhiều lần gọi mạng hơn 10 bước Euler.

| Trạng thái hoặc bộ giải | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| VAE_RECON | 0,4270 | 0,5969 |
| Sau bước 1 / 2 / 5 | 0,4123 / 0,4075 / 0,4329 | 0,5966 / 0,6102 / 0,6818 |
| Sau bước 9 / 10 | 0,6147 / 0,6999 | 0,8516 / 0,9152 |
| Euler 20 / RK4 10 | 0,7019 / 0,6964 | 0,9174 / 0,9139 |

Đi xa hơn theo quỹ đạo không nhất thiết gần GT hơn. Bước 2 có NMSE tốt nhưng MR-STFT đã cao hơn VAE. Kết quả không chứng minh có thể chọn bước 2 cho mọi loại lỗi.

### TB · giảm đóng góp của nhóm khối

Trên 24 ca, giảm một nửa cập nhật của nhóm khối đầu, giữa hoặc cuối. Thử riêng attention, phần kết nối thông tin giữa vị trí, và MLP, phần biến đổi đặc trưng. NMSE của E0 0,6644, ATTN_EARLY50 0,5095, MLP_DUAL50 0,4744 và VAE_RECON 0,3474. Đây là can thiệp khi suy luận, không huấn luyện lại.

### TC · giảm vận tốc

Trên 72 ca, GLOBAL50 nhân 0,5 lên vận tốc tại **mỗi** bước rồi dùng trạng thái mới để tính bước kế. NMSE là 0,4856, so với E0 0,6999, TOP25_HALF 0,5118 và RANDOM25_HALF 0,6563. Bản COPY đạt 0,3089.

> **Lưu ý:** GLOBAL50 giúp hạn chế biến dạng so với E0 và trở thành tín hiệu hướng dẫn về sau. Nó khác cả nội suy điểm cuối ở D06 và trộn 50% sóng âm ở Q1.1.


**Hồ sơ nguồn:** D023TA_FULL_Reports.zip; D023TB_FULL_Reports.zip; D023TC_FULL_Reports.zip.

## D023T2 — D023T1–T2 · So khi mức can thiệp bằng nhau

> Nếu giảm tốc ở một số kênh cho kết quả tốt hơn, liệu do ta chọn đúng kênh hay do tổng lượng thay đổi đã nhỏ đi? Đây là câu hỏi của D06.2 đặt lại bên trong từng bước Flow.

### T1A · tìm khối ảnh hưởng lớn

Sàng lọc 21 cách can thiệp trên 13 ca huấn luyện, mỗi loại một ca. Chọn khối đơn số 12 và phần attention của khối kép số 5, thử cường độ rồi cố định trước validation. Việc giảm attention tác động đến quan hệ chung, không cô lập riêng âm thanh. Đối chứng khớp mức thay đổi ở bước đầu, những bước sau có thể đi khác.

Trên 72 ca, SELECTED_0 và SELECTED_1 đạt NMSE 0,5875 và 0,6306. GLOBAL50 đạt 0,4856. Chưa có lợi thế trung bình cho can thiệp riêng vào một khối.

### T1B · độ nhạy decoder

8 ca train × 2 trạng thái × 64 kênh = 1.024 phép thăm dò. Xem khi thay đổi kênh nào thì mức RMS, phần cao hoặc Side ở đầu ra thay đổi mạnh. Dùng hồ sơ này giảm vận tốc khác nhau trên từng kênh và tạo đối chứng cùng chuẩn dịch chuyển. SENS_SIDE đạt NMSE 0,4881 và MR-STFT 0,7477, so với GLOBAL50 là 0,4856 và 0,7516. Hai thước đo chưa cùng chọn một cách.

### T2A · khóa mức và khôi phục lần chạy

Giữ kết quả hiệu chuẩn, thử ngân sách can thiệp và cách áp dụng theo thời gian. Lượt đầu chỉ có 320 hàng validation. Bản recovery xác nhận FULL_COMPLETE với 72 × 16 = 1.152 hàng. Bảng dưới chỉ dùng bản hoàn tất.

| Phương án khóa | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| GLOBAL50 / GLOBAL_BEST_LOCKED | 0,4856 / 0,4583 | 0,7516 / 0,7135 |
| SENS_RMS_LOCKED | 0,4360 | 0,6632 |
| SENS_SIDE_LOCKED | 0,4342 | 0,6493 |
| TASK_ADAPTIVE | 0,4292 | 0,6806 |
| VAE_RECON / COPY | 0,4270 / 0,3089 | 0,5969 / 0,4454 |

> **Lưu ý:** Điều chỉnh theo độ nhạy giúp so với một số cấu hình Flow. Chưa vượt hai đối chứng cơ bản ở cả hai cột. TASK_ADAPTIVE còn tận dụng loại tác vụ.


**Hồ sơ nguồn:** D023T1A_FULL_Reports.zip; D023T1B_FULL_Reports.zip; D023T2A_FULL_Reports.zip; D023T2A_RECOVERY_V2_FULL_Reports.zip.

## D023L — D023LA, LC và LC1 · Học chọn và học khử vang

> Nhánh LA học dự đoán lợi ích của từng hành động. Nhánh LC đi sâu vào một lỗi khó, nơi việc giữ nhạc cụ quan trọng không kém việc giảm vang.

### LA · học lợi ích thay vì chỉ đoán nhãn

Tạo các bản ứng viên trên 240 ca train và hiệu chuẩn. Khi sinh dự đoán cho một nhóm bài, huấn luyện bộ định tuyến bằng những nhóm bài còn lại để tránh tự chấm dữ liệu mình đã học. Từ đặc trưng x và đầu ra ứng viên, dự đoán lợi ích cùng rủi ro, trừ chi phí rủi ro rồi mới chọn. So ExtraTrees và cây tăng cường theo histogram (HGB), trong đó các cây sau cố sửa lỗi của các cây trước.

| 216 cửa sổ validation | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| AUTO_ROUTE | 5,1799 | 0,8231 |
| A_CLASS_GATE | 0,1849 | 0,3041 |
| L_ET / L_HGB được chọn | 1,0140 / 0,1850 | 0,3472 / 0,3002 |
| POOL_ORACLE có GT để chọn | 0,1433 | 0,2629 |

L_HGB tránh được nhiều lỗi cực đoan. Nó gần ngang cổng lớp về NMSE và nhỉnh hơn về phổ. POOL_ORACLE là giả định biết đáp án từng ca, chỉ dùng để tính còn bao nhiêu cơ hội cải thiện.

### LC → LC1 · mạng khử vang

LC thử ba U-Net nhỏ, khoảng 119 nghìn trọng số mỗi mạng, 600 bước, đoạn 4 giây. U-Net nén đặc trưng để nhìn rộng rồi khôi phục độ phân giải, có đường nối giữ chi tiết cục bộ. Thử sửa độ lớn, phổ phức và dự đoán phần dư. Trên 126 cửa sổ, NMSE lần lượt 0,3235, 0,3213 và 0,3030. COPY 0,3258, D_BLEND15 0,3163.

LC1 dùng STFT phức stereo, thêm tiêu chí dao động năng lượng, đuôi muộn và Side, có khoảng 15% ca giữ nguyên trong giao thức học. So CONTROL, MOD, FULL và LONG cùng ngân sách. LONG được chọn, NMSE 0,3027, MR-STFT 0,4043 so với COPY 0,3258 và 0,4015. Trên 4 hàng toàn bài mỗi phương pháp, NMSE 0,4478 so với 0,4707.

> **Lưu ý:** Sai số dạng sóng giảm nhưng phổ chưa đồng thuận. Các ca ở đây chủ yếu vang mô phỏng. D025 cần kiểm tra thêm đáp ứng phòng đo thật và mức ảnh hưởng lên tiếng hát kéo dài.


**Hồ sơ nguồn:** D023LA_FULL_Reports.zip; D023LC_FULL_Reports.zip; D023LC1_FULL_Reports.zip.

## D024 — D024M · Phục hồi xong nên master thế nào?

> Phục hồi muốn bỏ điều đã làm hỏng bản thu. Mastering còn muốn bản nghe đạt mức phát, màu âm, độ động và cân bằng stereo mong muốn. Hai đích có thể kéo cùng một bản nhạc theo hai hướng.

### Giữ nguyên nguồn để so từng thành phần

Trên 72 ca validation, dùng cùng đầu ra DSP rồi thêm từng công đoạn. **LOUDNESS_ONLY** chỉ đưa mức về gần đích. **FIXED_MASTER** có đường EQ cố định. **ADAPTIVE_EQ** đổi mức dưới 250 Hz và trên 4 kHz theo năng lượng đo được. **ADAPTIVE_DYN** dựa trên bao khoảng 50 ms để điều chỉnh phần quá lớn. Bản đầy đủ thêm điều chỉnh Side, mức và đỉnh.

**GUARDED_MASTER** so bản đề xuất với chính nguồn đã phục hồi. Nếu thay đổi quá lớn ở đỉnh/RMS, Side, vùng tần số hoặc đường bao, thử giảm một nửa mức trộn nhiều lần. **PROMPT_MASTER** cho phép ý định ấm, sáng hoặc ít thay đổi. Mức −14 LUFS và trần −1 dBTP là đích kỹ thuật được đặt trước cho thí nghiệm.

| Cùng nguồn DSP | NMSE với GT ↓ | Lệch đích phát ↓ LU | Lệch GT ↓ LU |
| --- | --- | --- | --- |
| DSP | 0,21554 | 5,64 | 3,22 |
| LOUDNESS_ONLY | 0,26918 | 3,33 | 4,28 |
| FIXED_MASTER | 0,26953 | 3,33 | 4,27 |
| ADAPTIVE_DYN | 0,21945 | 5,43 | 3,51 |
| ADAPTIVE_FULL | 0,27141 | 3,34 | 4,31 |
| GUARDED_MASTER | 0,23131 | 4,38 | 3,79 |
| PROMPT_MASTER | 0,22915 | 4,39 | 3,76 |

### Kiểm tra cả 90 giây

Tách riêng 108 hàng toàn bài, tức 12 ca × 9 đầu ra, khỏi 972 hàng cửa sổ. DSP cho NMSE 0,17189. DSP_MASTER 0,21483, DSP_NOMINAL_MASTER 0,24359 và DSP_INDEPENDENT_MASTER 0,26256. Tự xử lý từng đoạn có thể làm mức âm giữa các đoạn kém đồng nhất. Chỉ số này chưa tự chứng minh có tiếng nhảy ở biên.

> **Lưu ý:** Đóng góp thực tế là tách mức đích phát khỏi độ trung thực. Sang D025, cần cả GT gốc và GT đã master theo cùng quy tắc để người nghe biết mình đang so điều gì.


**Hồ sơ nguồn:** D024M_FULL_Reports.zip.

## D025 — D025 · Từ từng chuyên gia đến hệ thống đầy đủ

> Đến D025, câu hỏi chính là có thể tận dụng lợi thế của mỗi phép sửa mà vẫn bảo toàn bài nhạc khi không biết trước loại hỏng hay không. Các chữ sau D025 chỉ những phép thử khác nhau, không phải phiên bản nào ra sau cũng thắng phiên bản trước.

### Bản đồ các nhánh có thể tra cứu

| Nhánh | Câu hỏi chính | Tình trạng hồ sơ |
| --- | --- | --- |
| CL1, R1 | Sửa đỉnh bị cắt và đuôi vang ra sao? | Có kết quả và cấu hình khóa |
| T1, T2 | Học lúc dừng và hướng cập nhật Flow? | Có kết quả |
| EQ1, M1 | Học cách cân phổ và nút mastering? | Có kết quả |
| A1, B1 | Tạo nhiều bản rồi dự đoán bản hữu ích? | Có ngân hàng và báo cáo chọn |
| A2, A2L, B2L, A2P | Mở rộng tập ứng viên và kiểm tra đầu vào? | Có thiết kế, thiếu báo cáo cuối đã xác minh |
| A19, K19 | Đo đủ 19 cột và kiểm tra lại WRP? | Có báo cáo đầy đủ theo kế hoạch |
| C0 | Bản ghép 90 giây và mastering giữ được gì? | Có báo cáo 74 ca |
| B19 | Học chọn từ A19 và K19 có giúp hơn DSP? | Có báo cáo CPU |
| B20, C1 mới | Phối WRP có ích và giữ được qua 90 giây? | Có notebook, chưa có kết quả GPU xác minh |

### Dữ liệu giữ vai trò gì?

**Restoration64** cung cấp nhạc và kế hoạch phân nhóm. **ResearchBank** giữ dữ liệu trung gian, mã ca, mô hình và thông tin phiên bản để cùng một lỗi đi qua nhiều phương pháp. **Checkpoints_2** chứa trọng số và cấu hình khóa của CL1, R1. Các biến thể KVAE dùng thêm adapter lịch sử D013C2. Dữ liệu AIR bổ sung đáp ứng xung phòng đo thực.

### Hiểu ba loại đầu ra

Một **expert** biết làm riêng một việc. Một **hybrid cố định** kết hợp các phần sửa theo công thức định sẵn. Một **router** dự đoán nên chạy hoặc chọn phương án nào. Cả ba giúp đo giới hạn hiện có. Mục tiêu nghiên cứu dài hạn vẫn là một mô hình chung có thể tự điều chỉnh liên tục theo tín hiệu.

> **Lưu ý:** Tránh đồng nhất các mã có tên gần giống. B1 là bộ chọn cũ, B19 là bộ chọn theo bộ chỉ số mới. C0 là mốc 90 giây đã đo. C1 có nhiều thiết kế theo thời kỳ, cần đọc kèm tên gói phát hành.


**Hồ sơ nguồn:** D025CL1_FULL_Reports.zip; D025R1_FULL_Reports.zip; D025A1_FULL_CandidateBank(2).zip; D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025C0_FULL_Reports.zip; D025B19_FULL_Reports.zip.

## D025CL — D025CL1 · Dựng lại đỉnh bị cắt

> Khi biên độ vượt ngưỡng thu, nhiều mẫu liên tiếp bị ép bằng nhau thành một đoạn phẳng. Có thể ước lượng lại phần mất mà giữ nguyên các mẫu còn lành không?

### Tìm vùng hỏng từ đầu vào

Tìm mức đỉnh tuyệt đối của hai kênh. Đánh dấu các mẫu sát mức đó và có ít nhất một mẫu kề gần bằng nó. Mặt nạ này chỉ dựa vào x. Khi phục hồi, ép mẫu ngoài mặt nạ trở về x. Ở đỉnh dương chỉ cho phép đi ra ngoài theo hướng dương, tương tự với đỉnh âm. Nếu bộ phát hiện bỏ sót vùng hỏng, mạng không sửa được vùng ấy.

### Bốn cách ước lượng

**LINEAR** nối thẳng hai biên còn nguyên. **HERMITE** dùng cả giá trị và độ dốc hai phía để vẽ một đường cong bậc ba. **SPECTRAL_PROJECTED** lặp giảm thành phần phổ nhỏ rồi ép lại điều kiện giữ mẫu lành. **MASKED_TCN** dùng mạng tích chập theo thời gian nhận hai kênh âm thanh và hai mặt nạ.

TCN có các lớp nhìn mẫu cách nhau 1, 2, 4 và tăng đến 512 mẫu, nhờ đó nhận cả chi tiết gần và xu hướng xa hơn. Đầu ra dự đoán lượng biên độ thiếu trong vùng bị đánh dấu. Mạng học 1.200 bước trên nguồn fit. So các ứng viên trên 40 ca hiệu chuẩn, sau đó khóa **MASKED_TCN với α = 1,0**.

### Kết quả thật của CL1

108 ca clipping và 18 ca sạch trên validation. Cột giữa chỉ tính vùng có đỉnh bị cắt khi chỉ số xác định. Hai cột còn lại lấy trung bình trên toàn bộ ca.

| Phương pháp | NMSE toàn tín hiệu ↓ | NMSE vùng cắt ↓ | MR-STFT ↓ |
| --- | --- | --- | --- |
| COPY / LINEAR | 0,03887 | 0,08288 | 0,15688 |
| HERMITE | 0,01631 | 0,03701 | 0,09722 |
| MASKED_TCN đã khóa | 0,01398 | 0,03133 | 0,10375 |
| SPECTRAL_PROJECTED | 0,03779 | 0,07962 | 0,15306 |

> **Lưu ý:** TCN giảm khoảng 62% NMSE vùng hỏng so với COPY. Hermite có MR-STFT thấp hơn TCN. Hiệu quả chuyên biệt này chưa đảm bảo một hệ phối nhiều nhánh sẽ luôn giữ được lợi thế.


**Hồ sơ nguồn:** D025CL1_FULL_Reports.zip.

## D025R — D025R1 · Giảm vang mà vẫn giữ tiếng đàn

> Nốt violin có thể ngân tự nhiên. Vang phòng cũng làm âm kéo dài. Nếu coi mọi phần kéo dài là tiếng vang, thuật toán có thể làm violin nhỏ đi hoặc bị cụt.

### Thiết kế

Dùng 36 ca mỗi loại phòng nhỏ, lớn và hỗn hợp, thêm 18 ca sạch. Huấn luyện mạng chuyên gia 1.200 bước. Khóa ứng viên và hệ số sau 40 ca hiệu chuẩn. Các ca validation ở R1 là bộ chuyên biệt của nhánh này, tách khỏi đánh giá AIR ở A19/K19.

**WPE_SHORT** dùng 5 khung quá khứ, trễ 3 khung. **WPE_LONG** dùng 10 khung, trễ 5 khung. Cả hai ước lượng lại hai lần. Trong mỗi dải, thuật toán ước lượng âm hiện tại từ phần trước, giảm trọng số của khung mang năng lượng mạnh rồi trừ phần dự đoán là vang muộn.

**TAIL_NET** nhận phổ phức, biên độ của đoạn trước và phần trễ để dự đoán phần đuôi cần sửa. Bản phối giữ một phần tín hiệu gốc. Cấu hình khóa của R1 là **WPE_LONG, α = 0,25**. Trong gói tích hợp, đó là ROOM_LOCKED. Tên WPE_BLEND25 riêng trong bảng R1 dùng nhánh ngắn, không đồng nhất với bản đã khóa.

`ROOM_LOCKED = 0,75 × x + 0,25 × WPE_LONG(x)`

| Trên 126 ca | NMSE ↓ | Lỗi đuôi Mid ↓ | MR-STFT ↓ |
| --- | --- | --- | --- |
| COPY | 0,32582 | 0,12949 | 0,40153 |
| WPE_LONG toàn lực | 0,53490 | 0,21717 | 0,67097 |
| WPE_BLEND25 | 0,30782 | 0,06805 | 0,43390 |
| TAIL_NET | 0,30610 | 0,09423 | 0,41188 |
| SELECTED của R1 | 0,30224 | 0,06690 | 0,42843 |

### Kết quả và giới hạn

Lỗi đuôi Mid giảm gần một nửa, đồng thời MR-STFT cao hơn COPY. Lỗi dao động Mid cũng tăng nhẹ từ 0,24845 lên 0,25307. Một chỉ số về đuôi âm tốt không bảo đảm bảo toàn chất giọng hoặc nhạc cụ.

> **Lưu ý:** Cần nghe riêng đuôi nốt, âm trực tiếp và không gian. Ghi nhận violin nhỏ ở song 054 là lý do đặt phép thử này, chưa đủ bằng chứng để quy lỗi cho R1.


**Hồ sơ nguồn:** D025R1_FULL_Reports.zip; D023LC1_FULL_Reports.zip.

## D025T — D025T1–T2 · Học lúc dừng và mức sửa

> Ở D023T, đi đủ 10 bước không luôn tốt nhất. Có thể dự đoán trước số bước hoặc học cách sửa vận tốc để tránh đi quá xa không?

### T1 · chọn trước hoặc ra quyết định trong lúc chạy

T1 học từ 180 ca, hiệu chuẩn trên 60 và chấm 72 ca validation với câu lệnh chung. **PRESTOP** đọc đặc trưng âm thanh và latent đầu rồi dùng bộ cây dự đoán hành động. Hành động −1 trả x, còn 0 đi qua VAE. **DYNAMIC** nhìn thêm trạng thái trung gian và dự đoán việc tiếp tục có đem lại lợi ích. Những bước được quan sát gồm 0, 2, 4, 5, 8 và 10.

| Phương án T1 | NMSE ↓ | MR-STFT ↓ | Lỗi đích cũ ↓ |
| --- | --- | --- | --- |
| COPY | 0,30890 | 0,44543 | 0,13163 |
| Bước 0 / bước 2 | 0,42703 / 0,41203 | 0,59688 / 0,62442 | 0,13487 / 0,12963 |
| E0_GENERIC đủ 10 | 0,88149 | 0,96108 | 0,12171 |
| LEARNED_DYNAMIC | 0,38655 | 0,55848 | 0,13011 |
| LEARNED_PRESTOP | 0,28766 | 0,42231 | 0,12911 |

PRESTOP trả x ở **68/72 ca**, chọn bước 5 ở 3 ca và bước 8 ở 1 ca. Bảng chấm thực tế vẫn dựng đủ quỹ đạo 10 bước để đối chiếu. Chưa thể báo đã tiết kiệm thời gian tương ứng. Phương án phụ thuộc vào giữ nguyên đầu vào nên chỉ dùng chẩn đoán.

### T2 · chỉnh vận tốc trong từng bước

Một mạng nhỏ nhận trạng thái, vận tốc đã chuẩn hóa và thời gian. Mạng tạo thành phần nhân vào vận tốc và một phần cộng, giới hạn độ dài phần thay đổi tối đa 35% độ dài vận tốc. Từ 60 ca fit và 10 ca hiệu chuẩn, so hai mạng học 600 bước, một mạng đánh trọng số đều và một ưu tiên kênh mà decoder nhạy. Đánh giá bằng cách chạy lại toàn bộ quỹ đạo.

T2 khóa UNIFORM ở cường độ 1,0. NMSE 0,83478 so với E0_GENERIC 0,88149, GLOBAL50_GENERIC 0,55591, đối chứng MATCHED_GLOBAL 0,62142. Việc học theo mục tiêu cục bộ chưa tạo quỹ đạo tốt bằng giảm vận tốc đơn giản.

> **Lưu ý:** GLOBAL50 ở đây theo prompt chung. Số 0,4856 ở D023T dùng điều kiện khác. Không gộp chúng thành hai lần đo lặp của cùng một cấu hình.


**Hồ sơ nguồn:** D025T1_FULL_Reports.zip; D025T2_FULL_Reports.zip.

## D025EQ — D025EQ1 và M1 · Học cách vặn các tham số

> Thay vì sinh lại toàn bộ dạng sóng, mạng có thể dự đoán một số tham số dễ hiểu. DSP áp các tham số đó lên bản gốc, giúp kiểm tra cụ thể mạng đã thay đổi điều gì.

### EQ1 · cân bằng phổ

Chia phổ thành 16 hoặc 32 dải. Mạng nhận mức dB theo dải và trả gain qua hàm tanh, giới hạn ±12 dB trước khi nhân hệ số. Ở dải gần như không có tín hiệu, giảm mức tăng được phép. Bản TF32 còn thay mức theo thời gian, làm trơn qua 9 khung rồi đưa phổ về dạng sóng. Mỗi mạng học 600 bước, dùng 330 đoạn fit và 110 đoạn hiệu chuẩn. Validation gồm 180 ca EQ và 18 ca sạch.

| Phương pháp EQ1 | NMSE ↓ | MR-STFT ↓ | Lỗi đích cũ ↓ |
| --- | --- | --- | --- |
| COPY | 0,19254 | 0,32306 | 0,13354 |
| EQ16 | 0,16616 | 0,31710 | 0,09235 |
| EQ32 | 0,14531 | 0,29770 | 0,07867 |
| EQ_TF32 | 0,16142 | 0,32231 | 0,08669 |
| Đã khóa, EQ16 × 0,5 | 0,17361 | 0,31126 | 0,11353 |
| E0_GENERIC | 0,87587 | 0,90633 | 0,05760 |

EQ32 có NMSE tốt trong bảng validation. Quyết định trước khi mở bảng là EQ16 ở nửa cường độ. Không được đổi nhãn “đã khóa” sang EQ32 sau khi thấy kết quả. E0 chịu sai số sóng lớn nhưng có thể đưa thuộc tính phổ về gần đích.

### M1 · bộ điều khiển mastering

Mạng học 600 bước với 210 ca fit và 70 ca hiệu chuẩn để dự đoán bảy điều khiển. Chúng gồm mức chung, độ thay đổi theo bao chậm, cạnh âm nhanh, mức Side, EQ thấp, trung và cao. Tính lỗi dạng sóng, đường bao, phổ và Side để dạy mạng tìm các tham số. Phần phát hành thử riêng ba đích −14, −16 và −18 LUFS.

Trên 72 ca, LEARNED_ALL có NMSE 0,25868, LEVEL_DYN 0,27926 và SPECTRAL_SPATIAL 0,28382. Nhưng hiệu chuẩn đã chọn **strength = 0**, nên LEARNED_MASTER_LOCKED trùng COPY ở 0,30890.

> **Lưu ý:** Kết quả khám phá gợi ý còn tiềm năng. Cấu hình khóa cho thấy cách hiệu chuẩn chưa chọn được mức sửa hữu ích một cách đáng tin. Đây là hai kết luận cùng đúng.


**Hồ sơ nguồn:** D025EQ1_FULL_Reports.zip; D025M1_FULL_Reports.zip.

## D025A — D025A1, B1 và A2 · Ngân hàng phương án

> Liệu một thuật toán có thể học từ đặc trưng đầu vào để đoán khi nào nên áp dụng một chuyên gia, trước khi có GT?

### A1 · tạo các bản ứng viên có thể đối chiếu

A1 hoàn tất 438 ca, gồm 180 fit, 60 hiệu chuẩn và 198 validation. Có 16.622 hàng chỉ số. Một số đối chứng biết nhãn chỉ xuất hiện ở tập con. Không nên chia tổng số hàng cho 438 rồi coi đó là số phương pháp cố định. Mỗi ca có cache_id để bảo đảm các phương pháp cùng gặp một bản hỏng.

**PARALLEL** ở ngân hàng này cộng nửa thay đổi của chuyên gia clipping và nửa thay đổi chuyên gia phòng vào x. **SEQUENTIAL** áp nhánh phòng lên kết quả sửa clipping rồi lấy 25% thay đổi thứ hai. **FREQ_SELECTIVE** chuyển một phần đường bao phổ của bản phòng sang bản sửa clipping. **RESIDUAL25** lấy 25% chênh giữa GLOBAL50 và x. Tiền tố SAFE nghĩa là có kiểm tra mức sửa.

### B1 · học dự đoán lợi ích và rủi ro

So hồi quy ridge với ExtraTrees. Hiệu chuẩn chọn ridge, hệ số phạt 0,05 và ngưỡng 0,005. Trên 198 ca, hệ chọn COPY 101 lần, SAFE_HERMITE 61 lần, SAFE_DSP_ADAPTIVE 16 lần, các cách còn lại 20 lần.

| B1, validation | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,31967 | 0,41750 |
| LEARNED_SAFE | 0,31657 | 0,42302 |
| POOL_ORACLE có GT | 0,27849 | 0,41115 |

Khoảng cải thiện NMSE lưu trong báo cáo B1 từ −0,00744 đến +0,01512, vẫn chứa 0. Tỉ lệ can thiệp chỉ khoảng 49%. Đây chưa phải hệ thống đáp ứng mục tiêu tránh lấy COPY làm dự đoán.

### A2, B2 và các bản L, P

Mở rộng ngân hàng với 35 ứng viên mới, B2L dự kiến 36 lượt thử và phát lại 438 ca. Log A2L cho thấy bộ nạp xét bốn nguồn A1 mà không chấp nhận nguồn nào, có vấn đề về cách suy ra phân vùng. A2P đề xuất chuẩn bị chung rồi chia ba GPU. Có notebook và kiểm tra đầu vào, chưa thấy báo cáo FULL cuối cùng để xếp hạng.

> **Lưu ý:** Lỗi tải dữ liệu không phải là thất bại âm học. Cần khóa phân nhóm theo đúng A1. Kết quả M2, EQ2 mang mã D026 nên không nhập vào D025.


**Hồ sơ nguồn:** D025A1_FULL_CandidateBank(2).zip; D025B1_FULL_Router.zip; SonicMaster_D025A2_StrongCandidateBank.ipynb.

## D025H — D025 hiện tại · Bên trong DSP và Hybrid

> Để hiểu vì sao Hyb_Spe và Hyb_Mas có thể nghe khá giống nhau, hãy lần theo đúng từng phép cộng trong bản triển khai mới. Ký hiệu x là đoạn 10 giây đang cần trả ra.

### 1. Tạo hai bản hướng dẫn

E0_GENERIC dùng một câu lệnh chung, không kèm tên lỗi. G là **GLOBAL50_GENERIC**, dùng cùng loại prompt nhưng giảm vận tốc Flow một nửa ở mỗi bước. G cung cấp gợi ý về màu âm và mức. Không có giả định G là bản sạch.

### 2. Tạo DSP_ADAPTIVE, ký hiệu D

Cân RMS bản G về gần x để so màu âm. Đo và làm trơn năng lượng mỗi tần số qua hai kênh và các khung. Đổi tỉ lệ sang dB, chặn trong ±4 dB, dùng 35% mức đó để chỉnh phổ x. Mức chỉnh riêng ở mỗi dải do đó tối đa khoảng ±1,4 dB trước gain chung. Giữ pha của x, dùng chung đường EQ cho hai kênh.

Sau đó nhân thêm tỉ lệ RMS gốc của G so với x, chặn trong ±3 dB. Áp SAFE. Như vậy **DSP_ADAPTIVE đã nhận gợi ý từ mô hình**. Muốn đo hiệu quả DSP thuần biết nhãn, xem DSP_TASK_KNOWN_EXT trên cùng ca và ghi rõ lợi thế thông tin.

### 3. Tạo các Hybrid khác nhau

Gọi C là đầu ra CLIP_LOCKED, R là ROOM_LOCKED và W là WRP_ADAPT. Cả C, R và W đều là tín hiệu hoàn chỉnh. Phải trừ x để lấy riêng điều chúng thay đổi.

`HYBRID_FIXED · H = SAFE(x, D + 0,25 × (G − x))`

`HYBRID_SPECIALISTS · S = SAFE(x, H + 0,25 × (C − x) + 0,25 × (R − x))`

`HYBRID_WRP_BLIND25 · U = SAFE(x, D + 0,25 × (W − x))`

### 4. SAFE làm gì?

Lấy phần sửa y − x. Thu nhỏ nếu RMS phần sửa vượt 65% RMS của x. Kiểm tra chênh mức không quá 6 dB và đỉnh không vượt ngưỡng cho phép. Nếu vi phạm, giảm một nửa mức sửa rồi thử lại, tối đa 16 lần. Với đầu vào gần im lặng hoặc vẫn không đạt điều kiện, mã có thể trả x.

> **Lưu ý:** Chữ BLIND trong tên mô tả nhánh không được cấp nhãn thật. Bản nghe của bạn hiện tên phương pháp. SAFE có thể giữ nguyên x dù COPY đã bị loại khỏi danh sách ứng viên để học chọn.


**Hồ sơ nguồn:** D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025C0_FULL_Reports.zip.

## D025HX — Vì sao Hybrid_Spe đôi khi nghe như Hybrid?

> Ví dụ sau chỉ dùng một mẫu âm thanh để giải thích các hệ số. Các số được đặt để dễ tính, không lấy từ song 040 hay 054. Tạm giả sử SAFE không phải giảm mức.

### Ví dụ từng bước

Giả sử x = 0,40. Sau chuyển màu âm có D = 0,42, và bản hướng dẫn G = 0,36. Không thấy cắt đỉnh nên C = x. WPE_LONG cho 0,32. R1 đã khóa mức 25%, vì vậy R = 0,40 + 0,25 × (0,32 − 0,40) = 0,38.

| Bản nghe | Cách thay số | Kết quả mẫu |
| --- | --- | --- |
| Hybrid Fixed | 0,42 + 0,25 × (0,36 − 0,40) | 0,410 |
| Hyb_Spe | 0,410 + 0 + 0,25 × (0,38 − 0,40) | 0,405 |
| Hybrid WRP nếu W = 0,44 | 0,42 + 0,25 × (0,44 − 0,40) | 0,430 |

### Hai lớp hệ số có ý nghĩa gì?

Khi CL1 không phát hiện đỉnh phẳng, C − x bằng 0. Phần phòng R1 đã trộn 25% thay đổi của WPE_LONG. Khi Hybrid_Spe lấy thêm 25% của phần đó, hệ số hiệu dụng còn **0,25 × 0,25 = 0,0625**, tức 6,25% thay đổi của WPE_LONG trước các giới hạn khác. Đây là một lý do hợp lý khiến hai bản nghe tương tự.

Nếu có clipping, CL1 khóa α = 1. Khi đưa vào Hybrid_Spe, phần sửa chuyên gia vào ở mức 25% tại những mẫu được phát hiện. Điều này khác việc nghe riêng kết quả SELECTED của CL1. Còn bản WRP đi từ D và phần dư W, không cần đi qua H hay S trong công thức K19.

### Âm lượng sau mastering

Một bản Fixed_30 có thể nhỏ khi mức x vốn nhỏ hoặc khi hệ thống thận trọng. Bản Hyb_Mas là kết quả của H qua bước chỉnh mức toàn bài và giới hạn đỉnh. Nếu nghe bản này hay hơn, cần đặt cạnh COPY_MASTER_FIXED để kiểm tra riêng lợi ích phục hồi trước mastering.

> **Lưu ý:** Cùng cao độ và cùng LUFS không đảm bảo cảm nhận giống nhau. Một thay đổi ngắn ở đầu tiếng trống hay đuôi chữ vẫn có thể dễ nghe dù mức trung bình cả bài gần bằng nhau.


**Hồ sơ nguồn:** D025CL1_FULL_Reports.zip; D025R1_FULL_Reports.zip; D025C0_FULL_Reports.zip; D025K19_FULL_Reports.zip.

## D025A19 — A19 · Lập bảng 19 chỉ số cho mỗi loại hỏng

> Bảng chỉ ghi “điểm giảm đục” không cho biết thuật toán có làm hỏng lực trống hoặc stereo hay không. A19 giữ toàn bộ 19 sai số cho từng bản đầu ra, dù bản chỉ bị một loại lỗi.

### Đơn vị thí nghiệm

Một ca gồm bài, vị trí, lỗi, mức, seed và nguồn tạo tín hiệu. Dùng ngữ cảnh 30 giây, chấm 10 giây ở giữa. Một hàng kết quả ứng với một ca và một phương pháp. Mỗi hàng có **19 sai số thuộc tính**, kèm các chỉ số như NMSE, MR-STFT và Mel-SSIM. Tên lỗi của hàng và tên cột đo là hai chiều độc lập.

| Phân vùng | Bài | Ca | Vai trò |
| --- | --- | --- | --- |
| Fit | 30 | 450 | Học tham số của bộ chọn |
| Calibration | 10 | 150 | Chọn cấu hình và ngưỡng |
| Validation | 12 | 462 | So sánh phát triển |
| Tổng đã chạy | 52 | 1.062 | Không bao gồm 12 bài dành riêng |

### Bằng chứng về độ phủ

A19 có 32 phương pháp hoặc đối chứng đủ 1.062 ca, thêm 4 mốc biết nhãn có sẵn trên 270 ca validation. Tổng 32 × 1.062 + 4 × 270 = **35.064 hàng**. Các mốc chỉ có 270 ca cần so trên giao cùng 270 ca. Không so trung bình HYBRID_LOCKED_KNOWN 270 ca với phương pháp khác lấy đủ 462.

### Phòng thật và vấn đề định danh

Gói AIR trong quá trình chạy từng chỉ hiển thị 218 thành viên mà không có WAV. Đường đọc về sau tìm bản đo trong dữ liệu MATLAB, trích đáp ứng xung và kiểm tra tần số lấy mẫu. Tích chập bản sạch với đáp ứng đo tạo tình huống có đặc trưng căn phòng đó. Đây vẫn là tín hiệu được dựng từ nhạc và đáp ứng phòng, chưa phải bản thu toàn bộ ban nhạc trong phòng thật.

### Kết quả mẫu trên 462 ca validation A19

NMSE của COPY là 0,32287, E0_GENERIC 0,82242, DSP_ADAPTIVE 0,35662, HYBRID_FIXED_BLIND 0,41920, PARALLEL 0,31677. Cần kiểm tra cả cột lỗi đích và tác dụng ngoài mục tiêu trước khi xếp hạng.

> **Lưu ý:** Cờ FULL_19_COVERAGE xác nhận độ phủ theo giao thức dự án. Cờ official_parity và independent_test đều là false. Chưa thể gọi đây là tái lập chính xác bảng của bài báo hoặc test cuối.


**Hồ sơ nguồn:** D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip.

## P19A — 19 chỉ số · Mười cách quan sát màu âm

> Đầu vào muddiness có thể vừa đục vừa thiếu tiếng sáng. Sau khi sửa, ta tính lại tất cả cột. Mỗi cột hỏi đầu ra còn cách bản sạch bao xa về một đặc trưng cụ thể.

### Cách tính tám cột theo vùng tần số

Đổi hai kênh sang miền tần số bằng FFT. Lấy bình phương độ lớn, trung bình hai kênh rồi cộng trong dải quan tâm. Chia cho tổng năng lượng để ra tỉ trọng. So chênh tuyệt đối giữa tỉ trọng của y và g. Cả dải có thể chứa nhiều nhạc cụ cùng lúc.

| Số và cột | Vùng đo | Cách hiểu gần gũi |
| --- | --- | --- |
| 01 · clarity | 4.000–22.050 Hz | Phần trên cao góp vào độ rõ |
| 02 · boominess | 20–150 Hz | Lượng trầm sâu và tiếng ù |
| 03 · airiness | 10.000–22.050 Hz | Phần rất cao tạo cảm giác thoáng |
| 04 · brightness | 6.000–22.050 Hz | Lượng sáng ở phần cao |
| 05 · darkness | 6.000–22.050 Hz | Cùng phép đo cho tình huống tối |
| 06 · muddiness | 200–500 Hz | Phần trầm trung dễ che giọng |
| 07 · warmth | 20–400 Hz | Dải góp phần tạo độ ấm và đầy |
| 08 · vocals | 350–3.500 Hz | Dải có nhiều thông tin lời hát |

### Hai cột về cân bằng nhiều dải

**09 · microphone** và **10 · xband** chia phổ thành 9 khoảng, với biên 20, 60, 250, 500, 2.000, 4.000, 6.000, 10.000, 16.000 và 20.000 Hz. Chuẩn hóa chín năng lượng thành một véc-tơ. Tính một trừ độ tương đồng cosine với véc-tơ của GT. Hai đường phân bố có hình dạng càng gần, lỗi càng nhỏ.

### Ví dụ bằng số

Giả sử GT có 18% năng lượng ở 200–500 Hz, đầu vào 30%, đầu ra 23%. Sai số muddiness giảm từ 0,12 còn 0,05, nghĩa là giảm khoảng 58,3% so với sai số cũ. Ta vẫn chưa biết chữ hát có rõ hơn hay không, vì guitar, piano và giọng đều có thể nằm trong cùng dải.

> **Lưu ý:** Hai cột brightness và darkness có giá trị bằng nhau trên cùng đầu ra. Hai loại lỗi tạo ra hai tập đầu vào khác nhau nên trung bình theo từng hàng lỗi vẫn có thể khác.


**Hồ sơ nguồn:** D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip.

## P19B — 19 chỉ số · Phòng, độ động, mức và stereo

> Các cột này đo đặc trưng gần với hiện tượng nghe được. Chúng có điểm mù. Ví dụ một bản đạt đúng lượng âm trầm nhưng tiếng kick có thể đến trễ hoặc bị mất cạnh.

### 11–14 · small_room, big_room, mixed_room, real_rir

Bốn cột dùng cùng phép đo dao động năng lượng. Gộp kênh về mono, chia STFT cửa sổ 1.024 mẫu, bước 512. Từ độ lớn mỗi dải, trừ trung bình theo thời gian rồi phân tích xem nó dao động nhanh chậm ra sao. Giữ 20 ô đầu của phổ dao động, ghép thành véc-tơ và chuẩn hóa. Lỗi là khoảng cách Euclid giữa hai véc-tơ đầu ra và GT.

Phòng vang thường làm năng lượng kéo dài giữa các nốt. Chỉ số có thể nhạy với thay đổi ấy nhưng cũng bị ảnh hưởng bởi nhịp trống hoặc nốt ngân thật. Nó không trả trực tiếp thời gian vang theo giây hay khoảng cách tới micro.

### 15–19 · những gì còn lại

| Cột | Đặc trưng được so bằng sai số tuyệt đối | Điều có thể bỏ sót |
| --- | --- | --- |
| 15 · compression | Độ lệch chuẩn RMS theo khung mono 2.048 mẫu, bước 1.024 | Chỗ nào bị nén và nhả quá nhanh |
| 16 · punch | Trung bình độ mạnh lúc bắt đầu nốt theo librosa | Một cú trống riêng ở cuối bài |
| 17 · clipping | Độ phẳng phổ trung bình, FFT 2.048, bước 512 | Đúng hay sai từng mẫu ở đỉnh bị cắt |
| 18 · volume | RMS toàn tín hiệu hai kênh | Cảm giác to nhỏ theo phổ và LUFS |
| 19 · destereo | RMS của Side chia RMS của Mid | Vị trí thật của nhạc cụ và sai pha |

### Vì sao 19 cột nhưng chỉ 14 phép đo phân biệt?

Hai cột sáng/tối trùng nhau, hai cột microphone/xband trùng nhau, bốn cột phòng trùng nhau trên cùng tín hiệu. Vậy 19 − 1 − 1 − 3 = 14. Giữ đủ cột để tra theo tên lỗi. Khi tính điểm gộp, cần tránh vô tình cho phòng trọng số gấp bốn chỉ vì có bốn tên.

> **Lưu ý:** Tất cả cột p19 là sai số, càng thấp càng gần GT. Với clipping nên xem thêm NMSE vùng cắt của CL1. Với giọng và trống cần nghe cùng vị trí và kiểm tra phổ theo thời gian.


**Hồ sơ nguồn:** D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025C0_FULL_Reports.zip.

## D025K — K19 · WRP còn hữu ích trong Hybrid không?

> K19 đưa các codec và adapter cũ trở lại trong cùng giao thức 19 chỉ số. Câu hỏi mới là dùng WRP để bổ sung cho DSP có tốt hơn lấy phần thay đổi của Flow trực tiếp không?

### Đường tạo tín hiệu

Lấy những cửa sổ 4 giây, chạy Oobleck, KVAE và adapter R3 trên các vị trí tương ứng. Ghép chồng có chuẩn hóa. Tính phần dư R3 trừ KVAE gốc trên cùng đoạn, rồi tạo WRP_FREQ, WRP_ADAPT và WRP_KVAE_ONLY. Nhánh cuối dùng 1,25 lần chênh của adapter chỉ nhận KVAE. Các nhánh E0 dùng ngữ cảnh 30 giây.

Có 20 mốc đủ 1.062 ca và 4 mốc lịch sử × 270 ca, tổng **22.320 hàng**. Bảng dưới chỉ dùng 462 ca validation K19. Mọi số so với bản sạch g, kể cả dòng tự tái tạo codec.

| Đầu ra | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY | 0,32233 | 0,41918 |
| OOBLECK_NATIVE4 | 0,44611 | 0,55686 |
| KVAE_NATIVE4 | 0,34477 | 0,48241 |
| R3_WAVE4 | 0,36708 | 0,51371 |
| WRP_ADAPT / SAFE_WRP_ADAPT | 0,33337 / 0,32572 | 0,44470 / 0,43258 |
| E0_GENERIC | 0,80785 | 0,90695 |
| DSP_ADAPTIVE | 0,35602 | 0,55548 |
| HYBRID_FIXED_BLIND | 0,41869 | 0,66749 |
| HYBRID_WRP_BLIND25 | 0,35265 | 0,54958 |

### Kết luận nên giữ

Thay phần sửa từ Flow bằng phần sửa WRP hạ rõ NMSE so với Hybrid Fixed. Lợi thế so với DSP Adaptive riêng nhỏ hơn nhiều, khoảng 0,95%. SAFE_WRP_ADAPT riêng còn thấp hơn hai bản phối về hai chỉ số này. Chọn WRP để thử tiếp là hợp lý, nhưng cần kiểm tra nó sửa được lỗi nào thay vì chỉ can thiệp ít.

> **Lưu ý:** K19 còn có HYBRID_WRP_PAR50_KNOWN dùng DSP biết trước lỗi với 50% phần WRP. Lợi thế thông tin khác, nên không đặt nó làm bằng chứng cho hệ tự động. Bảng kèm theo cho phép lọc từng loại lỗi và từng phương pháp.


**Hồ sơ nguồn:** D025K19_FULL_Reports.zip; D025A19_FULL_Reports.zip; D014A_FULL32_Reports.zip.

## K19TAB — K19 · Mỗi loại lỗi nên xem cột nào trước?

> Đây là đường chéo của bảng 19 × 19. Với từng hàng lỗi, lấy cột sai số cùng tên và tính trung bình theo ca. Bảng tính đi kèm giữ cả 18 cột còn lại cho mỗi hàng và phương pháp.

**K19**

### Đọc hai hàng cụ thể

Ở brightness, E0_GENERIC đưa tỉ trọng dải sáng về sát GT hơn các cách còn lại dù NMSE toàn bộ âm thanh của E0 cao. Ở destereo, Hybrid WRP có sai số tỉ lệ Side/Mid thấp hơn DSP trong bảng. Chênh lệch nhỏ cần kiểm tra thêm bằng nghe stereo.

> **Lưu ý:** SM là E0_GENERIC, DSP là DSP_ADAPTIVE, Fixed là HYBRID_FIXED_BLIND, WRP là HYBRID_WRP_BLIND25. Mỗi cột số đều là lỗi, thấp hơn tốt hơn trong cùng hàng. Không so giá trị tuyệt đối giữa hai loại lỗi khác đơn vị.


**Hồ sơ nguồn:** D025K19_FULL_Reports.zip.

## D025C — C0 · Chạy trọn bản 90 giây

> Sửa tốt 10 giây ở giữa bài chưa bảo đảm cả bản nghe liền mạch. C0 hỏi điều gì xảy ra khi cùng một thuật toán phải chạy từ đầu đến cuối, kể cả lúc nhiều lỗi xuất hiện cùng nhau.

### Thiết kế bản dài

12 bài validation, tạo 38 ca đơn (19 loại × 2), 12 ca sạch, 12 ca lỗi đôi và 12 ca lỗi ba. Mỗi ca chạy 11 đầu ra kể cả GT, tổng **74 × 11 = 814 hàng**. Tình huống hỏng được tạo liên tục trên cả 90 giây trước khi chia cửa sổ.

Tại 0, 8, 16 cho đến 80 giây, lấy lõi 10 giây và thêm 10 giây trước, sau làm ngữ cảnh. Nếu vượt đầu hoặc cuối bài, phản chiếu tín hiệu quanh biên. Giữ lõi giữa của đầu ra. Hai lõi kề nhau chồng 2 giây, dùng đường cong cosine tăng giảm bổ sung để tổng trọng số bằng 1.

### Giải mã tên file trong nhóm nghe

| Tên trong C0 | Thao tác cụ thể |
| --- | --- |
| GT / COPY | Bản tham chiếu và bản đã tạo lỗi |
| E0_GENERIC_30 | SonicMaster dùng prompt chung, ngữ cảnh 30 giây |
| HYBRID_FIXED_30 | Nền DSP và 25% thay đổi GLOBAL50 |
| HYBRID_FIXED_PAD10 | Cùng công thức, thay hai bên lõi 10 giây bằng số 0 |
| HYBRID_SPECIALISTS_30 | Bản Fixed có thêm phần sửa clipping và phòng |
| GT_MASTER_FIXED | GT đi qua cùng cách cân mức và giới hạn đỉnh |
| COPY_MASTER_FIXED | Chỉ master đầu vào, còn gọi Input Mastered |
| E0_MASTER_FIXED | Bản E0_GENERIC_30 sau mastering |
| HYBRID_MASTER_FIXED | Hyb_Mas, bản Fixed sau mastering |
| HYBRID_SPECIALISTS_MASTER_FIXED | Hyb_Spe_Mas_Fix, bản chuyên gia sau mastering |

### Hai điểm hay nhầm

Số 30 là thời lượng ngữ cảnh mỗi lần xử lý, không nói thời lượng toàn bài. PAD10 vẫn chạy mô hình nhận 30 giây. Việc bỏ âm hai bên kiểm tra lợi ích của ngữ cảnh thật và tác dụng của phần đệm.

> **Lưu ý:** C0 không có HYBRID_WRP_BLIND25 hay B19 trong 11 phương pháp đã đo. Không thể dùng nhận xét nghe Hyb_Spe ở C0 để xác nhận chất lượng bản phối WRP của B20.


**Hồ sơ nguồn:** D025C0_FULL_Reports.zip.

## D025CM — C0 · Đọc kết quả trước và sau mastering

> Nếu cùng nghe hai bản nhưng một bản to hơn hẳn, rất khó tách lợi ích cân âm khỏi việc phục hồi chi tiết. C0 giữ hai nhóm tham chiếu riêng để xử lý vấn đề đó.

### Trước mastering · so với GT gốc

| 74 ca mỗi dòng | NMSE ↓ | MR-STFT ↓ | Lệch LUFS ↓ |
| --- | --- | --- | --- |
| COPY | 0,43541 | 0,45068 | 3,79 |
| E0_GENERIC_30 | 0,99281 | 0,92864 | 8,13 |
| HYBRID_FIXED_30 | 0,53801 | 0,67939 | 6,25 |
| HYBRID_FIXED_PAD10 | 0,50490 | 0,59288 | 4,28 |
| HYBRID_SPECIALISTS_30 | 0,52370 | 0,66160 | 6,05 |

Trong ba Hybrid thô, PAD10 thấp nhất ở cả ba cột này. Nhưng COPY vẫn thấp hơn. Độ lệch bước nhảy mức tại đường nối của PAD10 là 0,725 dB, so với Fixed 0,694 dB. Ưu thế toàn bài không tự đảm bảo mọi đường nối tốt hơn.

### Sau mastering · so đúng với GT_MASTER_FIXED

Với từng bản 90 giây, đo LUFS tích hợp, đưa về gần −14 LUFS rồi dùng limiter chung hai kênh ở khoảng −1 dBTP. Mã cho phép điều chỉnh tối đa 18 dB mỗi vòng, lặp tối đa ba vòng, kiểm tra đỉnh bằng nội suy 4 lần. Chính GT cũng phải đi qua cùng thao tác trước khi chấm phục hồi đã master.

| Cùng 74 ca | NMSE với GT đã master ↓ | Lệch đích −14 LU ↓ |
| --- | --- | --- |
| COPY_MASTER_FIXED | 0,39351 | 0,0051 |
| E0_MASTER_FIXED | 0,70694 | 0,0301 |
| HYBRID_MASTER_FIXED | 0,41612 | 0,0071 |
| HYBRID_SPECIALISTS_MASTER_FIXED | 0,41834 | 0,0074 |

### Đóng góp

Các bản MASTER_FIXED đạt điều kiện đỉnh theo báo cáo. Hai Hybrid đã master cách nhau ít về NMSE, và chỉ master đầu vào vẫn có NMSE thấp nhất trong bốn mốc. Do đó cần chứng minh phần phục hồi làm được việc mà riêng cân mức không làm được.

> **Lưu ý:** So với GT gốc, ngay GT_MASTER_FIXED cũng có NMSE trung bình 4,44603 do thay mức. Không dùng cột đó để tuyên bố mastering phá hỏng nhạc. Hãy đọc master_ref_NMSE.


**Hồ sơ nguồn:** D025C0_FULL_Reports.zip.

## NGHE1 — Đối chiếu tai nghe · song 040 và 054

> Phần này tổng hợp ghi chú nghe có hiện tên phương pháp của bạn. Mình đối chiếu mã ca với danh sách BALANCED và bảng 90 giây. Mình không nghe lại tệp âm thanh để chấm thay bạn.

### 01 · Song 040 có clipping và small_room

Bạn nghe thấy một nhạc cụ ngoài guitar bị nhòe, lời hát thiếu trong. Ở cả mono và stereo, các bản đều chưa tốt, hai Hybrid tương đương và chỉ nhỉnh hơn SM một chút. Bản này vừa mất thông tin đỉnh, vừa có phản xạ phòng chồng lên âm trực tiếp.

NMSE toàn bài lần lượt là 1,1424 cho E0, 0,8691 cho Fixed và 0,8537 cho Specialists, so với 0,7513 của đầu vào. Sai số dải vocals của PAD10 là 0,0140, thấp hơn COPY 0,0536. Điều đó chỉ cho biết năng lượng 350–3.500 Hz gần GT hơn, chưa nói tiếng hát tách khỏi đàn tốt hơn.

### 02 · Song 054 có clipping, destereo và volume

Bạn đánh giá Input Mastered tốt nhất trong nhóm mono. Hai bản Hybrid đã master khá gần nhau. Ở stereo, Hyb_Mas dễ nghe nhất trong nhận xét của bạn nhưng mất một phần tiếng trống, cả lực “bụp” và âm “cheng”. Bạn cũng từng ghi nhận violin hơi nhỏ.

| Đầu ra song 054 | LUFS toàn bài | NMSE với GT đã master ↓ |
| --- | --- | --- |
| COPY | −30,59 | —  |
| HYBRID_FIXED_30 | −28,60 | —  |
| HYBRID_SPECIALISTS_30 | −28,66 | —  |
| COPY_MASTER_FIXED | −13,99 | 0,0759 |
| HYBRID_MASTER_FIXED | −14,00 | 0,1596 |
| HYBRID_SPECIALISTS_MASTER_FIXED | −14,00 | 0,1588 |
| E0_MASTER_FIXED | −14,19 | 0,4819 |

Mức âm giải thích được vì sao Fixed nghe nhỏ. Sau cân mức, hai Hybrid chỉ chênh 0,0008 ở NMSE. Điểm này hợp với cảm giác chúng khá giống nhau. Chưa thể từ đó xác định nguyên nhân mất trống. Đặc biệt Hyb_Mas không có nhánh R1, nên sự hụt trống ở chính bản đó không thể do R1 được thêm trực tiếp.

> **Lưu ý:** Muốn tách nguyên nhân, nghe cùng một cú đánh trên GT Master, Copy Master, Hyb_Mas và Hyb_Spe_Mas. So 30–100 ms đầu với phần ngân sau đó và tách Mid/Side ở đúng vị trí.


**Hồ sơ nguồn:** D025C0_FULL_Reports.zip; Ghi chú nghe có nhãn của tác giả (16/12/2026).

## NGHE2 — Tám ghi nhận tiếp theo trong bộ 25 mẫu

> Các số thứ tự khớp preset BALANCED. Vì một bài có thể xuất hiện nhiều lần, việc ghép nhận xét thứ hai dựa trên thứ tự và tên lỗi bạn mô tả. Số phần trăm là ước lượng khi nghe của bạn.

| Mẫu · bài · lỗi | Bạn đã nghe thấy | Cách kiểm tra tiếp |
| --- | --- | --- |
| 03 · 001 · clarity | E0 Generic tốt nhất, Hybrid giống COPY. | Sai số clarity của E0 là 0,00682 so với COPY 0,01136. Nghe riêng phụ âm và phần sáng. |
| 05 · 025 · airiness | Các bản sát nhau, Hyb_Spe_Mas_Fix dễ nghe nhất. | Tỉ lệ cao trên 10 kHz rất nhỏ. Cần nghe tiếng hơi và độ gắt cùng mức phát. |
| 06 · 030 · brightness | Bạn ghi “E0 Cop_Mas_Fix”, sau đó hai Hybrid Mastered. | Tên ghi gộp có thể chỉ E0 hoặc Copy Master. Giữ nguyên ghi chú, chưa gán một bản thắng. |
| 07 · 055 · darkness | Copy Master hơn COPY, tiếp đến Hybrid, rồi E0. | Lỗi darkness của E0 thô khoảng 0,00003, thấp hơn COPY 0,00081. Đúng năng lượng cao vẫn có thể sai âm sắc. |
| 08 · 064 · muddiness | E0 méo giọng, các bản khác giảm đục quá ít. | Lỗi đục từ 0,25778 ở COPY xuống 0,15259 ở E0. Hybrid Spe thô 0,24291. Đo thêm méo và nghe giọng. |
| 09 · 006 · warmth | Hyb_Spe_Mas_Fix ổn nhất, độ ấm và độ rõ ước 60–75% GT. | So giọng với bass ở cùng mức. Tổng năng lượng vùng trầm có thể chủ yếu do nhạc cụ. |
| 10 · 015 · vocals | PAD10 nhỉnh hơn chút, Hybrid hơn COPY, E0 kém nhất. | Cột vocals của E0 thô gần GT hơn COPY. Nghe phụ âm, âm đuôi và nhạc cụ che giọng. |
| 11 · 024 · microphone | PAD10 và Spe Master gần 85–90%. E0 Master đầy hơn, khoảng 90–95%, trống cuối kém rõ hơn PAD10. | Tách hai tiêu chí độ đầy và độ rõ cú đánh cuối. Một thứ hạng duy nhất sẽ làm mất thông tin. |

### Điểm đáng đưa vào nghiên cứu

Song 055, 064 và 015 cùng cho thấy một đặc trưng đúng chưa đủ để bảo đảm chất lượng. Ghi chú này gợi ý bổ sung kiểm tra giọng và cạnh âm sau khi đã cân mức.

> **Lưu ý:** Đây là phản hồi cá nhân có nhãn, chưa phải điểm MOS, tỉ lệ khôi phục vật lý hay kết quả đại diện người nghe. Mẫu 04 và 12–25 chưa được gán nhận xét trong tài liệu.


**Hồ sơ nguồn:** D025C0_FULL_Reports.zip; Ghi chú nghe có nhãn của tác giả (16/12/2026).

## D025B19 — B19 · Dùng kết quả A19 và K19 để học chọn

> Thay vì mặc định Hybrid tốt trên mọi bản, B19 thử dự đoán từ âm thanh đầu vào xem phương án nào đem lại lợi ích đủ lớn so với DSP Adaptive.

### Ghép đúng trước khi học

Hai báo cáo mỗi bên có 1.062 ca, nhưng chỉ 1.010 khớp cả định danh, mã băm đầu vào và GT. Mỗi bên có 52 ca đáp ứng phòng đo thật khác tín hiệu. Để so công bằng, JOINT loại 52 ca này khỏi mỗi nguồn. Còn 420 ca fit trùng, 140 hiệu chuẩn trùng và 450 validation trùng. Bảng riêng mỗi bên vẫn có đủ 462 ca validation.

### Bộ chọn hoạt động ra sao?

1. Trích 99 đặc trưng như mức RMS, đỉnh, độ rộng stereo, biến thiên đường bao, số mẫu gần đỉnh phẳng và năng lượng dải. Không dùng nhãn hỏng thật như đặc trưng suy luận. Danh sách cho phép có 12 phương án, không gồm COPY hay các mốc được cấp nhãn thật.

2. Mỗi nguồn học trên 450 ca fit của 30 bài. Ước lượng lợi ích và nguy cơ làm tệ hơn mốc DSP. Mục tiêu gồm 45% phần NMSE, 25% nhóm 14 phép đo khác nhau, 15% nhóm giọng, lực đánh và stereo, 15% lỗi đích. Nhãn dùng để xây mục tiêu học và phân tích kết quả.

3. Trên 140 ca hiệu chuẩn chung, so ridge và ExtraTrees. Khóa ExtraTrees gồm 96 cây mỗi bộ dự đoán, độ sâu tối đa 9. Mức phạt rủi ro là 0,30 và biên là 0,03. Nếu lợi ích sau phạt chưa vượt biên, giữ DSP. Khi tạo dự đoán cho tầng B20, chia fit thành 5 nhóm theo bài để từng bài nhận dự đoán từ mô hình học trên 24 bài còn lại.

Lợi ích của một cột = (lỗi DSP − lỗi ứng viên) / (lỗi DSP + lỗi ứng viên + 0,000001). Phạt rủi ro dựa trên việc sai số tăng quá 10% với sàn 0,000001, trong đó NMSE chiếm 60% và nhóm giọng, trống, stereo chiếm 40%.

### Thực tế bộ chọn đã dùng gì?

| Phương pháp được chọn | Số ca trong 450 | Phương pháp được chọn | Số ca |
| --- | --- | --- | --- |
| SAFE_FREQ_SELECTIVE | 263 | SAFE_WRP_FREQ | 11 |
| DSP_ADAPTIVE | 125 | SAFE_WRP_ADAPT | 6 |
| SAFE_SEQUENTIAL | 41 | SAFE_PARALLEL | 4 |

> **Lưu ý:** 263/450 ca dùng cách chuyển phổ giữa hai chuyên gia. Chỉ 17 ca chọn WRP trực tiếp. Điều này không loại trừ lợi ích của phối WRP nhẹ với một bản khác. Đó là giả thuyết dành cho B20.


**Hồ sơ nguồn:** D025A19_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025B19_FULL_Reports.zip.

## D025BR — B19 · Thắng DSP bao nhiêu và còn thua ở đâu?

> Bảng này chỉ dùng cùng 450 ca JOINT trên 12 bài validation. Có 18 lỗi đơn, thêm clean, mono và mixed3. Mỗi ca vẫn có 19 cột sai số. Không có ca real_rir khớp giữa hai nguồn.

| Phương pháp | NMSE ↓ | MR-STFT ↓ |
| --- | --- | --- |
| COPY, chỉ làm mốc | 0,28040 | 0,41158 |
| E0_GENERIC | 0,77693 | 0,90273 |
| DSP_ADAPTIVE | 0,32161 | 0,55077 |
| HYBRID_FIXED_BLIND | 0,38734 | 0,66402 |
| HYBRID_WRP_BLIND25 | 0,31814 | 0,54481 |
| KVAE_NATIVE4 | 0,30361 | 0,47616 |
| SAFE_WRP_FREQ | 0,28938 | 0,43372 |
| SAFE_WRP_ADAPT | 0,28435 | 0,42536 |
| B19 | 0,28474 | 0,42853 |

### Ba kết luận khác nhau

**So DSP.** NMSE theo ca của B19 thấp hơn 11,46%. Có 263 ca thắng và 125 ca hòa. Khi cho mỗi bài trọng số ngang nhau, B19 trừ DSP là −0,03782 với khoảng bootstrap 95% từ −0,04675 đến −0,02764. Đây là lợi thế trên validation theo chỉ số này.

**So COPY.** B19 vẫn cao hơn 1,55% về NMSE theo ca. Khoảng chênh theo bài là −0,00416 đến +0,01419. Tuy vậy xét trung bình cột đích của từng lỗi đơn, B19 giảm lỗi ở 14/18 loại so với COPY và 8/18 so với DSP. Clipping là điểm yếu. Có 13/18 ca clipping tăng sai số p19_clipping hơn 10% so với COPY.

**So WRP riêng.** SAFE_WRP_ADAPT thấp hơn B19 một chút ở cả hai cột. Tính lại B19 trừ SAFE_WRP_ADAPT được +0,00039 theo ca. Bootstrap 10.000 lượt theo bài có khoảng từ −0,00859 đến +0,00914, chưa phân biệt rõ.

> **Lưu ý:** 450 mã ca chỉ gồm 444 dạng sóng đầu vào khác nhau và 36 tham chiếu. Tính theo tín hiệu khác nhau vẫn cho NMSE B19 0,28859 so với DSP 0,32498. Cần giữ SAFE_WRP_ADAPT như đối chứng mạnh khi đánh giá bước kế.


**Hồ sơ nguồn:** D025B19_FULL_Reports.zip.

## D025NEXT — B20 và C1 · Hai phép thử tiếp theo

> Tính đến ngày 16/12/2026, hồ sơ có báo cáo B19 và hai notebook GPU kế tiếp. Chưa có báo cáo hoàn tất của B20 và C1 mới để gọi một cấu hình là phương án thắng.

### B20 · phối hai dạng sóng thật

Giữ bộ chọn B19 đã khóa. Dựng lại B là sóng mà B19 đã chọn và U là HYBRID_WRP_BLIND25. Đánh giá bốn mức α bằng 0, 0,25, 0,50 và 1. Học dự đoán mức phối từ đặc trưng đầu vào, chọn cấu hình trên hiệu chuẩn. Nếu không có lợi ích, α = 0 giữ B19 là một kết quả hợp lệ.

`y(α) = (1 − α) × B + α × U`

Vì MSE phụ thuộc cả tương quan giữa hai lỗi, không thể lấy trung bình điểm của B và U để suy ra điểm bản phối. Hai âm ngược pha có thể triệt nhau. B20 phải tạo và chấm từng sóng stereo. Kế hoạch có 450 fit, 150 hiệu chuẩn, 462 validation gồm cả real_rir. Cần tách nhóm đã khớp với B19 khi phân tích.

### C1 mới · kiểm tra lại 90 giây

Dùng kết quả đã khóa của B20 để chạy cùng 74 ca dài C0. So phần đầu ra gốc và phần mastered với tham chiếu tương ứng, kiểm tra mối nối và số lần đổi ứng viên trong bài. Dự kiến xuất 25 nhóm nghe có nhãn, mỗi nhóm 10 bản, từ giây 35–55. Các bản nghe được cân mức trong nhóm. Không dùng bản nghe đã cân mức thay dữ liệu chấm gốc.

### Tiêu chí quyết định đề xuất

**Giữ cách phối** nếu kết quả ghép cặp trên cùng bài có ích trước B19, DSP và WRP riêng mà không làm yếu giọng, lực trống, stereo, bản sạch hoặc nhóm lỗi kép. **Giữ kết quả âm** nếu mô hình chỉ tái tạo cách giữ gần x, hoặc chỉ có lợi sau đổi mức phát.

B20 và C1 mới dùng T4 × 2, chia ca cho hai tiến trình và kiểm tra cục bộ để tiếp tục. Không bật commit checkpoint từ xa. Nếu mất toàn bộ vùng làm việc mà chưa sao lưu ra ngoài, phần cục bộ cũng có thể mất.

> **Lưu ý:** B19 → B20 → C1 có phụ thuộc thứ tự. Đường này đo giá trị của hệ Hybrid. Một nghiên cứu mô hình hợp nhất vẫn phải kiểm chứng khả năng tự phục hồi mà không cần chọn trong ngân hàng.


**Hồ sơ nguồn:** D025B20_FULL_T4x2.ipynb; D025C1_FULL_T4x2.ipynb; D025B19_FULL_Reports.zip; D025C0_FULL_Reports.zip.

## GLOSS1 — Tra nhanh · Các chỉ số nói điều gì?

> Gọi g là tham chiếu sạch và y là kết quả. Khi đã master, thay g bằng GT qua chính bộ mastering đó. Mũi tên cho biết hướng thường mong muốn trong cùng giao thức.

| Chỉ số | Cách hình dung và cách tính | Điểm cần nhớ |
| --- | --- | --- |
| MSE ↓ | Trung bình của (y − g)² trên mẫu và kênh. | Nhạy với gain, lệch thời gian và pha. |
| NMSE ↓ | Tổng bình phương sai số chia tổng bình phương g, có chặn mẫu số nhỏ. | Có thể lớn hơn 1. Bài nhỏ tiếng dễ có tỉ lệ rất lớn. |
| SI-SDR ↑ | Tách phần y tương ứng với g sau một hệ số chung, so năng lượng phần khớp với phần dư theo dB. | Nhân gain chung ít tác động. Vẫn rất nhạy với lệch mẫu. |
| MR-STFT ↓ | So phổ ở nhiều cỡ cửa sổ để thấy cả cạnh ngắn và cấu trúc kéo dài. | Bản cài đặt, loại cửa sổ, thang log có thể khác nhau giữa các D. |
| LSD ↓ | Khoảng cách phổ trên thang log, thường báo bằng dB. | Không phản ánh đầy đủ quan hệ pha. |
| Mel-SSIM ↑ | So cấu trúc của hai ảnh phổ trên thang tần số mel. | Gần 1 nghĩa là cấu trúc theo phép đo gần nhau. |
| Mel-KL ↓ | So phân bố năng lượng phổ mel sau chuẩn hóa. | Nhạy với cách chuẩn hóa và chiều so sánh. |
| RMS, LUFS | RMS đo mức năng lượng. LUFS dùng trọng số theo tần số và quy tắc tích hợp độ lớn. | Giá trị lớn hơn không luôn tốt. Nên xem sai số với đích. |
| True peak, dBTP | Ước lượng cả đỉnh có thể nằm giữa các mẫu. | Đạt trần đỉnh không đảm bảo trống còn lực. |
| Crest factor | Tỉ lệ đỉnh/RMS, dễ hình dung là khoảng cách giữa đỉnh và nền. | Giảm mạnh có thể báo tín hiệu bị làm phẳng. |
| Side/Mid, IPD | Độ lớn phần khác nhau hai kênh so với phần chung và chênh pha từng tần số. | Cần stereo để kiểm tra vị trí nhạc cụ. |
| Lỗi biên nối ↓ | Kiểm tra thay đổi độ lớn hoặc đạo hàm quanh nơi ghép so với tham chiếu. | Không bắt hết click, trống lặp hoặc đổi màu âm. |

> **Lưu ý:** Không đọc NMSE 0,28 thành “khôi phục được 72%”. Nó là tỉ lệ năng lượng sai số, không phải phần trăm hài lòng của người nghe.


**Hồ sơ nguồn:** SonicMaster_D0_2_Timebase_Reports.zip; D015A1_FULL32_Reports.zip; D017A1_FULL32_Reports.zip; D025K19_FULL_Reports.zip.

## GLOSS2 — Tra nhanh · Cách đọc bằng chứng và độ chắc chắn

> Một câu báo cáo đủ thông tin cần nói rõ phương pháp nào, được biết gì, làm trên bài nào, so với ai và dùng phép đo gì.

### Tách dữ liệu trước khi chọn

**Fit/train** dùng để học trọng số. **Calibration** dùng để chọn ngưỡng, cường độ hoặc mô hình. **Validation** dùng so và phát triển. **Test độc lập** chỉ có ý nghĩa xác nhận khi đã khóa mọi quyết định trước khi xem số. Trong bảng tính, trang Chia_bai cho thấy chính 12 bài test D019A xuất hiện lại dưới nhãn test_reserved ở D025. Chúng không còn là bài hoàn toàn chưa được xem kết quả.

**Known** được cấp nhãn lỗi. **Blind** trong tên mô hình tự quyết từ đầu vào. **Oracle** có lợi thế thông tin như biết bản sạch hoặc biết trước bản nào tốt nhất. **Ablation** là thử bỏ hoặc đổi một thành phần trong khi giữ các phần còn lại tương đương.

### Đọc chỉ số cảm nhận

**PQ** là dự đoán chất lượng sản xuất âm thanh từ một mạng khác. Đó là bằng chứng hỗ trợ. **CLAP** biến đoạn nhạc thành dãy đặc trưng. **FAD** so trung bình và cấu trúc biến thiên của hai tập đặc trưng, thấp hơn nghĩa là phân bố giống hơn theo mô hình đó. FAD-CLAP và FAD-VGGish dùng hệ biểu diễn khác, không đối chiếu trực tiếp.

**RI** thường dùng mức giảm tương đối của lỗi thuộc tính. Ví dụ lỗi từ 0,10 còn 0,04 thì giảm 60%. Khi sai số đầu vào sát 0, tỉ lệ có thể bùng nổ. Phải kiểm tra mức tuyệt đối và quy tắc xử lý mẫu số nhỏ trong từng báo cáo.

### Ghép cặp và khoảng tin cậy

Tính chênh lệch trên đúng cùng đầu vào, sau đó gom theo bài. Lấy mẫu lại **bài** có hoàn lại nhiều lần rồi xem khoảng 2,5–97,5% của các trung bình. Khoảng chứa 0 nghĩa là dữ liệu còn tương thích với cả hai chiều. Khoảng hẹp trên validation không loại bỏ thiên lệch từ việc đã thử nhiều ý tưởng ở cùng tập.

Trong D019A, số dương của DSP trừ Hybrid có lợi cho Hybrid. Ở B19, báo cáo lấy B19 trừ đối chứng, nên số âm có lợi khi xét lỗi. Hai phép tính bổ sung trong tài liệu dùng 10.000 lượt, seed 25. Bảng có sẵn của B19 dùng 5.000 lượt.

> **Lưu ý:** Khi cần trích dẫn, ghi rõ nhóm bài, số ca, mốc tham chiếu, cách tính trung bình, hướng chênh lệch và trạng thái đã khóa hay khám phá.


**Hồ sơ nguồn:** D019A_FULL_Reports.zip; D025B19_FULL_Reports.zip; D025A19_FULL_Reports.zip; D025C0_FULL_Reports.zip; D025K19_FULL_Reports.zip.

## COMPASS — Research Compass & Publication Progress

> Mục tiêu cuối là một mô hình chung phục hồi và mastering nhạc toàn dải, tự xử lý lỗi mới, hỗn hợp và cường độ thay đổi, giữ giọng, nhạc cụ, nhịp, động lực và stereo trên bản dài từ 90 giây.

### Đóng góp có bằng chứng

**Tính đúng của thí nghiệm.** D02 và D021B định lượng ảnh hưởng của trục thời gian. D017A.1 chỉ ra điểm mù stereo trong thiết lập chấm PQ. A19/K19 cho bảng chéo 19 cột, C0 tách tham chiếu mastering. Đây là các kết quả phương pháp luận có thể trình bày kèm điều kiện tái hiện.

**Kết quả về cách sửa.** D012 ghi nhận khó khăn khi chuyển latent trực tiếp. D013 chưa chỉ ra lợi ích riêng của nguồn Flow trước đối chứng ZERO. D014 chứng minh phần dư có thể giảm đáng kể sai số so với giải mã bản đã sửa trực tiếp. D025CL1 cho kết quả cụ thể ở vùng cắt. B19 cải thiện so với DSP Adaptive trên validation, còn ngang WRP thích nghi ở độ chính xác hiện có.

### Những điều chưa thể tuyên bố

Chưa chứng minh một mô hình chung tự xử lý mọi lỗi. Hybrid và bộ chọn vẫn dựa vào nhiều đường xử lý. COPY chỉ là đối chứng về độ hỏng ban đầu. Chưa có bằng chứng mạnh về ưu thế trước tất cả mốc, dữ liệu ngoài miền, mọi lỗi hỗn hợp hoặc sự ưa thích của nhiều người nghe. Chưa xác nhận tương đương hoàn toàn bộ chấm của bài báo gốc.

### Hướng kiểm chứng tiếp theo

1. Đo B20 với B19, SAFE_WRP_ADAPT, Hybrid WRP và DSP trên cùng tín hiệu. Tách phòng đo thật, lỗi phối hợp, mức nặng và bản sạch. Giữ cả kết quả âm.

2. Chạy C1 sau khi khóa B20. Nghe có nhãn các ca 040, 054, 064, 015 và 024 để rà giọng, trống, đuôi nhạc cụ và stereo. Đánh giá cảm nhận dùng làm bằng chứng công bố cần một thiết kế riêng.

3. Cố định giả thuyết và đối chứng mạnh trước thử nghiệm độc lập mới. Một ý tưởng đáng kiểm tra là học trực tiếp phần sửa có giới hạn trong một mạng chung, dùng tín hiệu chuyên gia làm giám sát lúc học. Khi suy luận, kiểm tra xem có thể bỏ bộ chọn mà vẫn giữ hiệu quả.

> **Lưu ý:** Mốc ước lượng quản lý công việc khoảng 48% hướng tới bản thảo có bằng chứng đầy đủ. Đây là ước lượng nội bộ theo tiến trình trước, không phải xác suất được nhận bài. Tổng hợp hồ sơ không làm tăng mức xác nhận thực nghiệm.


**Hồ sơ nguồn:** D019A_FULL_Reports.zip; D025K19_FULL_Reports.zip; D025C0_FULL_Reports.zip; D025B19_FULL_Reports.zip; D025B20_FULL_T4x2.ipynb; D025C1_FULL_T4x2.ipynb.

# D027D–E — Kết quả FULL và kết luận cho IFM V1

Ngày phân tích: **14/12/2026, giờ Việt Nam**.

## Kết luận chính

**D027D và D027E đều hoàn tất FULL, đúng cấu hình và đủ artifact. Tuy nhiên, IFM V1 chưa chứng minh lợi ích khôi phục ổn định qua nội dung, seed và kiến trúc.** D có mean NMSE thuận lợi nhưng lợi ích nonidentity bị chi phối mạnh bởi một bài và một seed. E không lặp lại lợi ích đó: mean NMSE IFM cao hơn FM ở cả bảy regime. Khả năng giữ nguyên đầu vào sạch và tránh chỉnh quá mức spectral vẫn chưa đạt.

Giữ nguyên các kết quả V1; không chạy lại toàn bộ chỉ vì kết quả khoa học không thuận lợi. Chưa có căn cứ chuyển IFM V1 thành phương pháp chính để tuyên bố thắng SonicMaster. Kết quả learned vẫn có ích ở clipping/compression; điểm chưa được chứng minh là lợi ích tăng thêm của mục tiêu IFM và mức độ tổng quát của lợi ích đó.

## Nguồn và phạm vi phân tích

- Output D027E — final_reports (1).zip.
- Output D027D — final_reports (2)(1).zip.
- Trọng số/report C gốc, notebook D, notebook E.
- Các kết quả trước đó: đánh giá A, đánh giá B, đánh giá C/F.

Phân tích này đọc báo cáo, đối chiếu mã nguồn, kiểm tra checkpoint ở dạng dữ liệu và tính lại thống kê. Không sửa report/model gốc, không train, không chạy lại inference, không nghe audio, không mở final test. Runtime phân tích không có PyTorch; kiểm tra tensor E dùng serializer giới hạn và NumPy, không tương đương việc thực thi model. Gói không chứa waveform gốc để độc lập dựng lại mọi audio metric.

## 1. Kiểm tra hoàn tất và đường truyền C → D

| Hạng mục | D027D | D027E |
|---|---|---|
| Chế độ | FULL | FULL |
| Model | 12 trọng số dilated lấy nguyên từ C | 12 model multiscale train mới |
| Số arm / seed | 4 / 3 | 4 / 3 |
| Train trong notebook này | Không | 4 × 3 × 600 = 7.200 update |
| Nội dung đánh giá | 12 bài validation | Cùng 12 bài validation |
| Case | 336 = 12 × 4 family × 7 regime | 336, cùng case plan |
| Dòng metric | 4.704 | 4.704 |
| Trainable parameters / model | 87.360 | 116.096 |
| Audio | Stereo 22.050 Hz; 32.768 mẫu, khoảng 1,486 s | Giống D |
| Inference | 8 cập nhật Euler | 8 cập nhật Euler |
| Final test | test_used=false | test_used=false |

Mỗi case có 14 dòng: COPY, DSP_FIXED và 4 arm learned × 3 seed. Những dòng này là các phép đo lặp trên **12 bài**, không phải hàng nghìn nội dung độc lập.

### Các kiểm tra đã qua

- CRC hai ZIP hợp lệ; canonical run identity khớp COMPLETE; case plan khớp thiết kế.
- D lưu `source_models.json` giống từng byte manifest C, SHA256 `4bd29e77f2d0cc4352f615f8db3a5b328940a20d2bfe52780e01037df751a351`. Đủ 12 checkpoint C đã có đều khớp hash, arm, seed và final step 600.
- E có đủ 12 checkpoint cuối: hash/payload identity/arch/arm/seed/step đúng; tên, shape, stride và giá trị tensor hữu hạn. Mỗi model có thêm buffer DCT 1.024 phần tử, ngoài số tham số trainable trong bảng.
- E có đủ 600 step liên tiếp cho từng arm/seed; 7.200 dòng history, loss hữu hạn, công thức weighted loss khớp. Số cặp đủ điều kiện transport khớp giữa các arm ở cùng seed/step.
- Không thiếu hoặc trùng key–arm–seed. Không có infinity. Các NaN chỉ ở edit_error/correction_fraction của identity, 672 dòng mỗi cột, đúng thiết kế vì lỗi COPY bằng 0.
- Bốn bảng summary của mỗi study tính lại khớp raw rows. Bootstrap gốc E cũng được tái lập.
- D/E dùng cùng case metadata và các dòng COPY/DSP giống hệt. 61 hàm/class chung trong hai nguồn có AST giống nhau. Vì vậy có cơ sở so trực tiếp D/E trên cohort này.

Fit 30 bài, calibration 10 bài và validation 12 bài tách rời nhau. Source loại test khỏi bước đọc waveform. Tuy nhiên validation đã được dùng trong các nghiên cứu trước nên vẫn là dữ liệu thăm dò, không phải final test chưa từng được nhìn.

**Không có bằng chứng lỗi handoff C → D.** Câu hỏi trước về đưa output C sang D đã được xác nhận bằng artifact thực của lần chạy này. COMPLETE xác nhận báo cáo đã hoàn tất, không tự chứng minh từng shard đã được backup từ xa; muốn xác nhận điều đó vẫn cần log commit/cloud_verified của run.

Nguồn: COMPLETE, run_identity, source_models, D027E_models_manifest, history và các audit trong gói bổ sung.

## 2. Bốn mục tiêu learned đang được so sánh

| Arm | Mục tiêu |
|---|---|
| FM | Flow matching cơ sở |
| ENDPOINT | FM + 0,25 × lỗi endpoint rollout |
| TRANSPORT | FM + 0,25 × lỗi transport trên cặp tương thích |
| IFM | FM + cả hai thành phần trên |

Within-backbone, các arm có cùng dữ liệu theo seed/step, kiến trúc, optimizer, số update và số forward. Đây là thiết kế phù hợp để kiểm tra mục tiêu bổ sung. So IFM với FM kiểm tra tổng thể; so IFM với ENDPOINT mới giúp đánh giá transport có ích thêm ngoài endpoint hay không.

Đây là các model DCT nhỏ train từ đầu, dùng nhãn family làm điều kiện. Không phải fine-tune SonicMaster, không phải chuyển trọng số giữa hai backbone, và chưa có khả năng điều khiển bằng ngôn ngữ tự nhiên được kiểm tra ở D/E.

## 3. Bảng NMSE chính: lợi ích không tái hiện ở E

NMSE thấp hơn tốt hơn. Phần trăm là **100 × (FM − IFM) / FM**, dương nghĩa là IFM có lỗi thấp hơn.

| Regime | D: FM | D: IFM | IFM so FM ở D | E: FM | E: IFM | IFM so FM ở E |
| --- | --- | --- | --- | --- | --- | --- |
| ID | 0,058133 | 0,052973 | +8,88% | 0,050809 | 0,052760 | -3,84% |
| severity | 0,171924 | 0,168452 | +2,02% | 0,163780 | 0,164127 | -0,21% |
| composition | 0,083591 | 0,079563 | +4,82% | 0,075861 | 0,076865 | -1,32% |
| operator | 0,084567 | 0,080965 | +4,26% | 0,076953 | 0,078340 | -1,80% |
| order | 0,083658 | 0,079746 | +4,68% | 0,075903 | 0,076799 | -1,18% |
| nuisance | 0,081426 | 0,079269 | +2,65% | 0,075644 | 0,076442 | -1,05% |
| identity | 0,032071 | 0,023542 | +26,59% | 0,028682 | 0,033657 | -17,35% |

Tên regime: ID là cấu hình thuộc phân phối train; severity dùng mức suy giảm mạnh hơn; composition ghép nuisance; operator dùng biến thể thuật toán; order đổi thứ tự; nuisance dùng phép dịch vòng chưa train; identity đưa đầu vào không có suy giảm A.

**D:** cả bảy mean nghiêng về IFM. **E:** cả bảy mean nghiêng về FM. Không được từ bảng mean kết luận cả bảy khác biệt ở E đều đã được chứng minh có ý nghĩa thống kê; nhiều khoảng còn chứa 0.

E không phải thất bại hoàn toàn của việc học. FM multiscale có ID NMSE 0,050809, thấp hơn COPY 0,063360 khoảng **19,81%**. Nó cũng thấp hơn mean FM dilated của D khoảng 12,60%, nhưng hai kiến trúc không cân bằng số tham số/FLOPs nên đây là quan sát theo cấu hình, không phải hiệu ứng riêng của kiến trúc hay IFM.

## 4. Vì sao lợi ích trung bình ở D chưa đủ vững?

### Phụ thuộc seed

Δ dương nghĩa IFM có NMSE thấp hơn đối chứng.

| Study | Seed | ID: Δ FM − IFM | ID: Δ ENDPOINT − IFM |
| --- | --- | --- | --- |
| D | 927 | +0,002753 | -0,000318 |
| D | 928 | +0,013653 | +0,010407 |
| D | 929 | -0,000924 | -0,000473 |
| E | 927 | -0,000446 | +0,005817 |
| E | 928 | -0,002442 | -0,002319 |
| E | 929 | -0,002965 | +0,001205 |

Ở cả sáu regime nonidentity của D, pattern đều là seed 927 cải thiện nhẹ so FM, seed 928 cải thiện lớn, seed 929 kém hơn. Khi đối chứng là ENDPOINT, chỉ seed 928 tốt hơn; hai seed còn lại kém hơn trong cả sáu regime.

Không chọn seed 928 riêng để đại diện phương pháp. Sự chênh lệch này cũng chưa được giải thích nguyên nhân chỉ từ report.

### Phụ thuộc nội dung

Trước khi so bài, lấy trung bình bốn family và ba seed trong từng bài. Ở ID, IFM tốt hơn FM trên **3/12 bài**; ở mỗi stress regime còn lại, chỉ **2/12 bài**. Riêng identity tốt hơn trên cả 12 bài.

| Regime | Δ, đủ 12 bài | Δ khi tách song_009 | Số bài IFM tốt hơn FM |
| --- | --- | --- | --- |
| ID | +0,005161 | -0,000321 | 3/12 |
| severity | +0,003473 | -0,001941 | 2/12 |
| composition | +0,004027 | -0,001352 | 2/12 |
| operator | +0,003602 | -0,001603 | 2/12 |
| order | +0,003912 | -0,001453 | 2/12 |
| nuisance | +0,002156 | -0,001477 | 2/12 |
| identity | +0,008529 | +0,003141 | 12/12 |

Đây là kiểm tra độ nhạy sau khi thấy dữ liệu; **mọi bài, gồm song_009, vẫn nằm trong điểm chính**. Không xem song_009 là mẫu sai hoặc tự ý loại nó. Kết quả cho thấy lợi ích mean nonidentity chưa trải rộng trên nội dung; việc tách riêng một bài làm dấu của mean đảo chiều ở cả sáu regime, kể cả khi đối chứng là ENDPOINT.

Ví dụ D, ID/spectral, seed 928: NMSE trên song_009 giảm từ FM 0,605187 xuống IFM 0,101542. MSE tuyệt đối tương ứng khoảng 0,000060 và 0,000010. Một cải thiện lớn về tỷ lệ trên đoạn năng lượng thấp có thể ảnh hưởng đáng kể mean NMSE; nó vẫn là cải thiện trên case đó, nhưng chưa đại diện đa số bài.

### Khoảng bất định theo bài và seed

| Study / regime | Δ = FM − IFM | CI 95% theo bài | CI độ nhạy bài × seed | Bài có Δ > 0 | Seed có Δ > 0 |
| --- | --- | --- | --- | --- | --- |
| D / ID | +0,005161 | [-0,000646; +0,016314] | [-0,000962; +0,025895] | 3/12 | 2/3 |
| D / identity | +0,008529 | [+0,002733; +0,019546] | [+0,002599; +0,028645] | 12/12 | 3/3 |
| E / ID | -0,001951 | [-0,004826; -0,000145] | [-0,005410; +0,000273] | 4/12 | 0/3 |
| E / identity | -0,004976 | [-0,009573; -0,001305] | [-0,012063; -0,000150] | 2/12 | 0/3 |

Tất cả sáu khoảng NMSE nonidentity D đều chứa 0 ở cả hai cách tính. Identity D có hướng thuận lợi nhất quán theo bài/seed; identity E có hướng bất lợi. Các khoảng ở đây dùng 20.000 lần lấy mẫu lại, là phân tích thăm dò bổ sung, không hiệu chỉnh nhiều so sánh. Chỉ ba seed chưa đủ ước lượng chính xác phân phối kết quả huấn luyện.

## 5. Identity và spectral: hai điểm yếu chung chưa được giải quyết

### Đầu vào sạch vẫn bị chỉnh sai

| Arm | D: identity NMSE | E: identity NMSE | Harm mỗi study |
| --- | --- | --- | --- |
| COPY | 0,000000 | 0,000000 | 0/48 |
| DSP_FIXED | 0,039818 | 0,039818 | 24/48 |
| FM | 0,032071 | 0,028682 | 144/144 |
| ENDPOINT | 0,028044 | 0,038247 | 144/144 |
| TRANSPORT | 0,026960 | 0,026714 | 144/144 |
| IFM | 0,023542 | 0,033657 | 144/144 |

Harm là cờ theo công thức `NMSE > 1,1 × COPY_NMSE + 5×10⁻⁷`, không phải phán xét chất lượng nghe. Với identity, COPY bằng 0 nên ngưỡng rất nhạy. Nhưng lỗi NMSE của model ở đây khác 0 rõ rệt; không thể nói hiện tượng chỉ là artifact chia cho lỗi COPY bằng 0. Các tỷ số edit_error và correction_fraction đã được chủ động để trống ở identity.

D IFM giảm lỗi identity khoảng **26,59%** so FM, cùng chiều ở ba seed và 12 bài. E IFM lại tăng khoảng **17,35%**, kém hơn FM ở cả ba seed. D giảm mức chỉnh sai, nhưng chưa đạt yêu cầu giữ nguyên; E còn không lặp lại được lợi ích giảm mức sai đó.

Generator train **đã chọn identity với xác suất 10%**. Vì vậy đề xuất “thêm identity vì chưa từng train” sẽ mô tả sai V1. Câu hỏi tiếp theo là mục tiêu/kiến trúc có học được hành vi giữ nguyên đủ mạnh và tổng quát hay chưa.

### Spectral ID kém cả COPY và DSP đơn giản

| Arm | D: spectral ID NMSE | E: spectral ID NMSE | Harm D / E |
| --- | --- | --- | --- |
| COPY | 0,003710 | 0,003710 | 0/12 / 0/12 |
| DSP_FIXED | 0,000817 | 0,000817 | 0/12 / 0/12 |
| FM | 0,039325 | 0,016987 | 36/36 / 36/36 |
| IFM | 0,021012 | 0,016519 | 36/36 / 36/36 |

Ở ID spectral, toàn bộ bốn arm learned đều harm 36/36 trong mỗi study. IFM ít lỗi hơn FM trên family này nhưng vẫn cao hơn COPY: khoảng **5,66 lần ở D**, **4,45 lần ở E**. Với D, spectral harm tiếp tục là 36/36 ở từng regime, tổng 216/216 lượt nonidentity.

Không mở rộng kết luận này thành “mọi nhiệm vụ đều thất bại”. E IFM cải thiện mean clipping từ COPY 0,147185 xuống 0,118977 và compression từ 0,057260 xuống 0,036451. Tuy nhiên FM E tương ứng vẫn thấp hơn IFM, khoảng 0,115225 và 0,033545. D IFM cũng có rất ít harm clipping/compression ngoài identity: 1/216 và 2/216 lượt.

## 6. Các metric không xếp hạng giống nhau

| Study / arm | NMSE | MSE tuyệt đối | MRSTFT SC | LUFS error |
| --- | --- | --- | --- | --- |
| D / FM | 0,058133 | 0,001810 | 0,184981 | 0,944990 |
| D / IFM | 0,052973 | 0,001849 | 0,178689 | 0,957201 |
| E / FM | 0,050809 | 0,001767 | 0,172804 | 0,887173 |
| E / IFM | 0,052760 | 0,001764 | 0,178411 | 0,887080 |

Trong cả sáu regime nonidentity:

- **D:** IFM giảm mean NMSE và MRSTFT SC so FM, nhưng tăng MSE tuyệt đối và LUFS error. MSE tăng khoảng 1,70–2,95%.
- **E:** IFM tăng mean NMSE và MRSTFT SC so FM, nhưng mean MSE và LUFS error thấp hơn một chút.

Do đó, kết luận chính xác là **không có cải thiện đồng đều theo các tiêu chí**, chứ không phải mọi metric đều đồng thuận tốt hơn hoặc xấu hơn. NMSE, MSE, metric phổ và loudness nhấn mạnh các khía cạnh khác nhau; không dịch phần trăm của chúng thành phần trăm chất lượng nghe.

Harm ID của D FM/IFM là 54/144 và 53/144; ở E là 53/144 và 56/144. Một mean tốt hơn không bảo đảm tỷ lệ case bị làm sai tốt hơn.

## 7. Consistency và đóng góp transport

### Consistency có tác động, nhưng phụ thuộc backbone

D IFM giảm mean protected_drift so FM ở cả bảy regime. Trên ID chỉ giữ các cặp giao hoán, drift giảm từ khoảng **0,004324 xuống 0,001866**, tức 56,84%. Tuy nhiên hiệu ứng vẫn cần xem theo seed, family và năng lượng, không suy ra fidelity đã thắng vững.

E có kết quả khác. Ở nuisance, drift giảm khoảng **36,96%** (0,004003 → 0,002523), trong khi NMSE tăng 1,05%. Ở ID, drift IFM lại tăng 4,33%; identity tăng 53,01%. Trên ID giao hoán, drift FM/IFM là 0,001749/0,002270, cũng bất lợi cho IFM.

Không được nói IFM luôn làm consistency tốt hơn qua các kiến trúc. Ngay khi consistency tốt hơn, restoration vẫn cần được kiểm tra riêng.

### So IFM với ENDPOINT và tương tác factorial

D có mean IFM tốt hơn ENDPOINT ở mọi regime, nhưng lợi ích nonidentity chỉ có ở một trong ba seed và đảo dấu khi tách song_009. Ở E, IFM tốt hơn ENDPOINT theo mean ở một số nhóm, gồm ID/identity, nhưng FM vẫn tốt hơn IFM. Việc chọn riêng đối chứng ENDPOINT sẽ che đi điều này.

Tương tác NMSE được tính là:

\[
I = E_{\mathrm{IFM}} - E_{\mathrm{ENDPOINT}}
    - E_{\mathrm{TRANSPORT}} + E_{\mathrm{FM}}.
\]

Giá trị âm nghĩa mức lỗi của tổ hợp thấp hơn dự đoán cộng đơn thuần từ hai thành phần. D có tương tác âm nhỏ ở sáu nhóm nonidentity; ID khoảng **−0,000498**, CI theo bài khoảng **[−0,000668; −0,000349]**, cùng chiều ba seed. Đây là bằng chứng về tính không cộng đơn thuần trong cấu hình đã chạy, không phải bằng chứng IFM thắng FM/ENDPOINT một cách tổng quát. E không cung cấp một tương tác chắc chắn tương tự: các khoảng NMSE còn rộng và chứa 0. Chưa có sự lặp lại qua backbone cho tuyên bố synergy.

## 8. Giới hạn thiết kế cần giữ trong mọi cách trình bày

1. **Validation thăm dò:** cùng 12 bài đã xuất hiện trong nghiên cứu trước. 4.704 dòng không làm tăng số bài độc lập. Test cuối chưa sử dụng cần tiếp tục được giữ lại.
2. **Đoạn ngắn và nhiệm vụ tổng hợp:** khoảng 1,486 s, các phép lọc/dịch vòng là toán tử toán học offline. Chưa có bằng chứng trên track dài, audio thực bị hỏng hay prompt tự do.
3. **D/E so được với nhau, chưa so được với B:** B dùng SonicMaster/codec pretrained ở 44.100 Hz, context 30 s và chấm 10 s. Không lấy NMSE D/E khoảng 0,05 so với B khoảng 0,91 để tuyên bố thắng SonicMaster.
4. **Các stress suite không luôn tách một yếu tố:** comment nguồn nói thay từng yếu tố, nhưng một số regime đồng thời thay severity và B/order. So arm trên cùng case vẫn hợp lệ; so hai regime không luôn là hiệu ứng nhân quả của một biến duy nhất.
5. **Ngân sách và kiến trúc:** 600 update/arm, trọng số .25/.25 cố định; không có bằng chứng đây là cấu hình tối ưu hoặc đã hội tụ. Multiscale nhiều tham số hơn dilated; không phải so sánh cân bằng FLOPs.
6. **Rollout train/eval:** endpoint loss train dùng 2 bước, evaluation dùng 8 bước. Đây là khác biệt cấu hình cần xem xét, chưa chứng minh là nguyên nhân thất bại.
7. **Chuẩn hóa train/eval khác nhau:** normloss và transport train chặn năng lượng tham chiếu ở 10⁻³, còn NMSE đánh giá dùng sàn 10⁻⁸. Điều đó tạo trọng số tương đối khác trên tín hiệu năng lượng thấp. Nó là một giả thuyết chẩn đoán đáng kiểm tra, không phải nguyên nhân đã được xác nhận của song_009/seed 928.
8. **Baseline:** COPY/DSP là đối chứng cơ bản, không phải tập baseline restoration mạnh đầy đủ. Không có listening/PQ/FAD trong D/E.

## 9. Chuỗi D027 hiện đã cho biết điều gì?

| Benchmark | Tình trạng artifact | Kết luận cần giữ |
|---|---|---|
| A | Có report FULL | Kiểm tra quartet/giao hoán và control; consistency không tự bảo đảm sửa đúng |
| B | Có report FULL | Pipeline SonicMaster thực có vấn đề fidelity/quan hệ biến đổi trong phép thử; velocity còn hạn chế sai phân |
| C | Có report FULL + 12 weights | Pilot học được nhưng ID chưa vượt FM; identity/spectral còn lỗi |
| D | Có report FULL, nguồn C đúng | Mean thuận lợi nhưng phụ thuộc nội dung/seed; identity ít sai hơn song chưa giữ nguyên |
| E | Có report FULL + 12 weights | Không lặp lại lợi ích NMSE của IFM so FM qua backbone |
| F | Có report FULL + 12 weights | Toy ảnh có lợi ích so FM; ENDPOINT cho kết quả gần IFM ở nhiều nhóm và identity còn xấu |

**Sáu notebook đã có báo cáo. Điều đó hoàn tất lượt sàng lọc V1, không đồng nghĩa phương pháp đã đạt tiêu chí paper hoặc thắng SonicMaster.** Các kết quả âm giúp loại bỏ một kết luận quá sớm: chỉ thêm hai penalty hiện tại chưa tạo ra lợi ích khôi phục tổng quát, ổn định.

Phát hiện có ích để định hướng tiếp là khoảng cách giữa ba yêu cầu: giữ quan hệ biến đổi, khôi phục đúng mục tiêu và giữ nguyên nội dung không cần sửa. Chưa có một arm hiện tại đáp ứng tốt đồng thời cả ba.

## 10. Quyết định tiếp theo

**Giữ D027 V1 làm mốc, không thay loss/seed/data bên trong run đã hoàn tất để tìm kết quả thuận lợi. Không cần chạy lại D/E vì audit không tìm thấy lỗi vận hành.**

Nếu chuyển sang nghiên cứu V2, ưu tiên một phép thử nhỏ, có tiêu chí khóa trước:

- Đo riêng hành vi identity, tín hiệu ít lỗi và nhiều dải năng lượng. Kiểm tra output bias, mức năng lượng residual và ảnh hưởng sàn chuẩn hóa trước khi tăng quy mô.
- Nghiên cứu cơ chế giữ nguyên điểm cố định và giới hạn thay đổi ngoài mục tiêu; yêu cầu có tác động đo được vượt FM/ENDPOINT trong cả hai backbone, không chỉ giảm consistency metric.
- Dùng đầy đủ factorial, nhiều seed hơn khi ngân sách cho phép; báo cáo theo bài/family, NMSE/MSE/metric phổ/loudness và harm. Không chọn metric hoặc seed sau khi nhìn kết quả để định nghĩa thành công.
- Chỉ mở rộng sang pipeline SonicMaster native sau khi pilot vượt các tiêu chí đã định. Khi đó cần một protocol đối sánh cùng dữ liệu, sample rate/context và đánh giá cảm nhận phù hợp.
- Mọi notebook dài tiếp theo vẫn mặc định resume: đơn vị atomic có hash, state huấn luyện/RNG, backup ngoài session và tiến trình rõ ràng; dữ liệu input có thể đã được Kaggle giải nén nên không phụ thuộc tên ZIP.

Đây là hướng kiểm chứng tiếp được đề xuất, chưa phải notebook V2 đã tạo hoặc đã chạy. Chưa có cơ sở gán phần trăm tiến độ đến paper hay cam kết hạng công bố từ các kết quả này.

## 11. Tái lập và định danh

Gói bổ sung gồm report nguồn D/E/C, notebook D/E và mã nguồn trích, script audit, thống kê theo bài/seed, bảng factorial, hình tổng hợp và hướng dẫn chạy lại hậu phân tích. Các ZIP nguồn được giữ nguyên byte; chỉ tên bên trong gói được làm rõ theo study.

- D source ZIP SHA256: `dfd20ceab019eef564769d63db03d45e49fb81a1ff335ab71e5b4d159254921b`.
- E source ZIP SHA256: `7e3b174ae0f848f0cc88d1cb3ad2f266e14f514d81da633ef0f003ed4cb224f8`.
- D run identity: `87f20f7cc3d408f893479967a9d0d5c4d0c7f9565dbceae3724907b9de56c83a`.
- E run identity: `1513f79b45d193daa8d5805680eb46f544443622706a0f7219e24090c2007ede`.
- D/E case plan: `557d01ba2b80fda723c3607ff42fe8ced21aa8e088d46f52cb4e0fb5d2a87b63`.

Bootstrap mới: 20.000 lần, seed gốc 20261214, interval percentile 95%; lấy trung bình family/seed trong bài cho content bootstrap; độ nhạy crossed lấy mẫu lại bài và seed đối sánh. Tất cả là thăm dò, chưa hiệu chỉnh multiple comparisons. CSV gốc của notebook vẫn được giữ riêng với các bảng bổ sung.

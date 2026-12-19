# D027C và D027F — Đánh giá kết quả FULL

Ngày phân tích: 14/12/2026, giờ Việt Nam.

## Kết luận nghiên cứu

**Cả D027C và D027F đã hoàn tất FULL, có đủ trọng số cuối cùng và báo cáo nhất quán. D027C đủ bộ artifact để chuyển sang D027D bằng các trọng số đã khóa.**

Về phương pháp, kết quả hiện tại chưa chứng minh IFM cải thiện khôi phục âm thanh so với FM. C cho tín hiệu cải thiện tính nhất quán và giảm mức chỉnh sai trên đầu vào sạch, nhưng vẫn không giữ nguyên được tín hiệu sạch. F cải thiện NMSE trung bình so với FM trên sáu nhóm đầu vào suy giảm, song ENDPOINT đã đạt gần như cùng mức khôi phục. Đóng góp thêm của transport nhỏ, phụ thuộc phép thử và seed. Khả năng giữ nguyên đầu vào sạch là điểm yếu chung chưa giải quyết.

Đề xuất: giữ nguyên C V1, chạy D027D để hoàn tất đánh giá đã định trước; xem B như bước kiểm tra liên hệ với SonicMaster thực. Nếu E chưa chạy, ưu tiên D/B trước khi mở rộng huấn luyện. Những sửa đổi về identity, loss hoặc toán tử ảnh nên tạo một phiên bản nghiên cứu mới, không trộn với kết quả V1.

## Nguồn

- D027C.zip.
- D027F.zip.
- Notebook C, notebook D, notebook F.

Đây là hậu phân tích các báo cáo đã gửi. Không huấn luyện lại, không chọn lại seed, không chạy thêm inference âm thanh/ảnh, không sửa các archive hay notebook nguồn. Các bảng bootstrap bổ sung được đánh dấu riêng với bảng gốc.

## 1. Mức độ hoàn tất và kiểm tra kỹ thuật

| Hạng mục | D027C | D027F |
|---|---:|---:|
| Chế độ | FULL | FULL |
| Miền | Âm thanh stereo | Ảnh digits 8×8 |
| Thiết bị ghi trong report | CUDA | CPU |
| Nhánh học | FM, ENDPOINT, TRANSPORT, IFM | Cùng bốn nhánh |
| Seed mỗi nhánh | 927, 928, 929 | 927, 928, 929 |
| Số bước mỗi model | 600 | 400 |
| Tổng dòng lịch sử train | 7.200 | 4.800 |
| Trọng số cuối cùng | 12 | 12 |
| Nội dung được đánh giá | 10 bài calibration | 24 ảnh validation |
| Regime được đánh giá | ID, identity | 7 regime |
| Case | 80 | 672 |
| Dòng metric | 1.120 | 9.408 |

Cả hai archive có CRC hợp lệ; hash run identity, case plan và manifest khớp nhau; toàn bộ 24 SHA256 trọng số khớp manifest. Mỗi model có đủ bước train liên tiếp; không có duplicate case/arm/seed, thiếu tổ hợp hoặc infinity. Mean được tính lại khớp các bảng gốc trong sai số số thực. Các ô trống edit_error/correction_fraction chỉ thuộc nhóm identity theo công thức đã định.

Kiểm tra bổ sung đọc metadata serializer và storage float32 bằng NumPy, với danh sách serializer được phép cố định. Toàn bộ tensor hữu hạn, đúng tên và kích thước theo kiến trúc trong mã nguồn; payload identity/arm/seed/step khớp manifest. Số phần tử tensor gồm cả buffer: C 88.384, F 86.641. Phân tích này không chạy torch.load hoặc strict load_state_dict vì runtime phân tích hiện không có PyTorch; vì vậy không thay cho kiểm tra tải model và inference thật trên Kaggle.

Fit/cal/val của C tách rời nhau. Các trường hợp C được chấm đúng trên 10 bài calibration, không phải 12 bài validation của D. Với F, dữ liệu digits có sẵn tại runtime cho phép tái lập hash ảnh và split: toàn bộ 672 x0 hash khớp các mảng ảnh chuẩn hóa thực tế. Điều này không làm tăng số nội dung độc lập: vẫn chỉ 24 ảnh được đánh giá.

Report không chứa bằng chứng độc lập rằng mọi checkpoint đã được xác nhận lưu từ xa. Trạng thái COMPLETE và các trọng số đã gửi xác nhận artifact đã hoàn thành, không thay cho log cloud_verified/commit backup.

## 2. Bốn nhánh đang kiểm tra điều gì?

| Nhánh | Mục tiêu học |
|---|---|
| FM | Flow-matching cơ sở |
| ENDPOINT | FM + 0,25 × lỗi rollout endpoint |
| TRANSPORT | FM + 0,25 × lỗi transport trên cặp tương thích |
| IFM | FM + cả hai thành phần trên |

Mã nguồn dùng cùng kiến trúc, dữ liệu sinh theo seed/step, optimizer, số bước và các lượt forward cho bốn nhánh. Số cặp đủ điều kiện transport khớp giữa các nhánh ở từng seed/step. Công thức loss tái tính từ training_history khớp trong sai số float. Đây là thiết kế đối sánh phù hợp để hỏi thành phần bổ sung đem lại gì trong thí nghiệm hiện tại.

So sánh IFM với FM đánh giá toàn bộ mục tiêu bổ sung. So sánh IFM với ENDPOINT mới trả lời phần transport có lợi ích thêm ngoài supervision endpoint hay không. Các mục tiêu tổng có trọng số khác nhau nên không dùng total loss nhỏ hơn giữa hai nhánh để tuyên bố nhánh đó tốt hơn.

## 3. D027C: khôi phục ID chưa tốt hơn FM, identity ít sai hơn nhưng chưa đạt

### Bảng chính

NMSE thấp hơn là tốt hơn. Harm là tiêu chí của notebook: NMSE của case lớn hơn 1,1 lần NMSE của COPY cộng 5×10⁻⁷.

| Phương pháp | ID NMSE | ID harm | Identity NMSE | Identity harm |
|---|---:|---:|---:|---:|
| COPY | 0,078023 | 0/40 | 0 | 0/40 |
| DSP_FIXED | 0,067235 | 0/40 | 0,050028 | 20/40 |
| FM | 0,064795 | 41/120 | 0,023899 | 120/120 |
| ENDPOINT | 0,065035 | 40/120 | 0,022079 | 120/120 |
| TRANSPORT | 0,065292 | 40/120 | 0,021993 | 120/120 |
| IFM | 0,065078 | 39/120 | 0,020728 | 120/120 |

Đối chứng có 40 case mỗi regime; mỗi nhánh học có cùng 40 case × 3 seed. Các mẫu số 120 không phải 120 bài nhạc độc lập.

IFM có ID NMSE cao hơn FM khoảng 0,436%, và cao hơn ENDPOINT khoảng 0,065%. Chênh lệch nhỏ, khoảng bootstrap đi qua 0; không có bằng chứng cải thiện khôi phục ID. IFM chỉ có NMSE ID tốt hơn FM ở một trong ba seed. MRSTFT spectral convergence của IFM gần hòa FM; LUFS error cao hơn khoảng 2,55%.

Ở identity, IFM giảm NMSE 13,27% so với FM và 6,12% so với ENDPOINT, cùng chiều trong cả ba seed. Đây là tín hiệu có ích về giảm mức chỉnh sai. Nhưng cả bốn nhánh học vẫn vượt ngưỡng harm ở mọi case identity. Khi COPY có lỗi bằng 0, tiêu chí harm rất nhạy; 100% theo tiêu chí này không có nghĩa 100% âm thanh không thể nghe, nhưng xác nhận yêu cầu giữ nguyên đầu vào sạch chưa được đáp ứng.

Generator train vốn đã chọn severity=0 với xác suất 10%. Vì vậy lỗi identity không thể giải thích đơn giản rằng mô hình chưa từng được học đầu vào sạch. Kết quả cho thấy cấu hình hiện tại chưa học được hành vi giữ nguyên đủ tốt trên các nội dung được chấm.

### Lỗi spectral bị che bởi trung bình gộp

| Spectral ID | Mean NMSE |
|---|---:|
| COPY | 0,004436 |
| DSP_FIXED | 0,001235 |
| FM | 0,017900 |
| ENDPOINT | 0,017084 |
| TRANSPORT | 0,017488 |
| IFM | 0,016559 |

Tất cả các nhánh học gây harm cho toàn bộ 10 spectral case ở cả ba seed. IFM ít lỗi hơn FM trên họ này, nhưng vẫn có lỗi khoảng 3,73 lần COPY. ID harm của IFM phân bố: spectral 30/30, width 8/30, compression 1/30, clipping 0/30.

Mean NMSE của IFM thấp hơn COPY 16,59% khi gộp toàn bộ ID, nhưng không được suy ra cải thiện đồng đều. Tương tự, IFM mean edit_error=3,7685 và correction_fraction=−2,8014 vẫn có thể cùng xuất hiện với mean NMSE tốt hơn COPY. Mean của các tỷ lệ trên từng case và tỷ lệ của các mean là hai đại lượng khác nhau. Case có suy giảm ban đầu rất nhỏ sẽ nhạy với thay đổi thừa; ví dụ song_050/spectral, seed 928, IFM có NMSE khoảng 0,019487 so với COPY 0,0002264.

Nguồn: calibration_summary, calibration_by_family, calibration_case_metrics, calibration_by_seed.

### Transport có tác động lên consistency

Trong nhóm ID giao hoán, nơi quan hệ transport phù hợp:

| Metric | FM | IFM |
|---|---:|---:|
| protected_drift | 0,00157530 | 0,00056935 |
| NMSE khôi phục | 0,069814 | 0,070744 |

Consistency error giảm 63,86%, trong khi NMSE tăng nhẹ. Khi gộp toàn bộ ID, drift giảm 9,55%. Identity drift giảm 70,82% so với FM. Kết quả này tiếp nối bài học từ A: cải thiện quan hệ biến đổi không tự động cải thiện chất lượng khôi phục.

Nguồn: calibration_by_commutation và bảng đối chiếu bổ sung.

## 4. D027F: cải thiện so với FM, nhưng ENDPOINT gần như đạt cùng kết quả

F là thí nghiệm huấn luyện từ đầu trên ảnh digits 8×8. Nó kiểm tra cơ chế trong một miền đồ chơi khác, không chuyển trọng số model âm thanh sang ảnh và không chứng minh chất lượng âm thanh.

### NMSE theo nhóm

Hai cột phần trăm là mức giảm NMSE của IFM so với đối chứng; số âm nghĩa là IFM kém hơn.

| Regime | FM | ENDPOINT | IFM | IFM so FM | IFM so ENDPOINT |
|---|---:|---:|---:|---:|---:|
| ID | 0,035800 | 0,034498 | 0,034459 | +3,746% | +0,115% |
| severity | 0,140625 | 0,134201 | 0,134414 | +4,417% | −0,159% |
| composition | 0,054562 | 0,051130 | 0,051053 | +6,432% | +0,151% |
| operator | 0,059340 | 0,057915 | 0,057994 | +2,270% | −0,136% |
| order | 0,051524 | 0,047360 | 0,047332 | +8,136% | +0,059% |
| nuisance | 0,081356 | 0,078873 | 0,078151 | +3,940% | +0,915% |
| identity | 0,042381 | 0,045045 | 0,045182 | −6,610% | −0,306% |

IFM cải thiện mean NMSE so với FM ở sáu nhóm có suy giảm. Nhưng ENDPOINT đạt gần như cùng mức NMSE; so trực tiếp với ENDPOINT, phần lớn chênh lệch chỉ khoảng 0,06–0,16% và đổi dấu theo nhóm. Không nên quy toàn bộ mức cải thiện IFM–FM cho transport hoặc gọi một tỷ lệ số học là phần trăm đóng góp nhân quả.

Nuisance cho phần tăng thêm rõ nhất so với ENDPOINT: giảm khoảng 0,915% NMSE, cùng chiều ở cả ba seed. Đó vẫn là hiệu ứng nhỏ trên phép thử tổng hợp cụ thể. TRANSPORT đơn lẻ cũng không tạo ra cải thiện chất lượng rộng: ở nhiều nhóm NMSE gần FM hoặc kém hơn.

Nguồn: validation_summary, validation_by_seed; các contrast bổ sung.

### Trung bình có thể che bất ổn giữa seed

Với operator, đặt Δ=NMSE_FM−NMSE_IFM:

| Seed | Δ NMSE | Diễn giải |
|---|---:|---|
| 927 | −0,000963 | IFM kém FM |
| 928 | +0,005994 | IFM tốt hơn FM |
| 929 | −0,000990 | IFM kém FM |

Lợi ích trung bình operator được kéo bởi seed 928. Bootstrap gốc lấy trung bình ba seed rồi chỉ resample ảnh, nên khoảng dương của nó không chứng minh hiệu ứng ổn định qua seed. Khi bổ sung phân tích nhạy cảm resample cả nội dung và seed đối sánh, khoảng của operator IFM–FM đi qua 0.

Không chọn seed 928 riêng để đại diện phương pháp. Cần giữ báo cáo cả ba seed và nguyên thiết kế đánh giá.

### Identity và harm vẫn thất bại

Ở identity, IFM tăng NMSE 6,61% so với FM, cùng chiều bất lợi trong cả ba seed. Mọi nhánh học gây harm cho cả 96 case identity ở cả ba seed: 288/288 lượt case–seed. IFM identity NMSE trong các lượt này nằm khoảng 0,00887–0,11227, median khoảng 0,04004.

Đồng thời, IFM lại giảm identity protected_drift khoảng 15,86% so với FM. Đây là một ví dụ khác về consistency tốt hơn đi cùng khôi phục sai hơn.

Ở ID có suy giảm, harm tăng từ 58/288 của FM lên 65/288 của IFM, dù NMSE trung bình giảm. Vì vậy, bảng khôi phục cần luôn đi cùng harm và identity.

Nguồn: validation_case_metrics, validation_by_family, validation_summary.

## 5. Giới hạn thiết kế F cần ghi rõ

### Tập đánh giá nhỏ và không cân bằng đầy đủ

Manifest có 360 ảnh validation, nhưng notebook cố định chọn 24 ID đầu tiên sau khi sắp xếp để đánh giá. Tập này có số ảnh theo chữ số: 0:3, 1:2, 2:1, 3:3, 4:3, 5:2, 6:4, 7:3, 8:3; không có số 9. Đây không phải lỗi train hay một bài phân loại, nhưng phạm vi nội dung còn hẹp. 672 biến thể không thay thế được việc mở rộng ảnh gốc độc lập.

### Nuisance là đảo dấu số học

B của F nuisance là x→−x. Nó khác phép đảo màu 1−x. Ảnh train và các biến đổi train hiện không âm; nuisance đưa đầu vào sang miền giá trị âm. Vì vậy đây là phép thử ngoại suy số học của hàm, không phải bằng chứng chịu được thay đổi ảnh tự nhiên.

Ở nuisance, IFM có NMSE tốt hơn FM 3,94% nhưng protected_drift lại cao hơn 2,38% (0,049571 so với 0,048421). So với ENDPOINT, IFM giảm drift; đối chứng phải luôn được nói rõ.

### Alternative clipping chưa tạo được phép thử khác trên ảnh này

Trong generator dùng chung, alternative clipping chỉ thay đổi ngưỡng âm. Ảnh operator của F không âm, nên thay đổi này không tác động. Cả 24 operator/clipping base-output hash đều bằng clipping danh định ở severity=0,65.

Một phần tư nhóm operator do đó chưa thật sự kiểm tra một dạng clipping khác đang hoạt động. Đây là giới hạn của định nghĩa phép thử V1, không phải lỗi notebook dừng. Nếu thay toán tử, cần định nghĩa trước phép biến đổi có tác động trên dữ liệu ảnh này, rồi dùng version/identity mới.

Các vấn đề nhiều yếu tố cùng thay đổi giữa regime đã phát hiện ở D027A vẫn áp dụng: so các phương pháp trên cùng stress suite hợp lệ, nhưng chênh lệch giữa suite không luôn tách riêng tác động một yếu tố.

Nguồn: get_sample, apply_a, regime_params, đoạn chọn val_tracks[:24] trong notebook F; audit và kiểm tra hash ảnh thực tế.

## 6. Thống kê bổ sung: phương pháp và giới hạn

Mọi contrast ghép cùng case và seed huấn luyện. Bốn family được lấy trung bình trong từng nội dung/seed. Sau đó tính:

1. Content bootstrap: lấy trung bình ba seed đã chạy rồi resample 10 track C hoặc 24 ảnh F; 20.000 lần.
2. Crossed sensitivity: resample nội dung và chỉ số seed đối sánh độc lập, giữ ghép cặp các phương pháp.

Các khoảng là percentile 95%, thăm dò, chưa hiệu chỉnh nhiều so sánh. Chỉ có ba seed nên cách thứ hai là kiểm tra độ nhạy, không thay thế thêm các lần train độc lập. Các khoảng harm suy biến không chứng minh đã biết chính xác tỷ lệ harm quần thể.

Một số contrast quan trọng, Δ=đối chứng−IFM; số dương có lợi cho IFM:

| Thí nghiệm | So sánh | Δ NMSE | Content CI 95% | Crossed sensitivity CI |
|---|---|---:|---|---|
| C ID | FM−IFM | −0,000282 | [−0,000780; +0,000240] | [−0,001170; +0,000953] |
| C ID | ENDPOINT−IFM | −0,000042 | [−0,000232; +0,000171] | [−0,000607; +0,000811] |
| C identity | ENDPOINT−IFM | +0,001351 | [+0,001179; +0,001555] | [+0,000813; +0,002243] |
| F operator | FM−IFM | +0,001347 | [+0,001015; +0,001694] | [−0,001262; +0,005947] |
| F nuisance | ENDPOINT−IFM | +0,000722 | [+0,000701; +0,000743] | [+0,000166; +0,001029] |
| F identity | FM−IFM | −0,002801 | [−0,003300; −0,002318] | [−0,003495; −0,001977] |

Tương tác factorial riêng được tính FM+IFM−ENDPOINT−TRANSPORT. Số âm cho thấy tương tác bổ sung có lợi trên thang metric, nhưng không đồng nghĩa IFM tốt hơn FM về chất lượng tuyệt đối. Tất cả định nghĩa và seed resampling có trong script và metadata bổ sung.

## 7. Lịch sử train nói được gì?

Các loss hữu hạn và có tín hiệu học; không thấy dấu hiệu report bị ngắt hoặc gradient gây NaN trong các dòng được ghi. Tuy nhiên, train loss thay đổi trên các batch sinh mới theo từng bước; không có chuỗi đánh giá checkpoint trên cùng calibration để kết luận đã hội tụ hay chỉ cần tăng bước sẽ sửa được lỗi identity/spectral.

Ở 100 bước cuối của IFM, trung bình trên ba seed:

| Thành phần | C | F |
|---|---:|---:|
| FM loss | 0,047923 | 0,023309 |
| Endpoint loss trước hệ số | 0,055293 | 0,033490 |
| Transport loss trước hệ số | 0,000597 | 0,000339 |
| 0,25×transport / FM | Khoảng 0,312% | Khoảng 0,364% |

Transport có giá trị loss nhỏ hơn đáng kể trong phép cộng mục tiêu hiện tại. Đây là số đo scalar, không phải norm gradient. Chưa đủ căn cứ để tự động tăng hệ số transport; trước một bản mới cần kiểm tra ảnh hưởng gradient, cân bằng mục tiêu và đánh đổi identity bằng thí nghiệm đối sánh.

## 8. Cách tiếp tục D027D từ gói C này

### Dữ liệu cần gắn

- Restoration64 đúng bộ đang dùng ở C.
- Output D027C FULL vừa gửi, bao gồm D027C_models_manifest.json và thư mục training_parts chứa 12 file final.pt.

Khi Kaggle giải nén archive trong dataset, D tìm manifest đệ quy; không yêu cầu còn file .zip. Tên dataset không phải khóa nhận dạng. Cần giữ nguyên quan hệ giữa manifest và training_parts trong cùng thư mục gốc sau giải nén.

Nếu input vẫn là archive được giữ nguyên tên D027C.zip, bộ tìm tự động V1 không dò tên này: nó dò final_reports.zip hoặc D027C*Reports.zip. Trong trường hợp đó, đặt SOURCE_OVERRIDE bằng đường dẫn thực tới D027C.zip. Nhánh override hỗ trợ archive này. Không cần đổi CODE_SHA hay sửa checkpoint.

Đã chạy riêng hàm resolve_source của notebook D với hai cách: thư mục giải nén và override trỏ archive D027C.zip. Cả hai nhận đúng manifest, đủ danh sách 12 model và cùng manifest SHA256. Thử này dùng dataset ID/phiên bản DSP do C khai báo để kiểm tra tương thích nguồn; môi trường Kaggle thật vẫn phải đi qua preflight.

### Cấu hình

- MODE='FULL', giữ SEEDS=[927,928,929], NFE=8 và thiết lập khoa học V1.
- D027D dùng trọng số cố định; không có lý do train lại C trước khi chạy D.
- Giữ RESUME_EXISTING=True và BACKUP_MODE='cloud' nếu muốn bảo vệ trước việc mất phiên.
- Internet bật cho dependency/backup; secret HF_CHECKPOINT_TOKEN có quyền ghi repo checkpoint riêng như thiết kế trước.
- Theo README, GPU cho D; D có thể dùng CPU nếu cấu hình rõ nhưng sẽ chậm hơn. Không thay thiết bị giữa cùng một run resume.
- D kiểm tra phiên bản DSP khớp C: numpy 2.1.3, scipy 1.16.3, soundfile 0.14.0. Không bỏ kiểm tra nếu mismatch; cần thống nhất môi trường để giữ phép tạo dữ liệu nhất quán.

D FULL dự kiến theo thiết kế có 336 case × 14 biến thể đối chứng/model-seed = 4.704 dòng metric. Mốc log nguồn là [SOURCE MODELS VERIFIED] 12; sau đó mới đến canary và đánh giá. D không cần D027F, ResearchBank hay Checkpoints_2.

SMOKE của D yêu cầu source C SMOKE, không dùng C FULL rồi chỉ đổi D sang SMOKE: manifest kiểm tra mode/seeds/steps. Vì gói hiện tại là C FULL, cấu hình tương ứng là D FULL với canary tích hợp trước lượt đánh giá.

## 9. Trạng thái quyết định nghiên cứu

| Câu hỏi | Đánh giá hiện tại |
|---|---|
| Đã có triển khai learned và trọng số thực chưa? | Có: 12 model audio C và 12 model image F |
| IFM đã hơn FM về khôi phục audio chưa? | Chưa; C ID chưa cải thiện và D chưa có report ở lần này |
| Transport có tác động đo được không? | Có, consistency thay đổi và C identity error giảm |
| Tín hiệu đó đủ cho phương pháp khôi phục tổng quát chưa? | Chưa; identity và một số family thất bại |
| F chứng minh chuyển miền của model âm thanh không? | Không; F là model khác huấn luyện lại trên digits |
| Gói C có đủ để đưa sang D? | Có về artifact/manifest; chạy preflight thật trên Kaggle vẫn cần thiết |
| Có nên chọn seed đẹp nhất hoặc bỏ identity không? | Không; giữ ba seed và các phép thử đã định trước |

Tín hiệu hợp lý để tiếp tục nghiên cứu là một regularizer cho quan hệ biến đổi với những đánh đổi cụ thể, không phải một kết luận đã thắng SonicMaster. Các model C/F chưa phải fine-tune SonicMaster và chưa có đối chiếu nghe/PQ/FAD/nhạc đầy đủ trong hai report này. Sau D, có thể thiết kế phiên bản mới tập trung vào khả năng xác định cần sửa bao nhiêu và khi nào không cần sửa, đồng thời kiểm tra đóng góp transport trước các đối chứng endpoint mạnh.

## 10. Định danh nguồn

- C ZIP SHA256: `75ba1cd5c6de8cd09304fbb24a1e94c247ddde80e5a98b15bce34f6d8d72adce`.
- C run identity: `77914f8a0a05342ed2259018e3a813a189c5783ddfdf08c608b5dec88566a0c5`.
- C model-manifest SHA256: `4bd29e77f2d0cc4352f615f8db3a5b328940a20d2bfe52780e01037df751a351`.
- F ZIP SHA256: `933bb8609c639d869007fb127d1aa7c48437ac055f16a18eb792b731f5a7c79f`.
- F run identity: `eb80af641452ab3bb1eac655c7f297573f65902afcd2947ea12048dcb35e13a0`.

Các checksum và provenance của gói phân tích được ghi trong analysis_manifest.json. Thống kê bổ sung không thay thế hay ghi đè bảng kết quả gốc.

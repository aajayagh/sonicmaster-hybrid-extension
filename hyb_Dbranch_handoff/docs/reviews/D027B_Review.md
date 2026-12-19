# D027B — Kiểm tra final report và ý nghĩa đối với hướng IFM

Ngày phân tích: 14/12/2026, giờ Việt Nam.

## Kết luận chính

**D027B hoàn tất FULL, có đủ dữ liệu và các kiểm tra model/hook đã qua trong lần chạy được báo cáo. Kết quả endpoint và trạng thái sau giải mã cho thấy vấn đề fidelity và bảo toàn quan hệ gain/đổi kênh trong phép thử này. Phần vận tốc sau giải mã cần được giới hạn cách diễn giải vì kiểm tra sai phân chưa ổn định ở một số trường hợp.**

Không cần bỏ kết quả B hoặc chạy lại toàn bộ chỉ để xác nhận hoàn tất. Giữ các kết quả endpoint/state, đánh dấu riêng độ tin cậy của velocity. B bổ sung bằng chứng về pipeline SonicMaster thực; nó chưa chứng minh IFM giải quyết được vấn đề đó. Bước learned tiếp theo vẫn là D027D với trọng số C đã khóa.

## Nguồn và thao tác đã thực hiện

- Báo cáo D027B người dùng gửi, tên upload final_reports(1).zip.
- Notebook D027B gốc.
- Đánh giá C/F đã có.

Phân tích đọc các CSV/JSON và mã nguồn, tính lại bảng, bổ sung phân phối, thống kê đối sánh theo bài và chẩn đoán độ ổn định sai phân. Không sửa báo cáo gốc, không huấn luyện, không chạy lại model hoặc inference. Archive không chứa waveform đầu ra, model binaries hoặc latent trace để kiểm chứng lại trực tiếp trong môi trường này.

## 1. Hoàn tất và tính nhất quán của báo cáo

| Hạng mục | Kết quả |
|---|---|
| Study/mode | D027B/FULL |
| Thiết bị ghi trong report | CUDA |
| Nội dung | 12 bài validation |
| Biến đổi được yêu cầu sửa | Spectral tổng hợp, severity=0,65 |
| Biến đổi cần giữ B | Gain 0,7; đổi hai kênh stereo |
| Case | 24 = 12 bài × 2 loại B |
| Endpoint rows | 72 = 24 case × 3 phương pháp |
| Geometry rows | 72 = 24 case × 3 mốc |
| Inference | 30 giây ở 44.100 Hz; chấm 10 giây giữa |
| Flow | 10 bước Euler, seed=0 |
| Mốc geometry | 0, 4, 9; endpoint cuối được ghi riêng |
| Test cuối | Report ghi test_used=false |

ZIP có CRC hợp lệ. Run identity canonical hash khớp COMPLETE, danh sách case đúng cấu hình, không có duplicate/missing combination hoặc infinity. Các bảng mean tính lại khớp sai số số thực. Những ô thiếu trong fd_refinement chỉ thuộc bước 0 và 9, vì mã nguồn chỉ tính kiểm tra nửa epsilon ở bước 4.

12 bài là số đơn vị nội dung dùng cho thống kê, không phải 72 dòng độc lập. Có 48 trajectory chính vì mỗi case chạy hai nhánh; ngoài ra có canary kiểm tra parity.

## 2. Model assets và hook parity

### Assets

Audit ghi đúng ba model với revision khóa:

| Thành phần | Repo | Revision |
|---|---|---|
| Codec Oobleck | stabilityai/stable-audio-open-1.0 | f21265c1e2710b3bd2386596943f0007f55f802e |
| SonicMaster | amaai-lab/SonicMaster | 93c7fa73c4dd446c9e656af34524b5f6a416afda |
| Text encoder T5 | google/flan-t5-large | 0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a |

Cả ba dùng pinned_metadata_verified_blobs: khôi phục mapping tên file từ metadata revision cố định và đối chiếu hash với Bank. T5 có cả spiece.model và tokenizer.json. Audit model và các SHA trong run identity thống nhất. Cơ chế giải quyết vấn đề Kaggle thiếu snapshot nhưng còn blobs đã đi qua được trong lần B này.

Model binaries không nằm trong report, nên phân tích hiện tại xác nhận tính nhất quán của audit đã ghi, không tự hash lại hàng GB model. Không suy ra mọi notebook/môi trường khác chắc chắn sẽ vượt qua preflight.

weights_audit có một missing key: text_encoder.encoder.embed_tokens.weight. Mã nguồn cho phép đúng alias này và kiểm tra embedding dùng chung. Report ghi t5_tied=true, không có unexpected keys. Vì vậy dòng missing này phù hợp với xử lý tied embedding, không phải bằng chứng T5 chưa được nạp.

### Hook parity

| Kiểm tra | Sai khác ghi nhận |
|---|---:|
| Traced flow so với inference không gắn hook | 0 |
| Dựng lại từng chuyển trạng thái Euler | 0 |

Điều này hỗ trợ rằng instrumentation không làm đổi kết quả trên ca canary đầu tiên và quy ước bước Euler được đọc đúng. Parity chỉ được chạy trên canary đầu, không đối chiếu độc lập toàn bộ 24 cặp. Nó cũng không kiểm tra chất lượng ước lượng derivative bằng sai phân ở phần sau.

Nguồn: model_assets_audit.json, weights_audit.json, hook_parity.json và các hàm verify_parity/traced_flow.

## 3. Endpoint: COPY tốt hơn trên fidelity của phép thử hiện tại

Ba phương pháp là:

- COPY: giữ nguyên đầu vào đã bị spectral degradation.
- VAE_RECON: encode/decode qua codec, chưa chạy flow.
- SONICMASTER_SPECIFIC_NEW: chạy SonicMaster với prompt phục hồi cân bằng tần số rồi decode.

Prompt cố định: “Restore natural brightness and frequency balance while preserving all other properties.” Các endpoint được chấm trực tiếp, không hard clipping trước metric.

### Kết quả theo B

| Phương pháp | B | Mean NMSE | Median NMSE | MRSTFT spectral convergence | LUFS error | Harm |
|---|---|---:|---:|---:|---:|---:|
| COPY | gain | 0,003728 | 0,003675 | 0,050052 | 0,130299 | 0/12 |
| VAE_RECON | gain | 0,179723 | 0,177967 | 0,259550 | 0,276150 | 12/12 |
| SonicMaster | gain | 1,153692 | 0,434430 | 0,682076 | 5,774591 | 12/12 |
| COPY | swap | 0,004366 | 0,004717 | 0,056441 | 0,144418 | 0/12 |
| VAE_RECON | swap | 0,182987 | 0,170912 | 0,256106 | 0,231193 | 12/12 |
| SonicMaster | swap | 0,674985 | 0,503519 | 0,654748 | 7,003969 | 12/12 |

Các metric trên thấp hơn là tốt hơn. Harm dùng tiêu chí của notebook: NMSE > 1,1×COPY NMSE + 5×10⁻⁷ cho từng case.

Trong cả 24 case, VAE có NMSE lớn hơn COPY; SonicMaster có NMSE lớn hơn VAE. SonicMaster cũng có MSE, MRSTFT spectral convergence và protected_drift lớn hơn VAE ở cả 24 case; LUFS error lớn hơn ở 23/24.

Mean gộp: COPY NMSE=0,004047, VAE=0,181355, SonicMaster=0,914338. SonicMaster mean MRSTFT=0,668412, LUFS error=6,389280.

Kết luận đúng phạm vi: với các đoạn nhạc, prompt và phép spectral tổng hợp này, mức thay đổi tạo bởi codec/pipeline lớn so với sai khác đầu vào–mục tiêu, và các metric fidelity sau flow kém hơn codec-only. Đây là một phép thử nhạy với việc sửa quá mức trên đầu vào có lỗi waveform tương đối thấp.

Không từ đó kết luận SonicMaster thua trên toàn bộ nhiệm vụ hoặc chất lượng nghe. NMSE samplewise nhạy với pha/căn chỉnh; report không có chẩn đoán căn chỉnh thời gian/pha, waveform nghe, PQ hoặc FAD. MRSTFT và loudness bổ sung bằng chứng tín hiệu đã thay đổi, nhưng không thay thế đánh giá cảm nhận.

Nguồn: endpoint_metrics.csv, endpoint_summary.csv; bảng endpoint_extended_summary bổ sung.

### Outlier và mẫu số nhỏ

song_009 có SonicMaster NMSE 9,371783 ở gain và 3,041517 ở swap, nhưng MSE tuyệt đối tương ứng chỉ khoảng 0,001866 và 0,001192. Hai case này đóng góp 56,57% tổng NMSE SonicMaster, cho thấy mean nhạy với mức năng lượng chuẩn hóa.

Median gộp SonicMaster là 0,498946. Khi tách song_009 ra để kiểm tra độ nhạy, mean SonicMaster còn 0,406593 ở gain và 0,459845 ở swap; thứ tự COPY < VAE < SonicMaster vẫn giữ. Các case gốc vẫn nằm trong điểm chính; bảng sensitivity không thay thế báo cáo chính.

edit_error rất lớn cũng chịu ảnh hưởng bởi lỗi đầu vào nhỏ. Ba COPY case chạm sàn mẫu số khiến edit_error<1: song_009/gain, song_009/swap, song_064/gain. Đó không phải việc COPY đã sửa được tín hiệu.

## 4. Độ lệch quan hệ biến đổi đã xuất hiện ở codec và cao hơn sau flow

Metric trạng thái là NMSE(D(h₁), B(D(h₀))), trong đó D là decoder, hai h thuộc hai trajectory của cặp input. Nó đo quan hệ biến đổi giữa đầu ra, không trực tiếp đo mọi thuộc tính âm nhạc được bảo vệ.

| B | Bước 0, codec | Bước 4 | Bước 9 | Endpoint cuối sau 10 cập nhật |
|---|---:|---:|---:|---:|
| Gain | 0,003687 | 0,133031 | 0,398310 | 0,451072 |
| Swap | 0,153366 | 0,180040 | 0,274837 | 0,330151 |

Bước 0 khớp chính xác protected_drift của VAE_RECON ở từng case. Bởi vậy một phần sai lệch đã hiện diện ngay sau encode/decode. Bước 9 và endpoint cuối có drift cao hơn bước 0 ở cả 24 case.

Bước 9 là trạng thái trước cập nhật Euler cuối, không phải endpoint hoàn tất. Các điểm không tăng đơn điệu ở mọi case: chẳng hạn chỉ 18/24 case tăng từ bước 9 tới endpoint. Bảng cũng chỉ đo một số mốc, không toàn bộ đường liên tục.

Đây là các phép decode trực tiếp, không phụ thuộc độ chính xác của ước lượng vận tốc bằng sai phân. Tuy nhiên, mẫu số chuẩn hóa dùng năng lượng của đầu ra tham chiếu B(D(h₀)) thay đổi giữa các trạng thái. Không được diễn giải tăng drift chuẩn hóa thành cùng tỷ lệ tăng sai khác waveform tuyệt đối.

### Không phân bổ lỗi VAE/flow theo tỷ lệ nhân quả

Gọi q là đầu ra codec-only, r là đầu ra cuối, x là mục tiêu:

\[
\|r-x\|^2=\|q-x\|^2+\|r-q\|^2+2\langle q-x,r-q\rangle.
\]

Hạng chéo ngăn việc lấy lỗi cuối trừ lỗi codec rồi gọi đó là phần lỗi riêng do flow. VAE_RECON là đối chứng codec-only; chưa chứng minh đó là một sàn lỗi không thể sửa. Kết quả quan sát là lỗi đã có ở codec và metric sau flow lớn hơn trong cohort này.

## 5. Vận tốc sau giải mã: có vấn đề độ ổn định phép đo

Notebook ước lượng vận tốc bằng sai phân trung tâm:

\[
\widehat u_\epsilon(h,v)=\frac{D(h+\epsilon v)-D(h-\epsilon v)}{2\epsilon}.
\]

Ở bước 4, nó tính lại với epsilon/2, rồi lưu NMSE giữa hai ước lượng. Nếu hai kết quả lệch lớn, chưa thể xem giá trị derivative ở bước epsilon ban đầu là đủ ổn định.

### Các kiểm tra nửa epsilon

Có 48 kiểm tra nhánh tại bước 4: 24 case × 2 nhánh.

| Thống kê | Refinement NMSE |
|---|---:|
| Mean | 0,158027 |
| Median | 0,000275 |
| Max | 1,108693 |

| Ngưỡng mô tả | Nhánh vượt ngưỡng | Case có ít nhất một nhánh vượt |
|---|---:|---:|
| 0,001 | 20/48 | 12/24 |
| 0,01 | 18/48 | 12/24 |
| 0,1 | 14/48 | 9/24 |
| 0,25 | 13/48 | 8/24 |

Các ngưỡng này được dùng để mô tả sau khi xem report, không phải tiêu chuẩn pass/fail được đăng ký trước. Việc còn lại nằm dưới một ngưỡng tại bước 4 cũng không xác nhận toàn bộ trajectory đã hội tụ số.

Một giá trị NMSE refinement=0,4 tương ứng khoảng 63% chênh lệch RMS tương đối nếu năng lượng tham chiếu không chạm sàn; không phải 40% sai số biên độ. Các giá trị epsilon ghi nhận nằm trong khoảng 0,001559–0,010555, không chạm clamp; lần kiểm tra thực sự dùng nửa kích thước bước.

**Điểm thiếu trong notebook B V1:** có ghi refinement nhưng không có tiêu chuẩn chặn/đánh dấu ước lượng không ổn định trước khi tổng hợp velocity. Canary chỉ chứng minh phép tính chạy và số hữu hạn, chưa chứng minh sai phân đủ chính xác. Các bước 0 và 9 không có refinement check.

Không nên dùng decoded_velocity_drift hiện tại làm bằng chứng định lượng chính về độ bất ổn của vector field. Chẳng hạn swap/step0 có mean khoảng 5,9456 nhưng median khoảng 0,8414 và max khoảng 60,9711; lại không có refinement tại bước đó.

Decoder được nạp bằng .float() trong mã nguồn, nên không có cơ sở quy lỗi cho FP16. Report thiếu năng lượng derivative thô và thông tin backend chi tiết; chưa phân biệt được ảnh hưởng độ cong tại bước sai phân, sai số số học hay điều kiện chuẩn hóa.

Nguồn: decoded_geometry.csv, decoded_velocity, geometry_case; các bảng chẩn đoán bổ sung.

## 6. Các giới hạn thiết kế khác

### Gain và swap dùng đoạn khác nhau

audio_window(track,j) khiến gain lấy context 9–39 giây và chấm 19–29 giây, còn swap lấy context 22–52 giây và chấm 32–42 giây. Trong mỗi case, các nhánh và phương pháp ghép đúng cùng đoạn. Nhưng chênh lệch giữa mean gain và swap không thể được quy riêng cho loại biến đổi B.

### Trajectory consistency chưa phải phép kiểm tra vector field đã cô lập

Hai input được encode và chạy trajectory riêng. So vận tốc sau decode dọc hai trajectory không đồng nghĩa đánh giá vector field tại hai trạng thái đã được đối sánh chính xác qua B. Codec và sai lệch trạng thái tích lũy cùng hiện diện. Không suy ra từ B một định lý về Jacobian latent hoặc tính equivariance toàn cục.

### Không xếp hạng IFM C với SonicMaster B bằng hai mean NMSE

| Thiết lập | B | C |
|---|---|---|
| Sample rate | 44.100 Hz | 22.050 Hz |
| Context/đoạn chấm | 30 s / 10 s giữa | Khoảng 1,486 s |
| Cohort chấm | 12 bài validation | 10 bài calibration |
| Nhiệm vụ | Một spectral probe, prompt ngôn ngữ | Bốn họ, nhãn family |
| Model | SonicMaster và codec pretrained | Model DCT nhỏ huấn luyện từ đầu |

Cùng dataset_id không làm hai protocol trở thành phép so sánh đối sánh. Không thể dùng 0,065 của C và 0,914 của B để tuyên bố IFM thắng SonicMaster.

## 7. Thống kê bổ sung

Các contrast ghép phương pháp trên cùng track/B. Với kết quả gộp, lấy trung bình hai case trong mỗi track rồi bootstrap 12 track, 20.000 lần. Khoảng percentile 95% là thăm dò, chưa hiệu chỉnh nhiều so sánh và chỉ điều kiện trên cấu hình prompt/model/seed hiện tại.

Trong bảng dưới, delta=phương pháp−đối chứng; số dương nghĩa là lỗi cao hơn.

| Contrast NMSE | Mean delta | CI 95% theo track |
|---|---:|---|
| VAE−COPY | +0,177308 | [+0,128000; +0,228735] |
| SonicMaster−VAE | +0,732983 | [+0,178665; +1,749972] |
| SonicMaster−COPY | +0,910291 | [+0,356792; +1,906999] |

Mean SonicMaster−VAE vẫn dương khi lần lượt bỏ bất kỳ một track, khoảng +0,238142 đến +0,798364. Điều này hỗ trợ tính nhất quán của hướng chênh lệch, dù độ lớn mean chịu ảnh hưởng outlier.

Các khoảng này không đo bất định qua nhiều prompt, nhiều seed inference hay nhiều phiên bản model. Cũng không chuyển thành kết luận về chất lượng nghe hoặc toàn bộ benchmark SonicMaster.

## 8. Quyết định và bước tiếp theo

| Phần kết quả | Cách sử dụng |
|---|---|
| Hoàn tất, asset audit, hook parity | Giữ làm bằng chứng vận hành của run này, với phạm vi canary đã nêu |
| Endpoint fidelity | Giữ, báo cáo mean/median, outlier sensitivity và phạm vi nhiệm vụ |
| Decoded-state drift | Giữ, phân biệt initial/step9/final, tránh phân bổ lỗi nhân quả |
| Decoded-velocity drift | Gắn cờ độ ổn định; chưa dùng làm hiệu ứng chính đã được xác nhận số |
| IFM tốt hơn SonicMaster | Chưa được kiểm tra trong B |

**Tiếp tục D027D với trọng số C đã khóa.** D dùng output C, không cần output B. Giữ đủ ba seed và các nhóm identity/spectral trong kết quả; không chọn lại seed hoặc chỉnh C rồi gọi lại cùng D là bằng chứng chưa sử dụng.

Nếu cần làm mạnh phần velocity, bắt đầu bằng một case ổn định và một case có refinement lớn, thay vì chạy lại toàn bộ B. Cần đo nhiều epsilon, đối chiếu Jacobian-vector product qua autodiff nếu decoder/backend hỗ trợ, ghi năng lượng derivative thô, precision flags và tiêu chuẩn ổn định trước khi chạy. Mọi bước geometry được dùng cho kết luận cần có kiểm tra thích hợp.

Không thể tạo các derivative mới từ report hiện có: final ZIP chỉ chứa scalar metric; per-case payload trong mã nguồn cũng không lưu h/v của trajectory. Muốn kiểm tra lại cần tái tạo các flow được chọn, trừ khi h/v đã được giữ ở nơi khác. Bản tiếp theo nên lưu các probe state/velocity nhỏ kèm hash và cơ chế resume, để đổi phép đo không buộc chạy lại flow.

Hiện A đã xác nhận cấu trúc toán tử; B nối vấn đề consistency/fidelity với SonicMaster thực; C/F cho thấy regularization tác động lên consistency nhưng lợi ích khôi phục và identity còn hạn chế. Hướng nghiên cứu có căn cứ là kết hợp yêu cầu bảo toàn quan hệ biến đổi với sửa đúng mục tiêu và giữ đầu vào sạch. Chưa có kết quả chứng minh hướng IFM hiện tại đã đáp ứng đồng thời các yêu cầu này.

## 9. Định danh

- Source ZIP SHA256: `bd4b3316b24e8170e1a944e770a0e90843da16daf3706e4195eaef871acc172d`.
- Run identity: `86344f6ed635be4a1a937b7a215431be7cb48bffe75fb85a15cd1361c8767a6a`.
- Dataset identity: `4ec4b99b22cfeac89a5317a360f3500923e59485d2690d42ef5ad7d228da13a6`.
- ResearchBank hash: `886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480`.

Gói bổ sung giữ nguyên report nguồn, notebook nguồn, các bảng hậu phân tích và script tái lập. Các kiểm tra độ nhạy và ngưỡng mô tả mới đều tách riêng khỏi số liệu gốc.

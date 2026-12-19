# D027A — Phân tích final report

Ngày phân tích: 14/12/2026 (Việt Nam).

## Kết luận

**D027A đã hoàn tất FULL, báo cáo nhất quán về số lượng và số liệu. Bộ kiểm tra phép biến đổi hoạt động đúng trong phạm vi các toán tử tổng hợp đã triển khai. Có thể tiếp tục D027C → D027D để kiểm tra phương pháp học.**

Kết quả quan trọng nhất là: tính nhất quán giữa hai phép biến đổi không đủ để chứng minh khôi phục đúng. DSP_FIXED đạt điểm nhất quán gần hoàn hảo trên đầu vào sạch nhưng vẫn làm xấu 24/48 trường hợp. IFM vì vậy phải được đánh giá đồng thời bằng độ chính xác khôi phục, khả năng giữ nguyên tín hiệu sạch, tỷ lệ gây hại và tính nhất quán.

D027A không huấn luyện IFM và không chạy SonicMaster. Báo cáo này chưa chứng minh IFM tốt hơn FM, chưa chứng minh thắng SonicMaster, và không xác lập tính mới hay khả năng được nhận bài.

## 1. Nguồn và phạm vi kiểm tra

- Báo cáo người dùng gửi: final_reports.zip.
- Mã nguồn đối chiếu: SonicMaster_D027A_IFM_DURABLE.ipynb.
- Thiết kế các bước kế tiếp: D027_IFM_README.md.

Phân tích này đọc các JSON/CSV thực tế, tính lại bảng tổng hợp và bổ sung thống kê từ các kết quả đã có. Không chạy lại xử lý âm thanh, không truy cập phiên Kaggle, không thay đổi báo cáo gốc hoặc notebook đã chạy.

| Hạng mục | Kết quả |
|---|---|
| Study, mode | D027A, FULL |
| Thiết bị ghi trong report | CPU |
| Số bài nhạc | 12 |
| Số họ biến đổi yêu cầu | 4: spectral, width, clipping, compression |
| Số nhóm phép thử | 7 |
| Số quartet | 336 = 12 × 4 × 7 |
| Số phương pháp đối chứng mỗi quartet | 3: COPY, DSP_FIXED, ORACLE_TARGET |
| Số dòng metric | 1.008 |
| Số đoạn âm thanh gốc phân biệt theo hash | 48 |
| Độ dài mỗi đoạn | 32.768 mẫu / 22.050 Hz, khoảng 1,486 giây |
| Test cuối cùng | Report ghi test_used=false; mã nguồn loại trừ waveform thuộc test |

CRC của ZIP hợp lệ. Không có khóa case/phương pháp/seed trùng, không thiếu tổ hợp và không có infinity. Các bảng mean tính lại khớp sai số dưới 5×10⁻¹⁶. Hash của case plan khớp run_identity; hash canonical JSON của run_identity khớp COMPLETE.identity. Các hash đầu vào và mục tiêu trùng nhau ở cả hai nhánh của 48 quartet identity, như thiết kế.

Những kiểm tra này xác nhận tính nhất quán nội bộ của báo cáo. Chưa thể kiểm chứng độc lập waveform gốc, mọi thao tác của phiên Kaggle, hay backup từ xa chỉ bằng gói ZIP này. COMPLETE không chứa bằng chứng cloud_verified; việc xác nhận backup cần log hoặc commit từ xa tương ứng.

## 2. Phép thử giao hoán: kiểm tra điều kiện áp dụng transport loss

Gọi A là phần biến đổi được yêu cầu sửa, B là biến đổi cần giữ. Hai thứ tự được so là A(B(x)) và B(A(x)). Trong notebook, AB nghĩa là áp dụng B trước rồi A; BA nghĩa là áp dụng A trước rồi B.

| Nhóm | Số quartet | Commutator NMSE |
|---|---:|---:|
| Giao hoán | 252/336 | Lớn nhất 4,3834×10⁻¹⁵ |
| Không giao hoán | 84/336 | Từ 0,0019755 đến 0,1299783 |

Toàn bộ spectral và width giao hoán với các B được dùng trong bộ này. Những trường hợp không giao hoán là clipping/compression kết hợp gain hoặc gain+swap. Đổi gain trước một phép clipping dùng ngưỡng cố định có thể làm thay đổi lượng tín hiệu bị cắt, nên hai thứ tự cho đầu ra khác nhau.

Kết quả xác nhận cấu trúc toán tử và luật chọn trường hợp được áp dụng transport loss. Nó không phải bằng chứng về một tính chất mới áp dụng cho mọi hệ thống phục hồi âm nhạc. Nguyên tắc giữ lại là: áp dụng quan hệ transport đã giả định cho các cặp tương thích; những cặp không tương thích cần được xử lý bằng mục tiêu giám sát được xác định đúng.

Nguồn: operator_algebra.csv, audit_case_audit.json; các hàm structurally_commutes và quartet trong notebook.

## 3. Đối chứng DSP_FIXED so với COPY

NMSE thấp hơn là tốt hơn. Tỷ lệ thay đổi dưới đây được tính trên mean NMSE của mỗi nhóm, không phải trung bình phần trăm của từng case. Harm dùng đúng công thức notebook: mean NMSE của phương pháp > 1,1 × mean NMSE của COPY + 5×10⁻⁷, xét riêng từng quartet.

| Nhóm | COPY NMSE | DSP_FIXED NMSE | Thay đổi so với COPY | Harm của DSP |
|---|---:|---:|---:|---:|
| ID | 0,063360 | 0,054695 | Giảm 13,68% | 0/48 |
| severity | 0,192547 | 0,183818 | Giảm 4,53% | 0/48 |
| composition | 0,099001 | 0,085541 | Giảm 13,60% | 0/48 |
| operator | 0,098820 | 0,115116 | **Tăng 16,49%** | **19/48** |
| order | 0,100287 | 0,086827 | Giảm 13,42% | 0/48 |
| nuisance | 0,100287 | 0,086827 | Giảm 13,42% | 0/48 |
| identity | 0 | 0,039818 | Tạo lỗi trên đầu vào sạch | **24/48** |

ID là cấu hình quen thuộc; severity dùng mức suy giảm mạnh hơn; composition kết hợp các B; operator dùng dạng A khác trong cùng họ; order đổi thứ tự; nuisance dùng B chưa xuất hiện ở train; identity đặt độ suy giảm của A bằng 0.

DSP_FIXED trong bộ này chỉ là nghịch đảo danh định với severity=0,5 cho spectral/width. Với clipping/compression, nó trả lại đầu vào. Do đó **168/336 dòng DSP trùng COPY**; đây không phải một hệ thống DSP khôi phục tổng quát hay một baseline mạnh cho declipping/decompression.

Ở operator/width, COPY có mean NMSE 0,005208, DSP tăng lên 0,069356; cả 12/12 trường hợp bị harm. Operator/spectral có 7/12 trường hợp harm. Ở identity, cả 12 spectral và 12 width bị harm, trong khi clipping/compression không bị harm vì DSP dùng COPY.

Nếu gộp tất cả case, mean NMSE của COPY khoảng 0,093472 và DSP khoảng 0,093234; kết quả gần hòa che khuất cải thiện ở một số nhóm và thất bại ở những nhóm khác. Cần tiếp tục báo cáo theo nhóm/họ biến đổi.

Nguồn: audit_summary.csv, audit_by_family.csv, audit_case_metrics.csv; fixed_dsp trong notebook.

## 4. Phát hiện quan trọng: consistency tốt vẫn có thể sửa sai

Trong mã nguồn, protected_drift = NMSE(p₁, B(p₀)). Nó kiểm tra hai đầu ra có giữ quan hệ biến đổi B hay không, chứ không trực tiếp đo mọi thuộc tính âm nhạc không được yêu cầu sửa.

| Identity | NMSE | protected_drift | Harm |
|---|---:|---:|---:|
| COPY | 0 | 0 | 0/48 |
| DSP_FIXED | 0,039818 | 2,4842×10⁻¹⁵ | 24/48 |

DSP có thể áp dụng sai cùng một cách trên cả hai nhánh và vẫn nhất quán với B. COPY cũng có thể đạt consistency bằng 0 trên cặp giao hoán nhưng giữ nguyên lỗi cần sửa. Trong phép thử BA, COPY thậm chí có protected_drift bằng 0 ở các trường hợp phi tuyến không giao hoán, vì nhánh thứ hai được tạo trực tiếp bằng B(y₀); điều đó không mâu thuẫn với commutator khác 0.

Vì vậy, kết quả IFM chỉ đáng chú ý nếu đồng thời cải thiện khôi phục, kiểm soát harm, giữ được đầu vào sạch và duy trì quan hệ biến đổi phù hợp. Chỉ giảm protected_drift không đủ. protected_gain_error_db cũng là sai số tỷ lệ gain giữa hai nhánh, không phải sai số loudness tuyệt đối của từng đầu ra.

ORACLE_TARGET trả đúng mục tiêu, nên mọi lỗi endpoint bằng 0 theo cách xây dựng. Đây là sanity check, không phải phương pháp có thể triển khai.

## 5. Ba chi tiết dễ hiểu nhầm trong báo cáo

### Bootstrap gốc trống

audit_paired_bootstrap.csv chỉ có header vì summarize() chỉ tạo so sánh khi có nhánh FM. D027A không có FM. Đây là thiếu một nhánh thống kê phù hợp cho A trong hàm xuất báo cáo chung, không phải dấu hiệu quá trình chạy bị dừng.

Tôi bổ sung DSP_FIXED so với COPY bằng bootstrap theo bài nhạc: lấy trung bình bốn family trong từng track, sau đó lấy mẫu lại 12 track có hoàn lại 20.000 lần, seed=20261214. Đặt Δ=NMSE_COPY−NMSE_DSP; số dương có lợi cho DSP. Kết quả này là hậu phân tích mới, không phải một phần của CSV gốc.

| Nhóm | Δ NMSE | Khoảng bootstrap 95% |
|---|---:|---:|
| ID | +0,008665 | [+0,004508; +0,013364] |
| severity | +0,008729 | [+0,006425; +0,011214] |
| composition | +0,013460 | [+0,009705; +0,017510] |
| operator | −0,016296 | [−0,022148; −0,010743] |
| order | +0,013460 | [+0,009741; +0,017569] |
| nuisance | +0,013460 | [+0,009756; +0,017519] |
| identity | −0,039818 | [−0,052376; −0,028476] |

Các khoảng này chỉ phản ánh biến thiên giữa 12 track trong thiết kế hiện tại, chưa hiệu chỉnh nhiều so sánh và không bao gồm bất định seed của mô hình học. Nếu harm giống nhau trên mọi track, bootstrap có thể cho khoảng suy biến; không được suy ra tỷ lệ harm quần thể được biết chính xác.

### COPY có edit_error nhỏ hơn 1

edit_error dùng tổng năng lượng lỗi đầu ra chia cho max(tổng năng lượng lỗi đầu vào, 10⁻⁷). Sáu case không phải identity thuộc song_009/spectral có năng lượng lỗi rất nhỏ, chạm sàn mẫu số. Bởi vậy COPY có edit_error nhỏ hơn 1 dù hoàn toàn không sửa tín hiệu. correction_fraction của COPY vẫn bằng 0.

Không diễn giải 1−edit_error như phần trăm khôi phục trên các case chạm sàn. edit_error và correction_fraction dùng công thức/chuẩn hóa khác nhau nên không luôn bù nhau thành 1. Nếu sửa định nghĩa metric trong tương lai, phải ghi version riêng hoặc hậu xử lý có nhãn rõ, không trộn với số V1.

### Seed=0 và ô trống identity

Seed=0 là nhãn của các đối chứng xác định; D027A không có sweep seed huấn luyện. Các ô thiếu của edit_error/correction_fraction thuộc 48 identity case × 3 phương pháp; lỗi đầu vào bằng 0 khiến tỷ lệ sửa lỗi không được định nghĩa. Các ô này không chứng minh lỗi chạy.

## 6. Cần sửa cách diễn giải “mỗi lần chỉ đổi một yếu tố”

Comment trong mã nguồn nói các regime chỉ đổi một yếu tố, nhưng regime_params không luôn làm vậy. Ví dụ với idx chẵn:

| Regime | Severity | B | Thứ tự | Dạng A khác |
|---|---:|---|---|---|
| ID | 0,35 | gain | AB | Không |
| operator | 0,65 | gain | AB | Có |
| composition | 0,65 | gain+swap | AB | Không |
| order | 0,65 | gain | BA | Không |
| nuisance | 0,65 | shift | AB | Không |

Với idx lẻ, ID dùng swap trong khi order dùng gain. Vì thế chênh lệch ID→operator/order không thể được quy hoàn toàn cho một yếu tố duy nhất.

**Các nhóm này vẫn hợp lệ như những bộ tình huống thử thách đã định trước. So sánh FM và IFM trên cùng chính xác các case vẫn có ý nghĩa.** Điều chưa đủ là một kết luận nhân quả tách riêng tác động của severity, thứ tự hay dạng toán tử.

Để làm ablation một yếu tố cho bài báo, cần thêm cặp đối chứng khớp track, crop, family, severity, B và các tham số khác, chỉ đổi yếu tố đang xét. Mọi thay đổi case generator phải dùng version/identity mới. Không cần bỏ hay chạy lại D027A V1 chỉ để xác nhận phép audit hiện tại đã hoàn thành.

Nguồn: regime_params, eval_plan và các A/B đã ghi trong audit_case_audit.json. Shared generator trong chuỗi có cùng giới hạn diễn giải; cần chú ý khi đọc D/E/F.

## 7. Bước nghiên cứu tiếp theo

1. **Ưu tiên D027C → D027D.** C huấn luyện FM, ENDPOINT, TRANSPORT, IFM trong thiết lập đối sánh; D dùng trọng số C cố định để đánh giá bộ stress test. Đây mới là nơi trả lời thành phần nào của phương pháp học có ích.
2. So IFM với cả FM và ENDPOINT để tách lợi ích transport khỏi lợi ích giám sát endpoint bổ sung. So TRANSPORT với FM và IFM với ENDPOINT theo từng family/regime, từng seed, identity và harm.
3. **D027B** nối nghiên cứu với trajectory của SonicMaster thực. D027A không tải model từ ResearchBank nên thành công của A chưa kiểm chứng các cổng tài nguyên/parity của B.
4. **D027E** kiểm tra hiệu ứng trên một kiến trúc nhỏ khác; ưu tiên sau khi C/D cho tín hiệu để sử dụng GPU hiệu quả.
5. **D027F** có thể chạy độc lập trên CPU trống. Đây là pilot ảnh digits 8×8, không phải bằng chứng tổng quát hóa sang ảnh tự nhiên hoặc speech.

Không đụng tập test cuối cùng để chọn loss/hyperparameter. Validation này đã được dùng trong các nghiên cứu trước; cần giữ cách gọi exploratory. A/C/D/E dùng các toán tử tổng hợp và đoạn nhạc ngắn; compression hiện là phép bão hòa mềm không có attack/release. Chưa có PQ/FAD, thử nghe, bài nhạc đầy đủ hoặc so sánh trực tiếp model IFM–SonicMaster trong A.

## 8. Định danh tái lập

- SHA256 báo cáo ZIP gốc: `aac846e4f1c4267b951afdfc88c148abdafa3535a7c16fe208b794032a3f586a`.
- Run identity: `49931cd9e8b837e2b006a1de9688d5ea15e5084a881ef41a0d3b56ccd6727332`.
- Code identifier: `9b5f4d0567bad57989b114b93bfc63a4001cfaf9341ea0ddcdb781782978f620`.
- Case-plan SHA256: `557d01ba2b80fda723c3607ff42fe8ced21aa8e088d46f52cb4e0fb5d2a87b63`.

Gói phân tích kèm theo giữ báo cáo nguồn, notebook nguồn, README gốc, hai bảng hậu phân tích, script tái lập thống kê và manifest. Không có trọng số IFM mới hoặc kết quả huấn luyện mới trong gói này.

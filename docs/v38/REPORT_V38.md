# Kết quả V38

Chưa có cấu hình V5 đủ điều kiện xác nhận độc lập. Qua 20 vòng xét 46 ứng viên, 29 đạt ngưỡng điểm, 5 vượt cận dưới SSIM ở cùng mức PQ, 0 đạt cả hai. [R35](SELF_REVIEW_R35.md) trượt clip, stereo và cận. Chưa chốt hoặc huấn luyện lại V5 cuối. [Bài hiện tại](paper/main.pdf) đã có R34. [Tự phản biện](SELF_REVIEW_MOMENT_DRAFT.md) dự đoán reject.

## R0 · Dữ liệu và nguồn chứng cứ

[Đã lập bản đồ](EVIDENCE_MAP.md) cho các phép so chính, tách sự kiện chạy khỏi số biến thể. Không xem Dev có gốc Official Test là nguồn hợp lệ cho quyết định V38. [Ảnh pool](pool_r0.csv) chưa cấp bất kỳ quyền đọc tạm nào. [Sổ phiên](LEASE.md) ghi riêng trường hợp trạng thái không rõ. Tại thời điểm R0 chưa có phép đo mới.

## R06 · Gate tuyệt đối và so sánh cùng PQ

**Cả sáu cấu hình mới đạt ngưỡng nhóm trên Val phát triển, không cấu hình nào vượt đối chứng đầy đủ tại cùng PQ theo tiêu chí đã đăng ký.** Không chọn ứng viên và không mở R3. [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r06/protocol.json) ở 320ae32 trước khi chạy, [phản biện](SELF_REVIEW_R06.md), [kết quả thô](../../artifacts/10_extension/v5/post_c3b/r06/result.json), [bảng chính](../../artifacts/10_extension/v5/post_c3b/r06/policies.csv).

### Đơn vị và đối chứng

Tái sử dụng đúng phép đo từng clip của 80 nguồn, 560 clip thuộc Val sạch. Không sinh tín hiệu mới. Luật t35k5 giữ EnvA0 κ=0,5 nếu u nhỏ hơn 0,35, còn lại dùng A0 gốc. t50 và t65 lần lượt dùng 0,50 và 0,65. k0 giữ M0, k10 dùng κ=1. Chỉ u của radar mù từ lượt suy luận đã đóng được dùng để định tuyến. Tất cả clip đều được chấm. Tên nhãn được mở ở bước đánh giá. Mỗi lượt bootstrap theo nguồn giữ đủ bảy biến thể. FAD dùng các embedding tương ứng thật rồi mới lấy hiệu ghép cặp.

| Luật | ΔPQ so A0 [KTC95] | SSIM | KL×1000 | FAD | Clip | Bright | Qua gate tuyệt đối |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | −0,04576 [−0,08143, −0,01634] | 0,78908 | 0,75479 | 0,07887 | +0,08409 | +0,06282 | Không |
| t35k0 | −0,02059 [−0,05338, 0,00511] | 0,77643 | 0,76231 | 0,07497 | −0,00365 | +0,04561 | Có |
| t50k0 | −0,03243 [−0,06631, −0,00541] | 0,78207 | 0,76146 | 0,07640 | −0,00372 | +0,05694 | Không |
| t65k0 | −0,03705 [−0,07158, −0,00884] | 0,78565 | 0,75675 | 0,07666 | −0,00404 | +0,05846 | Không |
| t35k5 | −0,02157 [−0,05486, 0,00444] | 0,77730 | 0,74444 | 0,07463 | −0,00356 | +0,02489 | Có |
| t35k10 | −0,02536 [−0,05963, 0,00115] | 0,77693 | 0,77810 | 0,07513 | −0,00354 | +0,00605 | Có |
| t50k5 | −0,03336 [−0,06761, −0,00582] | 0,78309 | 0,73894 | 0,07590 | −0,00360 | +0,03100 | Có |
| t50k10 | −0,03740 [−0,07266, −0,00938] | 0,78273 | 0,77233 | 0,07633 | −0,00354 | +0,00619 | Có |
| t65k5 | −0,03787 [−0,07320, −0,00946] | 0,78684 | 0,73266 | 0,07611 | −0,00377 | +0,03192 | Có |
| t65k10 | −0,04193 [−0,07839, −0,01270] | 0,78656 | 0,76662 | 0,07651 | −0,00363 | +0,00620 | Có |

t50k0 kiểm lại M2. Sai khác PQ so r05 là 4.65e-07, KL×1000 là 4.25e-07. Guard và FAD khớp. Không có thay đổi lớn hơn dung sai đã khóa. Gate gồm ΔPQ ≥ −0,05, ΔSSIM ≥ 0,12, KL không vượt 1,05 lần A0 và mọi guard đủ mẫu ≤ 0,05. Kết luận theo điểm, KTC của ΔPQ cả sáu luật còn bao gồm mức dưới −0,05.

### Đối chiếu tại cùng mức vận hành

| Luật | ΔSSIM so M1 [KTC95 có giao] | Lượt M1 | ΔSSIM so biên đầy đủ [KTC95 có giao] | Lượt đầy đủ | Cận dưới hiệu chỉnh |
| --- | ---: | ---: | ---: | ---: | ---: |
| t35k5 | +0,050608 [0,004672, 0,138606] | 9404 | +0,000310 [−0,001051, 0,009419] | 9859 | −2,000000 |
| t35k10 | +0,033580 [−0,000090, 0,124538] | 9639 | −0,002176 [−0,005630, −0,000100] | 9991 | −0,008141 |
| t50k5 | +0,008913 [0,001312, 0,077816] | 9907 | −0,000490 [−0,002493, 0,000802] | 10000 | −0,003257 |
| t50k10 | +0,003690 [−0,003287, 0,047698] | 9914 | −0,003107 [−0,005726, −0,001169] | 10000 | −0,006696 |
| t65k5 | +0,007237 [0,001905, 0,043520] | 9950 | +0,000753 [−0,000621, 0,001546] | 10000 | −0,001102 |
| t65k10 | +0,002086 [−0,002128, 0,016850] | 9290 | −0,001684 [−0,003604, −0,000026] | 10000 | −0,004201 |

Hỗn hợp được định nghĩa bằng xác suất chọn độc lập với đầu vào. Với mỗi điểm PQ, lấy SSIM kỳ vọng lớn nhất trên mọi dây cung hợp lệ. Không trộn waveform mới hoặc nội suy FAD. Mỗi cột số lượt có mẫu số 10.000. Biên đầy đủ có 11 điều khiển gồm cả phương án chỉ chuyển về A0. KTC có điều kiện là phân vị trên những lượt có miền chung. Cận quyết định dùng phân vị 0,025/6 sau khi đặt −2 cho lượt thiếu miền.

t50k5 có hiệu dương nếu chỉ so M1, nhưng so với biên đầy đủ, hiệu là −0,000490 [−0,002493, 0,000802]. t65k5 cho lợi thế điểm lớn nhất trên biên đầy đủ, song cận dưới −0,001102 không đạt. Không tuyên bố cải thiện chỉ từ việc qua ngưỡng. Tất cả luật ghép vẫn qua gate tuyệt đối trong 80 lần bỏ từng nguồn. Riêng t35k0 có tám lần đảo kết luận bright. Giữ nguyên mọi nguồn ở điểm chính.

### Tham số, số lần thử và chi phí

Trên lưới 3 × 3, PQ trung bình theo ngưỡng từ thấp đến cao là 7,62435, 7,61246, 7,60790. SSIM tương ứng là 0,77689, 0,78263, 0,78635. Theo κ từ 0 đến 1, SSIM biên là 0,78138, 0,78241, 0,78207. Đây là thống kê mô tả, không suy ra độ quan trọng ngoài lưới. Chi tiết mọi ô và phần tương tác ở trường importance. Đã ghi 1 vòng V38, 6 ứng viên và 2 đối chứng mới, thêm 9 mốc có trước. Không cộng các tổ hợp bootstrap thành biến thể.

[Chín phiên Kaggle](../../artifacts/10_extension/v5/post_c3b/r06/receipts.json) gồm tám phần lấy mẫu và một bộ gộp. Tổng thời gian bên trong worker là 337,17 giây, dùng 0 giờ GPU. Không cộng thời gian chờ, khởi tạo hay tải tệp. Không diễn giải số này thành thời gian chạy nối tiếp hoặc CPU core-hour. Đã thu đủ ba quyền tạm và kiểm HTTP 403. SHA-256 kết quả ff9e9f596ed2c1f1a796020e8195f5c47df770e0459d9f5987c6e75ccd6f3047.

## R07 · Kiểm thêm tín hiệu cấu trúc

**Cả bốn luật qua các ngưỡng điểm trên Val nhưng không luật nào hơn đối chứng đầy đủ tại cùng PQ.** Chưa có ứng viên xác nhận. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r07/protocol.json) được đẩy tại 802c331 trước phiên đầu. Xem [biên nhận](../../artifacts/10_extension/v5/post_c3b/r07/receipts.json), [kết quả](../../artifacts/10_extension/v5/post_c3b/r07/result.json), [53 hệ](../../artifacts/10_extension/v5/post_c3b/r07/policies.csv) và [phản biện](SELF_REVIEW_R07.md).

Trên cùng 80 nguồn Val, 560 clip, tính mới D = max(0, SSIM(X,M0) − SSIM(X,A0)) và P = D(1−u). Với pZk5, giữ EnvA0 κ=0,5 khi P ≥ Z/1000, ngược lại dùng A0 nguyên gốc. Không có nhãn hoặc bản sạch trong luật. Chỉ định tuyến không cần nhãn, A0 dùng prompt gốc. Đánh giá lại từ phép đo và embedding cũ của đầu ra đã chọn. Mỗi lượt bootstrap lấy nguyên nguồn, 10.000 lượt seed 42, hiệu FAD tính từ embedding gộp. Cùng luật thống kê r06, cận quyết định ở phân vị 0,025/4. Giữ là tỷ lệ không trả về A0. KTC so khớp là phân vị trên miền có giao.

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| p25k5 | 0.7946 | −0,040683 [−0,076006, −0,011656] | +0,005315 [+0,001178, +0,018239] | 9965 | −0,000159 [−0,001080, +0,000417] | 10000 | −0,001256 |
| p50k5 | 0.7446 | −0,036824 [−0,071955, −0,008513] | +0,007485 [+0,001596, +0,050698] | 9943 | −0,000531 [−0,002136, −0,000032] | 10000 | −0,002514 |
| p100k5 | 0.6643 | −0,028512 [−0,063555, −0,001552] | +0,021487 [−0,000471, +0,110740] | 9782 | −0,003121 [−0,007041, −0,001212] | 10000 | −0,008534 |
| p200k5 | 0.5357 | −0,008424 [−0,037979, +0,015050] | +0,089229 [+0,023928, +0,150642] | 7563 | −0,011850 [−0,018749, −0,003555] | 10000 | −0,020702 |

Không có lần bỏ nguồn nào làm bốn ứng viên trượt gate tuyệt đối. Tất cả bốn cận điều chỉnh âm, cả bốn hiệu điểm so biên đầy đủ âm. Ở ba ngưỡng đầu, t40k5 và t75k5 tạo thành cặp bao. Hai luật đơn đều qua ngưỡng khi bỏ từng nguồn. Riêng p25k5 đổi dấu hiệu so biên một lần. Đã ghi chẩn đoán và vẫn giữ đủ 80 nguồn. Tại p200k5, M1 không đủ lượt bao để xét. Không dùng ước lượng trên miền giao hẹp làm bằng chứng đạt.

Khi tăng ngưỡng từ 25 đến 200, SSIM trung bình theo hai mức κ giảm từ 0,787736 xuống 0,757799, PQ tăng từ 7,606615 lên 7,639479. Trung bình theo ngưỡng, SSIM đi từ 0,776842 lên 0,777717 khi đổi κ từ 0 sang 0,5. Bốn biến thể bỏ hiệu chỉnh trượt bright. Bốn đối chứng D đơn với hiệu chỉnh vẫn qua gate điểm. Xem lưới và tương tác tại importance. Không suy ra quan hệ nhân quả.

R07 có 36 biến thể mới gồm bốn ứng viên, 24 mốc utility và tám ablation. Tái sử dụng 17 hệ cũ. Cộng dồn hai vòng V38 có 44 cấu hình mới, gồm 10 ứng viên và 34 đối chứng. Có chín mốc lịch sử ngoài số mới. Không đếm mỗi seed bootstrap như một cấu hình. Chưa dùng dữ liệu xác nhận mới, không huấn luyện lại. Tổng thời gian trong worker r07 là 1.516,56 giây. Đã thu hồi ba quyền READER và xác minh 403 từng tài khoản.

## R08 · Chênh lệch điều biến nhanh và chậm

**Không có ứng viên nào hơn biên đối chứng cùng PQ.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r08/protocol.json) tại ff855a9, [73 hệ](../../artifacts/10_extension/v5/post_c3b/r08/policies.csv), [bảng thống kê](../../artifacts/10_extension/v5/post_c3b/r08/result.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r08/receipts.json) và [phản biện](SELF_REVIEW_R08.md).

Cùng 80 bản thu, 560 clip Val. Tính mới chênh lệch q giữa A0 và X theo tỷ lệ công suất điều biến 20–40 Hz so với 2–12 Hz, tính theo dB từng dải rồi lấy trung vị của hiệu. Đặt z = 1 − 10^(−max(q,0)/10), r = 1 − (1−u)(1−z). mTk5 giữ EnvA0 κ=0,5 khi r < T/100, nếu không dùng A0. Không dùng nhãn hay PQ để tạo quyết định. Từ các đầu ra đã chọn, dùng lại phép đo từng clip và tính FAD gộp. Bootstrap ghép nguồn 10.000 lượt seed 42. KTC so khớp chỉ tính trong miền có giao. Phân vị quyết định 0,025/4 trên toàn bộ lượt, đặt −2 cho lượt không được bao.

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| m35k5 | 0,6536 | −0,019739 [−0,053479, +0,006345] | +0,057993 [+0,006854, +0,146272] | 9200 | −0,000218 [−0,003811, +0,000556] | 10000 | −0,004753 |
| m50k5 | 0,7196 | −0,033229 [−0,067569, −0,005704] | +0,008947 [+0,001335, +0,079064] | 9906 | −0,001436 [−0,003595, −0,000744] | 10000 | −0,004258 |
| m65k5 | 0,7643 | −0,036930 [−0,072405, −0,008450] | +0,007185 [+0,001519, +0,051334] | 9942 | −0,000760 [−0,002387, −0,000330] | 10000 | −0,002757 |
| m80k5 | 0,8446 | −0,042163 [−0,077726, −0,013233] | +0,004124 [+0,000687, +0,013128] | 9914 | −0,000260 [−0,001046, +0,000154] | 10000 | −0,001274 |

Bốn ứng viên qua toàn bộ ngưỡng điểm cả khi bỏ từng nguồn. Hai lần bỏ nguồn đổi dấu hiệu so biên của m35k5 đã được chẩn đoán trong phản biện, vẫn giữ đủ các nguồn ở điểm chính. Với m35k5, số lượt có giao của M1 dưới 9.500. M1 riêng lẻ không thay cho biên đầy đủ. Khi bỏ hiệu chỉnh, m35k0 qua điểm nhưng có tám lần đảo bright, ba ngưỡng còn lại trượt bright. Cả bốn mốc chỉ dùng điều biến đều trượt clip. Dùng max hoặc đảo dấu cũng qua ngưỡng điểm. Không có bằng chứng cơ chế suy ra từ dấu điều biến.

Khi tăng ngưỡng, trung bình theo hai giá trị κ, PQ đi từ 7,627675 xuống 7,605093, SSIM tăng từ 0,776175 lên 0,788238, tỷ lệ giữ từ 0,653571 lên 0,844643. Khi tăng κ từ 0 đến 0,5, SSIM trung bình theo ngưỡng từ 0,782445 lên 0,783528. Chi tiết các ô và tương tác ở importance. Chi phí 760,81 giây tính bên trong 13 phiên CPU. Không sử dụng GPU hoặc huấn luyện lại.

Ba vòng V38 đã thử 64 cấu hình mới, gồm 14 ứng viên và 50 đối chứng, ngoài chín mốc lịch sử. Không tính mỗi tổ hợp nội suy thành một mô hình. Không có ứng viên đạt để sang R3. Bản PDF U+D đã lưu ở 96f7a12. [Bản U+D+M](paper/main.pdf) thêm kết quả r08 từ commit đó. [Phản biện](SELF_REVIEW_UDM_DRAFT.md) vẫn chưa đạt mức chốt.

## R09 · Giới hạn lạc quan khi chỉ được chọn giữa hai đầu ra

**Có dư địa lý thuyết tại mức t35k5, chưa chứng minh được cách khai thác.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r09/protocol.json) tại 06f797b trước phép đo, [kết quả](../../artifacts/10_extension/v5/post_c3b/r09/result.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r09/receipts.json) và [phản biện](SELF_REVIEW_R09.md).

Cùng 80 nguồn Val và 560 clip. H là SSIM cao nhất theo kỳ vọng khi trộn 73 luật có trước với xác suất chung ở cùng PQ. U là biên lạc quan cho phép trộn A0 và k05 với xác suất riêng từng clip, biết trước điểm. Khi bootstrap 10.000 lần theo nguồn, seed 42, cả mức PQ lẫn hai biên được dựng lại trong từng lượt. Bốn truy vấn hình học, khoảng phân vị 95% và khoảng sàng lọc lấy phân vị 0,025/4 và 1−0,025/4. Không gán FAD hoặc đánh giá guard cho điểm nội suy.

| Mức | PQ | SSIM thực | H | U | U−H | KTC95 ghép | Khoảng sàng lọc |
|---|---:|---:|---:|---:|---:|---:|---:|
| t35k5 | 7,625280 | 0,777296 | 0,777950 | 0,787947 | 0,009997 | [0,006546, 0,011515] | [0,005864, 0,012293] |
| t50k5 | 7,613495 | 0,783092 | 0,784477 | 0,789552 | 0,005075 | [0,002855, 0,006139] | [0,002400, 0,006601] |
| t65k5 | 7,608979 | 0,786839 | 0,786926 | 0,790085 | 0,003158 | [0,001709, 0,003604] | [0,001455, 0,003897] |
| t75k5 | 7,605706 | 0,788702 | 0,788702 | 0,790379 | 0,001677 | [0,000773, 0,001998] | [0,000512, 0,002167] |

Ở t35k5, cận dưới 0,005864 vượt mốc định hướng tài nguyên 0,005. Giữ đủ các nguồn. Từng lần bỏ một nguồn cho hiệu từ 0,009449 đến 0,010175. Độ trôi so 73 điểm mốc bằng 0. Sai lệch số học khi so hai phép giải độc lập nhỏ hơn 10⁻¹⁵. Giới hạn này giả định quyền truy cập thông tin không thể có ở suy luận và có thể vi phạm ràng buộc triển khai. Đây không phải mức tăng của V5.

Hai đối chứng chẩn đoán chọn SSIM cao hơn theo bản sạch, không phải phương pháp. upper_raw giữ M0 ở tỷ lệ 0,976786, trượt clip và bright. upper_corrected giữ k05 ở tỷ lệ 0,982143 và trượt clip với 0,082032. Hiệu FAD của hai luật được tính sau khi gộp embedding thật trong từng lượt lấy mẫu. Không có ứng viên mới. Tổng V38 có bốn vòng, 66 biến thể mới gồm 14 ứng viên, 50 đối chứng và hai phép gán chẩn đoán. Chi phí r09 là 53,212313 giây trong worker, không GPU. Chưa có dữ liệu xác nhận mới.

## R10 · Học phân vị rủi ro trên 420 nguồn tách biệt

**Bốn quy tắc học mới đều đạt cổng điểm, nhưng cả bốn kém biên đối chứng ở cùng PQ trên Val theo ước lượng điểm. Không có ứng viên R3.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r10/protocol.json) 8e3ee2e, [sổ phiên](../../artifacts/10_extension/v5/post_c3b/r10/receipts.json), [bảng 99 luật](../../artifacts/10_extension/v5/post_c3b/r10/policies.csv), [thống kê](../../artifacts/10_extension/v5/post_c3b/r10/result.json) và [phản biện](SELF_REVIEW_R10.md).

Trên 2.940 crop của 420 bản thu train sạch, tạo dự báo xác suất tăng lỗi ngoài fold từ R0 và R1, năm fold mỗi fold 84 nguồn. Dùng hai xác suất và u, fit mô hình cây tăng cường dự đoán phân vị 0,8 của hiệu MR-STFT giữa hybrid và A0. Mỗi mô hình dùng 64 cây, độ sâu tối đa 2, tốc độ học 0,05, ít nhất 56 hàng mỗi lá, seed 42. So với hồi quy trung bình, R1 riêng, bỏ điều kiện utility, bỏ hiệu chỉnh và M3. Đã huấn luyện bộ chọn, không huấn luyện lại lõi M0. Không dùng PQ, nhãn suy hao hoặc quyết định oracle làm nhãn.

qTk5 giữ EnvA0 κ=0,5 khi dự báo rủi ro không vượt phân vị T% trên train và u < 0,75. Ngưỡng cố định trước khi đọc đặc trưng Val. Nhóm 80 nguồn Val, 560 clip, không giao train. Bootstrap theo nguồn 10.000 lần seed 42, cận quyết định 0,025/4 trên 95 mốc đối chứng. Tỷ lệ giữ quan sát khác phân vị danh nghĩa. Khoảng matched có điều kiện theo lượt được bao. Điểm FAD gộp lại từ embedding tại từng lượt.

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| q60k5 | 0,5857 | −0,009633 [−0,040911, +0,014639] | +0,090769 [+0,023267, +0,156596] | 7744 | −0,005731 [−0,013653, −0,000408] | 9998 | −0,015935 |
| q70k5 | 0,6786 | −0,027481 [−0,062369, −0,000143] | +0,023042 [−0,005658, +0,115309] | 9698 | −0,005543 [−0,013882, −0,001094] | 10000 | −0,016872 |
| q80k5 | 0,7589 | −0,037774 [−0,072376, −0,010098] | +0,002039 [−0,007826, +0,043417] | 9511 | −0,005350 [−0,012760, −0,000683] | 10000 | −0,015216 |
| q90k5 | 0,7625 | −0,038303 [−0,072794, −0,010429] | +0,001558 [−0,007819, +0,040546] | 9404 | −0,005484 [−0,012763, −0,000777] | 10000 | −0,015051 |

Ở cả bốn mức, bỏ hiệu chỉnh làm trượt bright. Dùng hồi quy trung bình hoặc chỉ R1 với điều kiện utility và hiệu chỉnh cũng qua cổng điểm. q60k5 đảo bright một lần khi bỏ nguồn 632410 nhưng hiệu so biên vẫn âm. Không loại nguồn. Tại q80k5 và q90k5, tỷ lệ giữ là 0,758929 và 0,762500. Tính trung bình qua hai mức κ, SSIM từ 0,764606 tới 0,781130 khi tăng phân vị. Tính trung bình qua bốn phân vị, SSIM từ 0,775067 tới 0,775957 khi thêm hiệu chỉnh. Chưa có bằng chứng cho lợi thế học phân vị. Đóng hướng này.

R10 có 26 cột mới so với r08. Ba cột phát lại đúng M3 cũ nên chỉ có 23 luật mới, bốn ứng viên và 19 đối chứng. Năm vòng V38 đã thử 89 cấu hình mới, gồm 18 ứng viên, 69 đối chứng và hai phép gán chẩn đoán biết bản sạch. Không cộng truy vấn hình học hoặc bootstrap. Chi phí 522,55 giây trong 10 worker CPU. Đã kiểm SHA khôi phục mô hình, không lệch dự báo. Mã mô hình b20a9ca27ad3b4ad6200ae57f3b6eedb765626b25731f0e36d4f39aba4185dd8. Không đưa trọng số, mặt nạ hoặc dữ liệu train vào Git.

## Giới hạn của cách tách nguồn

Hai phần train và Val không có mã bản thu chung. [Đối chiếu hai lần](R3_SOURCE_AUDIT.md) xác minh tên ghi công cho 416/420 nguồn train và 78/80 nguồn Val. Có 15 nguồn Val mang tên ghi công cũng gặp ở train. Nhiều nghệ sĩ có thể dùng trùng tên, một nghệ sĩ có thể dùng nhiều tên. Chỉ 62 nguồn có mã nghệ sĩ. Chưa có cơ sở suy rộng sang nghệ sĩ mới. KTC theo nguồn có thể bỏ qua phụ thuộc giữa nhiều bản của cùng người. Giữ nguyên mọi quan sát, không diễn giải các tên như kết quả chấm theo nghệ sĩ.

## R11 · Giảm năng lượng ngắn hạn theo dải

**Đóng hướng này sau khi kiểm đủ ba dạng sóng và mọi đối chứng.** Trên đầu ra M0 float đã hiệu chỉnh phổ với κ=0,5, so công suất ngắn hạn của 24 dải với teacher đã căn thời gian. Nhánh w chỉ giảm tối đa 6 dB trước khi khớp lại RMS. Hai đối chứng cho tăng và giảm hoặc dùng chung một dải. Mỗi nhánh tạo đủ 560 bản PCM24. Cùng luật u dưới ngưỡng thì giữ, còn lại dùng A0 nguyên bản. Tất cả phép đo là Val phát triển.

| Luật | Tỷ lệ giữ | ΔPQ so A0 [KTC] | ΔSSIM so M1 [KTC] | Lượt M1 | ΔSSIM so đầy đủ [KTC] | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|
| w40k5 | 0,675000 | −0,024887 [−0,057982 … 0,000578] | 0,037433 [0,003556 … 0,124712] | 9666 | −0,001357 [−0,004118 … −0,000962] | −0,005109 |
| w50k5 | 0,721429 | −0,035043 [−0,068963 … −0,007792] | 0,006483 [−0,000451 … 0,058588] | 9932 | −0,002930 [−0,005222 … −0,001955] | −0,006090 |
| w65k5 | 0,782143 | −0,039629 [−0,074717 … −0,011446] | 0,004702 [−0,000149 … 0,024524] | 9956 | −0,001708 [−0,003204 … −0,000994] | −0,003609 |
| w75k5 | 0,832143 | −0,042874 [−0,077952 … −0,014713] | 0,002648 [−0,000387 … 0,010318] | 9484 | −0,001270 [−0,002392 … −0,000717] | −0,002648 |

Mọi so đầy đủ dùng 110 đối chứng, 80 nguồn, 560 đoạn và có 10.000/10.000 lượt cùng miền. Các KTC trên biên chỉ tính trong miền, bootstrap ghép theo nguồn seed 42, mức 95%. Cận quyết định ở phân vị 0,025/4 sau khi gán −2 cho lượt thiếu. Hiệu SSIM so đầy đủ âm ở mọi lượt bỏ từng nguồn. Cả bốn vẫn đạt toàn bộ ngưỡng điểm khi bỏ từng nguồn, nhưng cận dưới ΔPQ so A0 trong cả bốn KTC thấp hơn −0,05.

Giữ cùng ngưỡng, phương án một dải và phương án chỉ chỉnh phổ tĩnh đều cao hơn w ở cả PQ và SSIM. Phương án đối xứng thấp hơn w về SSIM. Ba đầu ra dùng cho mọi đoạn đều trượt clip. Trung bình SSIM trên các ngưỡng lần lượt là 0,784432, 0,784476, 0,783673, 0,784018 cho tĩnh, một dải, đối xứng và chỉ giảm. [Bảng ảnh hưởng và tương tác](../../artifacts/10_extension/v5/post_c3b/r11/review_tables.md) lưu đủ ô, biên, guard và lượt đảo. Bảng FAD ghi riêng tâm hiệu chỉnh jackknife và khoảng BCa gốc cho mọi trường hợp cần thay thế.

Vòng này thêm 15 biến thể, gồm 4 ứng viên và 11 đối chứng. V38 qua 6 vòng đã xét 104 biến thể khác nhau gồm 22 ứng viên, 80 đối chứng và 2 luật chẩn đoán. R11 dùng 13978,826740 giây đồng hồ cộng dồn trong 12 worker CPU, không GPU. Không có ứng viên xác nhận. Bản thảo đã đưa [bảng W](paper/main.pdf) và [phân tích trực tiếp](paper/supplement.pdf) từ commit 92d79a7 vào bài.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r11/protocol.json) · [Đo lường](../../artifacts/10_extension/v5/post_c3b/r11/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r11/receipts.json) · [Bảng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r11/review_tables.md) · [Khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r11/fad_intervals.csv) · [Phản biện](SELF_REVIEW_R11.md)

## Kiểm kỹ thuật song song với R12

[Bộ lọc phát hiện trùng](R3_SOURCE_AUDIT.md) nhận đúng 80/80 bản ở từng ca bắt buộc. Khi đổi tốc độ lệch lưới chỉ còn 3/80, khi chỉ trùng ba giây giữa còn 0/80. Không dùng bộ lọc này một mình để xác nhận nguồn mới. Chỉ số này thuộc kiểm kỹ thuật phát triển, không phải điểm của V5.

Screen02 thử lại với các mã truy vấn phát triển khác, giữ ngưỡng, tăng số vị trí và hệ số tốc độ. Bộ lọc chính đạt 120/120 ở cả tám ca, không có cờ khác mã. Chưa kiểm toàn bộ bài nhạc hay biến đổi tùy ý. [Giới hạn](SELF_REVIEW_SCREEN02.md). Không tính vào số ứng viên. Chưa có dữ liệu xác nhận độc lập mới.

## R12 · Chênh lệch năng lượng đích giữa các phiên

**Chưa thể kết luận tác dụng của mặt nạ phổ.** Trên 560 đoạn của 80 bản thu Val, có bảy đoạn thuộc sáu bản thu ở mỗi đối chứng oriented và uniform lệch quá ngưỡng 10⁻⁶ so với joint. Ba lần dựng lại có cùng sai lệch lớn nhất 0,09888661. Đây là tỷ lệ sai khác năng lượng đích trước tổng hợp. Không suy ra chênh lệch chất lượng nghe. Cả ba lần sửa dừng trước khi chấm. Giữ nguyên mọi nguồn và dừng phép so theo [đăng ký sửa](../../artifacts/10_extension/v5/post_c3b/r12/repair.json).

Đến hết R12 có bảy vòng phát triển đã khởi động. Sáu vòng đầu đã phân tích 104 biến thể, gồm 22 ứng viên, 80 đối chứng và hai lựa chọn chẩn đoán. Trong 20 biến thể R12 đăng ký thêm, đã dựng và chấm riêng bốn đầu ra nền, 16 luật theo ngưỡng chưa đánh giá. Như vậy có tổng cộng 124 biến thể đăng ký, 108 đã thử ở ít nhất một bước đo và 104 đã phân tích đầy đủ. Không tính 14 hàng dựng lại thành biến thể. Chưa có ứng viên cho xác nhận độc lập. [Kiểm tra riêng](SELF_REVIEW_R12.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r12/parity.json).

## R14 · Chi phí đáp ứng đồng thời các ngưỡng

**Dữ liệu phát triển chưa phân định được có nên tiếp tục chỉ đổi cách chọn giữa A0 và k05.** Chẩn đoán này hoàn thành trước khi có kết quả R13 và không dùng đầu ra R13. Trên 560 đoạn của 80 bản thu Val, H là SSIM tối đa ở cùng PQ khi trộn ngẫu nhiên 114 chính sách R11. Ug là giới hạn có quyền xem bản sạch để chọn riêng giữa A0 và k05 ở từng đoạn, nhưng phải đáp ứng mọi cổng trong kỳ vọng. Không có điểm của ứng viên mới ở bảng này.

| Mốc | Ug − H | KTC 95% có điều kiện | Có miền | PQ dưới sàn | Thấp nhất và cao nhất khi bỏ một nguồn |
|---|---:|---:|---:|---:|---:|
| t35k5 | +0,009803 | [+0,006288 … +0,011381] | 9675 | 325 | +0,009250 … +0,009997 |
| t50k5 | +0,004850 | [+0,002466 … +0,006031] | 8539 | 1461 | +0,004496 … +0,005118 |
| t65k5 | +0,002917 | [+0,001279 … +0,003434] | 7735 | 2265 | +0,002466 … +0,003043 |
| t75k5 | +0,001487 | [+0,000140 … +0,001803] | 7143 | 2857 | +0,001301 … +0,001522 |

Tại điểm gốc, thêm cổng vào hỗn hợp đối chứng không làm giảm cực đại trong sai số tính. Với phép chọn theo đoạn, điều kiện clip chặt ở cả bốn nghiệm, chi phí về SSIM nhỏ hơn 0,000006. Tất cả lượt thiếu miền đều do PQ đích thấp hơn sàn. Ở t35k5, ngay cả khi đã có 9.675 lượt có miền và tất cả lần bỏ nguồn đều cao hơn mốc cấp nguồn lực 0,005, cận bảo thủ vẫn không đạt. Cả bốn cặp cận [−2, 2] phản ánh cách tính các lượt thiếu miền. Không lấy khoảng có điều kiện làm căn cứ thông qua.

R14 là vòng phát triển thứ chín theo thứ tự đăng ký. Vẫn 144 biến thể đăng ký mới tính từ R06 đến R14, gồm cả R13 đang đánh giá và R12 thiếu phép so. R14 không thêm hệ nào. Bốn truy vấn dùng lại các mức PQ R09 với tập đối chứng lớn hơn. Chưa có bằng chứng độc lập.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r14/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r14/result.json) · [Bảng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r14/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r14/receipts.json) · [Phản biện](SELF_REVIEW_R14.md)

## R13 · Hiệu chỉnh học từ dự đoán ngoài fold

**Học chỉnh phổ cải thiện cả PQ và SSIM so với sáu cách xử lý ở cùng quyết định giữ đoạn, nhưng chưa chứng minh giá trị tăng thêm của bộ chọn ở cùng PQ.** Không nâng đối chứng thành ứng viên. Dữ liệu chỉ dùng cho phát triển.

Từ 420 bản thu train với 2.940 đoạn, mỗi mô hình cơ sở dự đoán trên 84 bản chưa dùng để học hoặc chọn epoch của chính nó. Hồi quy học phần dư log công suất cục bộ của bản sạch trên 24 dải. Giữ lõi M0, không đưa PQ hay nhãn suy hao vào bộ học. Chấm 2.240 đầu ra của bốn nhánh trên 560 đoạn của 80 bản thu Val, tạo thêm 16 luật trả về A0 theo ngưỡng. So với 130 đối chứng. KTC ghép theo nguồn, 10.000 lượt, seed 42.

| Ứng viên | ΔPQ so A0 [KTC 95%] | ΔSSIM so A0 [KTC 95%] | ΔSSIM cùng PQ [KTC 95%] | Cận dưới hiệu chỉnh |
|---|---:|---:|---:|---:|
| y40k5 | −0,014195 [−0,046684 … +0,011140] | +0,181540 [+0,167476 … +0,195406] | +0,001295 [−0,004512 … +0,003499] | −0,006933 |
| y50k5 | −0,022760 [−0,056233 … +0,004004] | +0,185622 [+0,171627 … +0,199552] | −0,003599 [−0,007861 … −0,000652] | −0,008859 |
| y65k5 | −0,025769 [−0,059701 … +0,002015] | +0,189486 [+0,175846 … +0,203112] | −0,002889 [−0,004514 … −0,000162] | −0,004836 |
| y75k5 | −0,027375 [−0,061006 … +0,000559] | +0,191469 [+0,177844 … +0,205010] | −0,001853 [−0,002465 … +0,000365] | −0,002743 |

Tất cả 24 so sánh cùng ngưỡng với t, v, w, c, e và i có khoảng danh nghĩa dương cho PQ và SSIM. Đây là các phép so phụ có chung dữ liệu. Trung bình SSIM qua bốn mức là 0,785143 ở y và 0,784432 ở t. Không suy ra khác biệt nghe thấy. Đối chứng paired dùng bộ chỉnh trên mọi clip có ΔPQ +0,019057 và ΔSSIM +0,002391 so M0. Nó có mặt trong cả bốn đoạn thẳng tối ưu. Mốc y40k5 giữ hiệu dương qua 80 lần bỏ nguồn nhưng chưa đạt cận bootstrap. Ba mốc còn lại có hiệu âm qua mọi lần bỏ nguồn. Đủ 10.000 lượt có miền ở cả bốn so sánh chính. Mọi nguồn được giữ trong điểm gốc.

Qua chín vòng R06–R14, 144 biến thể đã đăng ký, 128 được đo ít nhất một phần, 124 đã phân tích đầy đủ gồm 26 ứng viên, 96 đối chứng và hai lựa chọn chẩn đoán. R14 kết thúc trước R13 và không đưa các hệ mới của R13 vào tối ưu. Các kết quả R13 không thay quyết định của R14.

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r13/protocol.json) · [Huấn luyện](../../artifacts/10_extension/v5/post_c3b/r13/training.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r13/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r13/receipts.json) · [Bảng chi tiết](../../artifacts/10_extension/v5/post_c3b/r13/review_tables.md) · [Phản biện](SELF_REVIEW_R13.md)

## Tiến độ R15 và R16 trước khi gộp

[R15](../../artifacts/10_extension/v5/post_c3b/r15/extraction.json) hoàn thành phần dự đoán đổi dấu, đổi kênh và kết hợp. [R16](../../artifacts/10_extension/v5/post_c3b/r16/training.json) đã huấn luyện xong ba mạng dự đoán mức phổ sạch. Các mạng cùng số tham số và thứ tự mẫu. Chỉ mạng sử dụng hai tín hiệu được dùng cho hai cách sửa đề xuất. Hai mạng một tín hiệu là đối chứng. Giữ nguyên M0 và bộ chỉnh R13.

Đã đăng ký trước tổng cộng 174 phương án qua 11 vòng kể cả 25 phương án R15 và 5 phương án R16. Không dùng thời gian chạy, loss trên train hay số lần dự đoán làm bằng chứng tăng chất lượng. Tại thời điểm mới có biên nhận GPU, mốc đủ kết luận là R14. Không có xác nhận mới hoặc chấm chính thức ở mốc này.

## R15 · Có lợi thế ở cùng PQ nhưng trượt stereo

Ở cả 5 ứng viên, các cổng điểm PQ, SSIM, KL và 14 thuộc tính khác đều qua. Riêng stereo trượt ở cả 5. Bảng giữ 80 nguồn và toàn bộ 560 đoạn. Khoảng 95% ghép theo nguồn. So khớp dùng 154 đối chứng và KTC có điều kiện trên các lượt có miền. Cận dưới áp dụng mức 0,025/5 và gán −2 cho lượt thiếu miền.

| Hệ | ΔPQ so A0 | ΔSSIM so A0 | Tỷ số stereo | ΔSSIM cùng PQ | Lượt có miền | Cận dưới |
|---|---|---|---|---|---:|---:|
| g40k5 | −0,011535 [−0,043582 … 0,013907] | 0,182373 [0,168314 … 0,196308] | 0,323569 [0,260265 … 0,386612] | 0,000838 [−0,003074 … 0,001743] | 9996 | −0,006699 |
| g50k5 | −0,020044 [−0,053237 … 0,006590] | 0,186462 [0,172415 … 0,200434] | 0,325727 [0,261773 … 0,388382] | −0,003578 [−0,007788 … −0,000985] | 10000 | −0,008837 |
| g65k5 | −0,022834 [−0,056362 … 0,004543] | 0,190353 [0,176657 … 0,204083] | 0,330825 [0,268729 … 0,393201] | −0,002388 [−0,004339 … −0,000021] | 10000 | −0,004725 |
| g75k5 | −0,024341 [−0,057775 … 0,003398] | 0,192345 [0,178632 … 0,205898] | 0,330986 [0,268906 … 0,393215] | −0,001784 [−0,002330 … 0,000561] | 10000 | −0,002623 |
| g100k5 | −0,023709 [−0,057682 … 0,004592] | 0,194246 [0,180708 … 0,207799] | 0,331704 [0,269781 … 0,393919] | 0,000657 [0,000185 … 0,001128] | 10000 | 0,000138 |

g100k5 là trung bình bốn dự đoán đã hoàn nguyên, luôn được áp dụng trước k05 và bộ chỉnh paired. Kết quả khớp PQ tăng 0,000657 SSIM, cận dưới +0,000138, 80 lần bỏ nguồn đều dương. Cả hai đối chứng ở đầu mút neglr và x40k5 cũng trượt stereo, vẫn giữ chúng trong biên theo đăng ký. Không diễn giải phép so như đã có hỗn hợp thỏa các ràng buộc.

Tỷ số stereo trên 81 đoạn từ 47 nguồn là 0,331704 [0,269781 … 0,393919] ở g100k5. Bỏ từng nguồn liên quan vẫn trên 0,3205. So sánh cùng điều kiện cho thấy dấu hiệu đi kèm các phép đổi kênh. Hệ chỉ đổi dấu có tỷ số 0,014543, hệ chỉ đổi kênh 0,323437, phép kết hợp 0,302496, và anchor 0,106764. Đây là chênh lệch sai số so A0 chia cho tổng sai số đầu vào. Không biết từ tỷ số này âm hình bị thu hẹp hay mở rộng. Không loại nguồn hoặc chuyển đối chứng thành ứng viên.

Chi phí trong 15 worker là 3568.3677 giây GPU và 26986.4180 giây CPU. Qua 10 vòng R06–R15 có 169 biến thể đăng ký, 153 đã đo ít nhất một phần, 149 phân tích đầy đủ gồm 31 ứng viên, 116 đối chứng và hai lựa chọn chẩn đoán. R16 đã đăng ký riêng 5 biến thể, tổng qua giao thức mới là 174. Không tính các lần chạy kiểm kỹ thuật là phương án mới.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r15/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r15/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r15/receipts.json) · [Đối chứng](../../artifacts/10_extension/v5/post_c3b/r15/review_tables.md) · [Các khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r15/fad_intervals.csv) · [Phản biện](SELF_REVIEW_R15.md)

## Kiểm kỹ thuật screen05

[Đối chiếu sau thu](SELF_REVIEW_SCREEN05.md) đạt 15 ca số học đã đăng ký trên ba cỡ lô. Giữ riêng trường hợp thiếu miền, suy biến và đổi đầu mút. Mã từ chối cả sáu loại sai lệch thông tin đầu vào đã thử ở mỗi cỡ lô. Không có dữ liệu âm thanh, không tính là biến thể hoặc lần xác nhận. Kết luận khoa học vẫn giữ nguyên.

## Kiểm kỹ thuật screen04

[Kiểm M3 từ âm thanh](SELF_REVIEW_SCREEN04.md) đã thu đủ 560 đoạn Val từ 80 nguồn. Không thấy thay đổi quyết định trong 139 quy tắc. Chênh lệch utility lớn nhất 5.28991e-07. Dùng lại đặc trưng cấu trúc và điều biến, không tái tạo nhạc và không chấm. Kết quả kỹ thuật này không thay xác nhận R3 hoặc so sánh cùng PQ.

## R16 · Cải thiện cấu trúc và độ nhạy của cổng clip

Đăng ký trước ở cfe79ce. Ba mạng dự báo phân vị mức sạch theo dải, không dùng PQ hoặc nhãn suy hao trong học hay quyết định. Tất cả đầu ra R16 sửa trên dạng sóng paired của R13. n100k5 nhắm trung vị. h100k5 chỉ sửa khi mức hiện tại nằm ngoài khoảng hai tứ phân vị. Tập 80 nguồn, 560 đoạn phát triển. Bảng dùng chênh lệch với A0 cho hai cột đầu, KTC95 ghép theo nguồn. So khớp dùng đủ 162 đối chứng. Cận quyết định ở mức 0,025/2, tính cả lượt ngoài miền.

| Hệ | ΔPQ | ΔSSIM | ΔSSIM cùng PQ | Lượt có miền | Cận dưới | Trượt |
|---|---|---|---|---:|---:|---|
| n100k5 | −0,054183 [−0,088511 … −0,023333] | 0,204840 [0,191557 … 0,217973] | 0,005483 [0,004150 … 0,006935] | 10000 | 0,003961 | PQ, airy, boom |
| h100k5 | −0,034331 [−0,068252 … −0,004468] | 0,202146 [0,189031 … 0,215195] | 0,002747 [0,001687 … 0,004633] | 10000 | 0,001557 | clip |

Mức tăng SSIM ở cùng PQ vẫn dương trong 80 lần bỏ từng nguồn ở cả hai hệ. Không có lần nào n100k5 đủ điều kiện điểm. Với h100k5, 79/80 lần vẫn trượt. M1 không có đối chứng ở PQ gốc của n100k5. Không dùng khoảng từ riêng 1.324 lượt M1 có miền để ra quyết định.

| Hệ và thuộc tính | Nguồn | Đoạn | Tỷ số [KTC95] | Số lần đảo |
|---|---:|---:|---|---:|
| n100k5 · airy | 26 | 27 | 0,201012 [0,059309 … 0,369410] | 0 |
| n100k5 · boom | 12 | 12 | 0,069777 [0,030509 … 0,103452] | 0 |
| n100k5 · clip | 63 | 96 | −0,021505 [−0,078838 … −0,003275] | 0 |
| h100k5 · clip | 63 | 96 | 0,105700 [−0,038448 … 0,122794] | 1 |
| h100k5 · airy | 26 | 27 | 0,027595 [−0,011402 … 0,068373] | 0 |
| h100k5 · boom | 12 | 12 | 0,012730 [−0,007748 … 0,044545] | 0 |
| fixed16 · clip | 63 | 96 | 0,091000 [−0,038717 … 0,106256] | 1 |

Riêng khi bỏ 1458848, clip của h100k5 xuống −0,025396. [Đối chiếu gốc](../../artifacts/10_extension/v5/post_c3b/r16/influence.json) cho thấy một đoạn có thẻ clip ở nguồn đó. Sai số độ phẳng phổ lần lượt là 0,00046733 ở A0, 0,00109680 ở h100k5 và 0,00035769 ở n100k5. Không suy ra mức bão hòa tín hiệu từ đại lượng này. Không bỏ đoạn, không thay quy tắc.

h100k5 so với fixed16 tăng 0,005543 PQ [0,004218, 0,007255] và 0,000058 SSIM [−0,000244, 0,000268]. So với n100k5, h100k5 giữ PQ tốt hơn nhưng giảm SSIM. Không đủ bằng chứng quy lợi ích riêng cho độ rộng theo thời gian. Các khoảng FAD chính dùng dự phòng jackknife theo nhóm. [Bảng FAD](../../artifacts/10_extension/v5/post_c3b/r16/fad_intervals.csv) báo cả khoảng phân vị từ cùng hiệu ghép và phân biệt tâm ước lượng.

Chi phí của 17 phiên có đầu ra là 1586.6870 giây GPU và 27038.0195 giây CPU trong worker. Ghi riêng lần dừng trước chấm onlyx16 r1, thời gian thực không biết. r2 giữ nguyên tệp số, thêm chẩn đoán và qua kiểm tra. Khớp mọi mốc lịch sử. Đã thu đủ sáu quyền tạm của R16, bốn quyền embedding và hai quyền crop.

Qua R06–R16 có 11 vòng, 174 biến thể đăng ký, 158 được đo một phần trở lên và 154 được phân tích đầy đủ. Trong đó có 33 ứng viên, 119 đối chứng và hai luật chẩn đoán. R17 và R18 đã đăng ký thêm mười biến thể trước khi có kết quả gộp R16. Tổng đăng ký qua R18 là 184. [Phần học R18](SELF_REVIEW_R18_TRAINING.md) đã kiểm, chưa đo hiệu quả. Không tính kiểm công cụ hoặc chẩn đoán mẫu số là phương pháp mới.

[Giao thức R16](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r16/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r16/receipts.json) · [Toàn bộ 164 hệ](../../artifacts/10_extension/v5/post_c3b/r16/policies.csv) · [Phản biện](SELF_REVIEW_R16.md).

## Kiểm dữ liệu sau R16

[Đính chính](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json) thay một ô minh họa trong [phản biện R16](SELF_REVIEW_R16.md). Sai số M0-PCM24 của đoạn 1458848_deg7 là 0,00097698. Tệp trích ban đầu đọc trường cùng tên từ c3b. Bộ gộp gốc đã dùng đúng panel0 cho M0 nên giữ nguyên mọi tỷ số, khoảng và quyết định. [R19 r1](../../artifacts/10_extension/v5/post_c3b/r19/failure.json) dừng tại kiểm tra sai lệch, không có số liệu chẩn đoán đủ điều kiện. [Giao thức sửa](../../artifacts/10_extension/v5/post_c3b/r19/repair.json) giữ nguyên 15 thuộc tính và sai số kỹ thuật tối đa. [Bản thảo qua R16](SELF_REVIEW_L_DRAFT.md) chưa đủ điều kiện R6.

## R19 · Mức tập trung và độ nhạy

[Kiểm riêng](SELF_REVIEW_R19.md) xác nhận chỉ nhóm clip có một nguồn chiếm trên nửa mẫu số. Một bản thu đóng góp 86,87% tổng sai số đầu vào của 96 đoạn thuộc 63 bản thu. Khi bỏ bản đó, 24/164 hệ đổi từ trượt sang đạt riêng ở clip. Với h100k5, không có lượt nào vượt 0,05 trong 3.670 lượt bootstrap thiếu bản thu ấy. Toàn bộ 3.705 lượt có một bản và 2.625 lượt có từ hai bản đều vượt. Đây là phân tích hậu kiểm trên cùng mẫu. Giữ nguyên toàn bộ nguồn, cổng, phép so cùng PQ và quyết định R16.

[Bảng 15 thuộc tính](../../artifacts/10_extension/v5/post_c3b/r19/concentration.csv) dùng chín hệ cho từng thuộc tính khác. Chỉ báo mẫu số không tự giải thích hướng thay đổi. Tại bright và clarity, có trường hợp từ đạt thành trượt khi bỏ nguồn đóng góp lớn nhất. Không coi số hệ là số phép lặp độc lập. R19 không tạo biến thể. Qua các đăng ký R06–R19 có 14 vòng và 184 biến thể tính cả các vòng chưa gộp. Bài qua R16 báo riêng các vòng đã khép lại trước đó.

## Phạm vi kết quả và phần đang thực hiện

Bản [tiếng Anh](paper/main.pdf) và [phụ lục](paper/supplement.pdf) dùng kết quả R06–R16 cùng chẩn đoán R19, đã [phản biện riêng](SELF_REVIEW_INFLUENCE_DRAFT.md). Đã kiểm bốn đầu ra R17, còn một đối chứng chưa xong. R18 đã học xong, đang đo. [R20](SELF_REVIEW_R20_TRAINING.md) học ba bộ tham số, đã đóng các quyền đọc, chưa có phép so chất lượng. Tổng số phương án đăng ký qua R20 là 189 trong 15 vòng, gồm cả các vòng chưa đủ dữ liệu. Chưa có xác nhận mới hoặc kết quả Official Test.

## R17 · Có thể giữ độ rộng stereo sau khi lấy trung bình không?

**Có trên tiêu chí RMS của Val.** Cả hai ứng viên đều qua cổng điểm và không đổi quyết định khi bỏ lần lượt từng bản thu. Dù vậy, cả hai đều thiếu bằng chứng về lợi ích cấu trúc khi so với tập đủ 167 đối chứng ở cùng PQ. [Phản biện riêng](SELF_REVIEW_R17.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r17/protocol.json) · [Các bảng và phép cắt bỏ](../../artifacts/10_extension/v5/post_c3b/r17/review_tables.md).

Kênh tổng lấy từ cả bốn dự đoán đã hoàn nguyên, bằng trung bình dạng sóng ở b100k5 hoặc gộp công suất ở e100k5. Kênh hiệu chỉ lấy từ cặp giữ thứ tự kênh. Có 80 bản thu, 560 đoạn, 10.000 lượt bootstrap ghép theo bản thu, seed 42. Cả hai có miền so khớp đầy đủ trong mọi lượt. Ngưỡng quyết định là cận dưới đã điều chỉnh trên hai ứng viên, dùng phân vị 0,0125.

| Hệ | ΔPQ với A0 [KTC 95%] | ΔSSIM với A0 [KTC 95%] | ΔSSIM cùng PQ [KTC 95%] | Cận dưới |
|---|---|---|---|---|
| b100k5 | −0,023399 [−0,057598, +0,004841] | +0,194235 [0,180703, 0,207795] | +0,000124 [−0,002728, +0,000344] | −0,003560 |
| e100k5 | −0,023175 [−0,057062, +0,005115] | +0,194120 [0,180593, 0,207668] | +0,000231 [−0,002601, +0,000564] | −0,003400 |

Trên 81 đoạn gắn thẻ stereo từ 47 bản thu, tỷ số lỗi stereo giảm từ 0,331704 ở g100k5 xuống 0,014600 ở b100k5 và 0,014605 ở e100k5. Cả ba điều kiện mô tả đã đăng ký đều phù hợp với hiện tượng triệt tiêu ở kênh hiệu khi lấy trung bình. Tuy nhiên, e100k5 có khoảng cách ma trận phổ lớn hơn power17 ở cùng kênh tổng, chênh +0,031164 [0,018779, 0,047706]. Độ rộng theo RMS chỉ đo một khía cạnh của không gian. Chưa có đánh giá nghe.

So với M0, b100k5 tăng PQ +0,022364 [0,018306, 0,027158] và SSIM +0,003269 [0,002768, 0,003841]. Khi so với teacher17, chênh SSIM chỉ còn +0,000046 [−0,000043, +0,000192]. Cả hai nghiệm khớp dùng trên 97% teacher17. Không đổi đối chứng thành ứng viên. [KTC của FAD trên hiệu ghép](../../artifacts/10_extension/v5/post_c3b/r17/fad_intervals.csv) từ embedding gộp được ghi riêng.

Đã đối chiếu [14 phiên](../../artifacts/10_extension/v5/post_c3b/r17/receipts.json), 27.003,5255 giây CPU, 0 giây GPU mới do dùng lại dự đoán R15. Bốn quyền tạm đều đã đóng, xác minh 403. Đến hết R17 có 12 vòng, 179 biến thể đăng ký, 163 đo ít nhất một phần, 159 phân tích đủ gồm 35 ứng viên, 122 đối chứng và hai lựa chọn chẩn đoán. Qua giao thức R20 vẫn có tổng cộng 189 phương án đăng ký trong 15 vòng. Không lấy các vòng chưa gộp làm kết quả.

### Trạng thái bản thảo sau R17

[Bài tiếng Anh](paper/main.pdf) và [phụ lục](paper/supplement.pdf) đã có kết quả R17 và chẩn đoán R19. [Phản biện](SELF_REVIEW_C_DRAFT.md) dự đoán reject. Kiểm [screen07](SELF_REVIEW_SCREEN07.md) trên dữ liệu dựng đã qua, không đổi quyết định chọn cấu hình. Chưa có xác nhận mới, chưa có gói khóa và chưa chấm Official Test.

[Phép thử R21](SELF_REVIEW_R21_DESIGN.md) có một ứng viên và bốn đối chứng mới. Tổng số theo các giao thức đến R21 là 194 phương án trong 16 vòng kể cả các vòng chưa đo đủ. Giữ riêng số đã có kết quả gộp khi báo hiệu quả.

[Kiểm chéo số tổng hợp](SELF_REVIEW_SCREEN10.md) dựng lại bao lõm và kiểm từng cặp được báo trên 982 hàng của chín bảng đến R17. Kết quả khớp 35 ứng viên, 28 qua điểm và ba qua cận, hai nhóm không giao. Đã giữ gói kiểm cục bộ riêng. Không có phép đo lại tín hiệu hoặc xác nhận mới.

## R18 · Bộ lọc phức có vượt cả hai yêu cầu?

**Không.** [f100k5](SELF_REVIEW_R18.md) đạt SSIM 0,816422 nhưng PQ chỉ 7,473562. Chênh PQ với A0 −0,173290 [−0,220672, −0,131996], với M0-PCM24 −0,127527 [−0,150357, −0,107615]. Sáu guard vượt ngưỡng gồm boom, bright, clarity, clip, stereo và vocal. Khi bỏ từng bản thu vẫn trượt PQ, clarity và stereo ở cả 80 lần. Giữ đủ 560 đoạn.

Khi khớp cùng PQ trên 173 đối chứng, lợi thế SSIM +0,000600 [0,000300, 0,000816], cận dưới +0,000300, đủ miền ở mọi lượt. Hai đầu mút là direct18 và real18 đều trượt ngưỡng tuyệt đối. Riêng nhóm cường độ M1 không có miền giao. Không quy lợi ích cho pha hoặc tương quan chéo dù khoảng trực tiếp thuận lợi, vì chưa qua phép kiểm chính. Đóng họ H. [Các so sánh và độ nhạy](../../artifacts/10_extension/v5/post_c3b/r18/review_tables.md) · [Hiệu FAD](../../artifacts/10_extension/v5/post_c3b/r18/fad_intervals.csv).

[17 phiên](../../artifacts/10_extension/v5/post_c3b/r18/receipts.json) gồm ba phiên học, năm kết xuất, tám phần FAD và một lượt gộp. Đã đóng mọi quyền đọc. Tổng qua R18 gồm 13 vòng, 184 phương án đăng ký, 168 đã đo ít nhất một phần, 164 phân tích đầy đủ. Cộng R19 và R22 là 15 vòng đã có kết quả hoặc biên bản giữ kỹ thuật. Cả hai là chẩn đoán không có biến thể mới. Cộng thêm R20 và R21 đang triển khai là 17 vòng đăng ký, 194 biến thể.

## R22 · Hai sai số có thể ngược chiều ngay trong cùng đoạn

[Phản biện riêng](SELF_REVIEW_R22.md) kiểm chẩn đoán sau R17. Ở 53/81 đoạn gắn nhãn stereo, e100k5 có sai số độ rộng thấp hơn power17 nhưng sai số ma trận cao hơn. Có 20 đoạn tốt hơn ở cả hai thước đo. Khi xét mọi đoạn, chỉ 198/560 có hai dấu theo hướng quan tâm. Khi yêu cầu thay đổi lớn hơn 0,00001, khoảng đồng trọng số theo bản thu bao gồm một nửa. Có sai khác nhỏ giữa hai cách tính khoảng ở một cặp phụ khi mọi bản có cùng số đoạn. Giữ tệp gốc và kiểm trước khi đưa khoảng vào bài. Không coi đây là kết quả xác nhận.

### Kiểm khoảng và bản thảo sau H

[Đối chiếu bằng tích chéo nguyên](SELF_REVIEW_SCREEN11.md) tái lập mọi khoảng gốc khi chia sớm. Trên cặp phụ b100k5 trừ teacher17 ở 560 đoạn, số lượt hòa từ 12 thành 473. Với quy đồng, khoảng theo bản thu [0,110714, 0,171429] trùng khoảng theo đoạn. Phép chính và trường hợp dùng biên thay đổi ở [Bảng 34](paper/supplement.pdf) không đổi đến bốn chữ số thập phân. [screen12](SELF_REVIEW_SCREEN12.md) chỉ kiểm hai trung bình công suất trên phổ dựng.

[Bản tiếng Anh](paper/main.pdf) có R18 cùng chẩn đoán R19 và R22. [Phản biện](SELF_REVIEW_H_DRAFT.md) dự đoán reject. Còn thiếu bằng chứng độc lập. T và P vẫn ở giai đoạn phát triển.

### Kế hoạch có điều kiện

[Thiết kế R23](SELF_REVIEW_R23_DESIGN.md) có một ứng viên mới và bốn đối chứng mới, 188 đối chứng tổng cộng. Chỉ chạy khi cả R20 và R21 không có đề cử sau khi gộp và phản biện. Tính cả kế hoạch dự phòng có 199 biến thể trong 18 vòng đăng ký. Không cộng năm phương án này vào số đã đo. Bản H ghi riêng phạm vi đến R18 cùng hai chẩn đoán không thêm biến thể.

### Cập nhật kỹ thuật trước khi gộp T

Đã kiểm bốn kết xuất T, mỗi kết xuất đủ 560 đoạn. [Đối chứng mean21](SELF_REVIEW_R21_REPAIR.md) dừng trước bước chấm vì tệp nền không khớp SHA ở đoạn đầu. Không xem kết quả chưa gộp để ra quyết định. Đăng ký [R24](SELF_REVIEW_R24_DESIGN.md) để so các phiên bản của cùng bản thu, không thêm ứng viên. Tới R24 có 199 phương án đăng ký trong 19 vòng kể cả chẩn đoán và dự phòng. Số đã phân tích đầy đủ qua R18 vẫn là 164.

## R24 · So trong cùng một bản thu

[Kết quả](../../artifacts/10_extension/v5/post_c3b/r24/result.json) và [lượt phản biện](SELF_REVIEW_R24.md) cho thấy khi so e100k5 với power17, việc giảm sai số độ rộng đồng thời tăng sai số hiệp phương sai xuất hiện ở 53/81 phiên bản gắn nhãn stereo và 145/479 phiên bản còn lại. Tất cả đều là âm thanh hai kênh.

Cho mỗi bản thu có cả hai trạng thái trọng số ngang nhau, tần suất là 0,6436 so với 0,3181. Trên 47 bản có đủ hai nhóm, hiệu +0,3255 [0,1825, 0,4573]. Yêu cầu cả hai thay đổi vượt 0,00001 thì hiệu +0,3450 [0,2048, 0,4831]. Không lần bỏ một trong 80 nguồn nào đảo dấu. Có 33 nguồn chỉ góp vào so sánh gộp. Giữ nguyên tất cả nguồn, 10.000 lượt ghép với seed 42. Đây là phân tích hậu kiểm sau R22, không tách tác động nhân quả, không bổ sung ứng viên hoặc làm bằng chứng xác nhận.

## R20 · Đóng hướng phân bổ năng lượng theo thời gian

**Không đề cử time20.** [Phản biện](SELF_REVIEW_R20.md) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r20/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r20/receipts.json). Trên 80 bản thu, 560 đoạn, giữ đủ 178 đối chứng gồm A0, M0-PCM24 và các biến thể không bảo toàn hoặc không học. Ghép 10.000 lượt theo nguồn, seed 42. ΔPQ so A0 −0,045944 [−0,081210, −0,016368]. Điểm qua PQ, SSIM và KL. Tỷ số clip 0,579400 [−0,044603, 0,659103] trượt trần 0,05. Bỏ riêng 1458848 đảo quyết định tuyệt đối, không sửa điểm chính.

Tại cùng mức PQ, ΔSSIM +0,000263 [−0,000899, 0,000640], đủ miền cả 10.000 lượt. Dấu dương khi lần lượt bỏ một nguồn không thay cận chính. M1 không có miền tại điểm gốc. Không quy lợi ích riêng cho cơ chế bảo toàn hoặc bộ học. [FAD](../../artifacts/10_extension/v5/post_c3b/r20/fad_intervals.csv) so A0 có khoảng phân vị của hiệu gộp [−0,071011, −0,048262]. Tổng 15 vòng qua R20 có 189 phương án đăng ký, 173 đo ít nhất một phần, 169 phân tích đầy đủ. Chưa tính P đang chạy hoặc R23 dự phòng. R22 và R24 không thêm phương án.

### Bản thảo có T và đối chiếu trong bản thu

[Phản biện T](SELF_REVIEW_T_DRAFT.md) vẫn dự đoán reject. Sáu trang chính, 15 trang phụ lục và một ZIP ẩn danh khớp byte từ ba bản dựng cùng máy. [Bảng 35](paper/supplement.pdf) phân biệt chênh lệch theo bản thu và theo cặp. Ghi riêng 189 phương án trong sổ qua R20 và 199 nếu tính cả R21 và R23 đã đăng ký. Thiếu R3, đối chứng khác họ và phiếu review 2027. Chưa nộp hoặc phát hành.

### Tình trạng P sau khi thu balance21

Chỉ có xác nhận kỹ thuật cho balance21 trên 560 đoạn. band21 và frame21 còn chạy lúc 07:12. [Phiên lỗi mean21](SELF_REVIEW_R21_REPAIR.md) không có điểm. Gói thay thế và inverse21 chưa được cấp phiên. Đây là trở ngại hạ tầng, chưa kết luận hiệu quả P và không mở R23.

### Hoàn tất kiểm kỹ thuật hai đặc trưng trên Val

[screen06](SELF_REVIEW_SCREEN06.md) đã dựng lại sáu cột, sai lệch tối đa bằng 0 ở từng cột. Cả 133 luật cục bộ giữ nguyên quyết định trên 560 đoạn của 80 bản. Không chấm chất lượng hoặc chọn cấu hình. Với R21, đã thu thêm band21 và frame21. Hai đối chứng khác chưa có phiên, xem [biên nhận hạ tầng](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json).

## R25 · Thêm X không làm mất cận dương

[Phản biện](SELF_REVIEW_R25.md) · [Đủ 37 trường hợp](../../artifacts/10_extension/v5/post_c3b/r25/sensitivity.csv). Ở Val 80 bản, 560 đoạn đã xem, bốn cận vẫn dương khi cho phép trả X trong hỗn hợp ở cùng PQ. Hiệu SSIM của n100k5 giảm từ 0,005483 xuống 0,003340 [0,002410, 0,004251]. Thay đổi −0,002143 [−0,003576, −0,001053]. Các thuộc tính và ngưỡng tuyệt đối giữ nguyên. Không có trường hợp nào đạt cả hai. Đây là kiểm độ nhạy hồi cứu trên các hệ cũ. Chưa có ứng viên R3.

## Bản thảo sau kiểm X

[Bản chính](paper/main.pdf) bổ sung độ lớn thay đổi của n100k5. Bảng 44 trong [phụ lục](paper/supplement.pdf) ghi cả bốn cận. ZIP có thêm Input_policies.csv gồm 37 dòng. Đã kiểm 185 phiên trong [sổ](run_index.csv) và ba bản dựng trùng byte trên cùng máy. [Dự đoán vẫn reject](SELF_REVIEW_X_DRAFT.md). R26 đã có phiên học sau khi xác minh đăng ký, chưa có kết quả trong bản thảo này.

## R26 · Hoàn tất khâu học

[Đối chứng khác họ](SELF_REVIEW_R26_DESIGN.md) dùng X khi học ánh xạ trực tiếp sang đích sạch, không nhận S. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r26/training.json) xác nhận 16 epoch, 6.720 bước, 906,385 giây trong worker và nạp lại đúng trọng số. Không có quyền tạm còn mở sau học. Ba đầu ra đã được giao một phiên CPU. Hai phép phối mới dùng S có prompt. Chưa có kết quả gộp. V5 vẫn chưa chốt.

## screen13 · Kiểm X với số dựng

[Đạt kiểm kỹ thuật](SELF_REVIEW_SCREEN13.md) trên 12, 40 và 80 nguồn dựng. Mỗi cỡ gồm 183 hệ, đối chiếu đủ 2.745 cặp thuộc tính và kiểm sâu 105 tỷ số. Không có sai lệch hoặc trường hợp sai được chấp nhận trong phạm vi đã khóa. Không đo nhạc, không thay R26 hoặc R3.

## P · Đã nhận hai phiên còn thiếu

Cùng chủ đã nhận mean21 r2 và inverse21 r1 sau khi [đối chiếu lại các nguồn](SELF_REVIEW_R21_INPUTS.md). [Sổ cấp phiên](LEASE.md) giữ cả yêu cầu được nhận và các lần từ chối. Lúc 09:20 cả hai còn chạy. R26 đã dựng đủ 560 đoạn và đang chấm. Chưa có kết quả gộp nào của hai vòng này để thay đổi kết luận ở đầu báo cáo.

## R27 · Bất định khi đổi đường biên tại cùng PQ

[Phép chiếu đã đăng ký](SELF_REVIEW_R27_DESIGN.md) dùng lại điểm của 37 ứng viên trên 80 bản, 560 đoạn. Đối chiếu 3.694 cặp gồm X, A0 và M0-PCM24 trong từng tập tương ứng. [Bảng 37 dòng](../../artifacts/10_extension/v5/post_c3b/r27/projection.csv) đã kiểm với [biên nhận](../../artifacts/10_extension/v5/post_c3b/r27/receipt.json). Mỗi nguồn mang đủ bảy đoạn trong 10.000 lần lấy mẫu ghép, seed 42. Không thêm biến thể hoặc huấn luyện.

[Phản biện sau đo](SELF_REVIEW_R27.md) xác nhận hai trong bốn trường hợp giữ cận dưới SSIM dương và bảo đảm có đối chứng cùng PQ trong miền sai số chung. Khi xét thêm X, n100k5 có hai đầu +0,000829 và +0,006629, h100k5 có +0,000067 và +0,024723. g100k5 mất bảo đảm khớp, f100k5 có miền chứa 0. Đã biết các điểm trước khi lập R27. Giữ nguyên cận gốc và kết luận chính. Cả hai hệ giữ cận đều trượt tiêu chí điểm, chưa có đề cử.

## screen14 · Hai đầu mút cố định

[Đã đạt](SELF_REVIEW_SCREEN14.md) trên ma trận dựng cho ba cỡ 12, 40 và 80 nhóm. Mỗi cỡ đủ 182 hệ, 2.730 cặp hệ và thuộc tính, 30 tỷ số được đối chiếu sâu. Sai lệch tối đa bằng 0. Mỗi cỡ bác đủ 14 lỗi dựng. Chỉ kiểm kỹ thuật.

## R28 · Hai mức hiệu chỉnh cùng một mạng

[Đăng ký](SELF_REVIEW_R28_DESIGN.md) trước đo. [Phản biện riêng](SELF_REVIEW_R28.md) bác đề cử. rise28 trả trung vị 98/560 đoạn và khoảng ở 462 đoạn. So với A0, PQ giảm 0,037041, SSIM tăng 0,202836. So với 181 đối chứng ở cùng PQ, chênh SSIM chỉ +0,000261 [−0,000267, 0,000583], đủ 10.000 lượt có giao. Tỷ số clip 0,106087 vượt 0,05. Giữ đủ 80 bản, không dùng lần bỏ nguồn 1458848 để thay kết luận. Luật đảo trượt PQ, airy và boom. [Toàn bộ số](../../artifacts/10_extension/v5/post_c3b/r28/review_tables.md) có cả hiệu FAD gộp và tâm jackknife. Ghi hai chính sách mới, không có lần huấn luyện hoặc kết xuất mới.

## P · Hai tổng năng lượng R21

[Phản biện R21](SELF_REVIEW_R21.md) không đề cử balance21. Tại cùng PQ với 183 đối chứng, hiệu SSIM −0,000677 [−0,001564, +0,000191], đủ 10.000 lượt có giao. PQ so A0 −0,049992 chỉ vừa đạt theo điểm. Tỷ số clip 0,170597 vượt ngưỡng. Khi bỏ bản chi phối mẫu số clip, PQ lại trượt. Không lần bỏ nào đủ mọi cổng. [Đã lưu 184 hệ](../../artifacts/10_extension/v5/post_c3b/r21/policies.csv) và đối chiếu bốn lần 403. T và P trượt nên R23 được kích hoạt theo đăng ký.

## R26 · Đối chứng học độc lập từ dạng sóng

[Phản biện R26](SELF_REVIEW_R26.md) không đề cử blend26. So với linear26, hệ phối đầu ra mạng tăng SSIM nhưng giảm PQ và tăng KL, FAD. So 182 đối chứng ở cùng PQ, chênh SSIM −0,104811 [−0,112040, −0,097870]. Trượt PQ, SSIM, KL và 12 thuộc tính. [Bảng 10 cặp](../../artifacts/10_extension/v5/post_c3b/r26/review_tables.md) tách hai đầu ra đối chứng. Chưa thể khái quát kết quả sang toàn bộ mô hình từ dạng sóng.

## Bản thảo qua R28

[Đánh giá giữa kỳ](SELF_REVIEW_FORTY_DRAFT.md) vẫn là reject. [Bộ sinh](../../scripts/v38/make_tables.py) đã đối chiếu 23 giao thức, 14 vòng có quyết định và 40 ứng viên. Phạm vi 204 phương án gồm 179 đã phân tích đủ, 20 đăng ký ở R12 và 5 thuộc R23. Không cộng đúp những hệ được dùng lại làm đối chứng. [Sổ phiên](run_index.csv) đã đối chiếu 207 phiên, gồm cả chẩn đoán và kiểm kỹ thuật, chưa nối R23. Không có kết quả xác nhận mới hoặc điểm Official Test.

## screen15 · Điều chỉnh mức chung cho hai kênh

[Đã kiểm](SELF_REVIEW_SCREEN15.md) trên 15 trường hợp hệ số phức dựng, bác 8 đầu vào lỗi. Trong miền trước tổng hợp, sai lệch ma trận chuẩn hóa nhiều nhất dưới 5,46 × 10⁻¹⁶ ở độ chính xác kép. Mức sai lệch lớn nhất sau khi đổi hệ số biên độ sang float32 dưới 4,87 × 10⁻⁸. Không chấm nhạc và không đổi tổng số ứng viên.

## screen16 · Từ phổ đến tệp PCM24

[Phản biện](SELF_REVIEW_SCREEN16.md) xác nhận 36 ô qua kiểm kỹ thuật trên tín hiệu dựng. Khi cố ý gây quá tải, chế độ chiếu có hai mẫu vượt biên. Khoảng cách ma trận đến nền sau khớp mức là 0,000206246 và sau xuất 0,007429594. Chỉ số này khác sai số lượng tử, guard clip và khoảng cách đến âm thanh sạch. Bảo toàn trước tổng hợp không đủ để khẳng định bảo toàn trên tệp. Chưa có điểm nhạc mới.

## Kiểm kỹ thuật R23 trước khi so đủ năm hệ

Đã thu bốn vai trò. [log23](SELF_REVIEW_R23_LOG.md) gặp cùng cặp SHA như lần chạy đầu của sum23, trước bước sửa và chấm. Không có điểm hoặc tệp kết quả của lần lỗi. Giữ đủ 188 đối chứng, chưa kiểm giả thuyết, chưa đề cử.

## Đăng ký phép so R29

[Thiết kế](SELF_REVIEW_R29_DESIGN.md) bổ sung ba cách phân bổ cùng công suất. Chỉ project29 có thể được xét. Khi giao thức đã có trên origin, tổng là 207 phương án đăng ký qua 24 mã vòng R06–R29. 179 đã phân tích đủ, 20 thuộc R12 dừng kỹ thuật, năm thuộc R23 chưa quyết định và ba thuộc R29. Giữ 40 ứng viên đã có quyết định. Chưa có kết luận mới về chất lượng.

## screen17 · Thứ hạng khi chia lô

[Kiểm trên bảng dựng](SELF_REVIEW_SCREEN17.md) với 12, 80 và 114 nguồn cho mỗi danh sách R23 và R29. Khi rủi ro bằng nhau, xếp hạng sai trên từng nửa có thể làm đổi mọi quyết định của hai luật R1_matched mà tổng số lần dùng hệ không đổi. Sáu ca qua kiểm, không có âm thanh hoặc kết luận chất lượng mới.

## Thiết kế R31 và kiểm dữ liệu tham chiếu

[Phép ghép X](SELF_REVIEW_R29_REFERENCE.md) giữ phép đo gốc. [R31](SELF_REVIEW_R31_DESIGN.md) có bốn phương án và một ứng viên. Khi đẩy giao thức sẽ có 211 phương án đã đăng ký từ R06 đến R31, trong đó 179 đã phân tích, 20 thuộc R12, 12 còn mở ở R23, R29 và R31. R30 là chẩn đoán. Chưa có quyết định mới cho V5.

## R23 · Đạt mọi điều kiện điểm nhưng chưa đủ bằng chứng thắng ở cùng PQ

[Phản biện](SELF_REVIEW_R23.md) · [Bảng chi tiết](../../artifacts/10_extension/v5/post_c3b/r23/review_tables.md). Trên 560 đoạn Val từ 80 bản, shape23 so với A0 có ΔPQ −0,031705 và ΔSSIM +0,202503. Tỷ số clip −0,019968, cao nhất trong 15 thuộc tính là airy +0,032678. So với riêng sum23, khoảng SSIM dương. Cho phép toàn bộ 188 đối chứng ở cùng PQ cho chênh +0,000136 với khoảng 95% [−0,000212, +0,001042] trên 10.000 lượt có hỗ trợ. Không thể thay phép so đầy đủ bằng tương phản trực tiếp hoặc M1. Giữ cả kết quả bất lợi trên 214 đoạn có vang. Không đề cử và không chỉnh lại theo kết quả này.

Đủ 15 vòng có quyết định cho 41 ứng viên. 211 phương án đăng ký từ R06 qua R31 gồm 184 phương án phân tích đủ, 20 ở R12 giữ kỹ thuật, ba ở R29 và bốn ở R31 chưa kết luận. Số phương án gồm cả đối chứng. Phiên học R31 đã được cấp, không phải lần học cấu hình V5 cuối.

## R31 · Đã học xong, chưa xét ứng viên

[Biên nhận học](../../artifacts/10_extension/v5/post_c3b/r31/training.json) khớp [thiết kế](SELF_REVIEW_R31_DESIGN.md). Mạng 26.457 tham số đã học đủ 10 epoch, 2.100 bước với seed 42 trên 2.940 đoạn của 420 bản train. Thời gian trong worker GPU là 514,362 giây. Đã kiểm nạp lại đúng từng tham số, thu hồi quyền đọc tạm và xác minh HTTP 403. Mã băm checkpoint là `6f414380ede39d457d14d69acd6d71cfba1e0051b0af12858f76af1b4242970e`.

Hai phiên CPU riêng tư đã được xác minh đúng mã, phiên bản 1 và không có Internet. Nhánh local dựng local31 và damp31. Nhánh joint dựng edge31 và joint31. Chỉ joint31 được xét với 201 đối chứng. Chưa có ước lượng chất lượng gộp hoặc quyết định. Xem [phản biện bản 41 ứng viên](SELF_REVIEW_SHAPE_DRAFT.md).

## Kiểm pha chung và ghép ma trận trên dữ liệu dựng

[screen18](SELF_REVIEW_SCREEN18.md) đạt đủ 48 trường hợp. Xoay chung bảo toàn tích chéo tới sai số 5,922 × 10⁻⁸ trước tổng hợp. Tín hiệu đã đổi sau khi khớp mức ở mười ca ngoài im lặng và đồng nhất. Cả bốn cách xử lý vẫn vượt biên hai lần ở ca quá tải. Chưa có cơ sở nói giữ được ảnh stereo sau khi ghi tệp hoặc tăng chất lượng nghe.

[screen19](SELF_REVIEW_SCREEN19.md) dùng ba bảng mã nhân tạo thay cho điểm, kiểm đủ 61 hệ trực tiếp và 141 luật chọn. Cả ba cỡ đều phát hiện trường hợp tráo hệ dù đúng toàn bộ mã đoạn. Cần giữ biên nhận độc lập ở bên xuất. Hai phép kiểm dùng lần lượt 17,620 và 1,154 giây trên CPU riêng tư. Không có thêm ứng viên hoặc bản thu. Tổng số ứng viên đã xét vẫn là 41.

## Đăng ký R32 · Thay pha khi cố định độ lớn từng hệ số

[Thiết kế](SELF_REVIEW_R32_DESIGN.md) dùng lại điểm của free29. Ba đầu ra mới giữ cùng lệnh độ lớn trước tổng hợp. Chỉ common32 được xét so với 204 đối chứng ở cùng PQ. Kiểm thêm hướng ngược và thay pha từng kênh, đối chiếu quan hệ hai kênh sau khi xuất. Chưa có số đo. Không dùng phép kiểm kỹ thuật làm bằng chứng hiệu quả.

Khi tính cả [đăng ký R32](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json), có 214 biến thể phát triển qua 27 mã vòng từ R06 đến R32. Trong đó 184 biến thể đã phân tích, 20 giữ kỹ thuật ở R12 và 10 còn mở gồm ba tại R29, bốn tại R31, ba tại R32. Số biến thể có cả đối chứng. Chưa thay tổng 41 ứng viên được xét trong 15 vòng có quyết định.

[Chẩn đoán R33](SELF_REVIEW_R33_DESIGN.md) đăng ký sau khi biết kết quả R23. Tổng qua R33 là 28 mã vòng từ R06, vẫn 214 biến thể phát triển. Không thêm cấu hình, chấm âm thanh mới hoặc đổi quyết định. [SMD](SELF_REVIEW_SMD_REPERTOIRE.md) có dấu hiệu trùng tiêu đề với một phần danh mục cũ, chưa xác minh độc lập.

R33 r1 dừng tại kiểm tra PQ sau khi ước lượng. Không thu được kết quả xác thực. Giữ [biên nhận và điều kiện khôi phục](SELF_REVIEW_R33_REPAIR.md). Chưa diễn giải nguyên nhân đảo dấu.

## R33 · Khi nào đối chứng ban đầu không còn ghép được cùng PQ?

[Phản biện](SELF_REVIEW_R33.md) đối chiếu 10.000 mẫu dùng chung 80 bản, seed 42. Cả khoảng phân vị lẫn BCa đều nằm phía dương nếu cố định hỗn hợp. Khi ghép lại bằng đủ 188 hệ, cả hai khoảng đều chứa không. Khoảng phân vị có cùng hai cận với R23, từ −0,000212 đến +0,001042. Không thể dùng kết quả cố định làm tiêu chí vì PQ lúc đó có thể khác đích.

Trong 2.284 lượt chênh lệch không dương khi ghép lại, 60 lượt đã không dương khi giữ hỗn hợp. Còn 2.224 lượt dương khi giữ hỗn hợp, trong đó 2.208 không thể giữ cặp cũ để ghép PQ và 16 vẫn ghép được, còn dương nếu chỉ chỉnh tỷ lệ. Xem [phân nhóm](../../artifacts/10_extension/v5/post_c3b/r33/gap_partition.csv). Không quy toàn bộ cho việc đổi cặp. Tất cả 80 lượt bỏ từng bản vẫn có chênh lệch dương khi ghép lại.

Phiên sửa r2 thành công sau lần lỗi kiểm PQ. Không đổi dữ liệu, ứng viên, ngưỡng hoặc quyết định. Đây là phân tích hồi cứu. Tổng số vòng có quyết định vẫn là 15, chưa đủ điều kiện R3.

## Bản thảo có kiểm tra ghép lại

[Trang 6](paper/main.pdf) và [Bảng 59](paper/supplement.pdf) thêm kết quả hậu kiểm R33. Giữ 41 ứng viên trong 15 vòng đã có kết quả. Toàn bộ 28 mã từ R06 đến R33 gồm chẩn đoán, đăng ký chưa có điểm và R12 dừng kỹ thuật. 184 phương án phân tích đầy đủ, 20 thuộc R12, 10 ở R29, R31 và R32. Không tính 10.000 mẫu lại như 10.000 bản độc lập. [Phản biện riêng](SELF_REVIEW_REMATCH_DRAFT.md) vẫn dự đoán reject. Chưa có xác nhận R3 trên nguồn mới. [Hướng dẫn dựng](REPRODUCE.md) có mã băm của bài, phụ lục và ZIP.

## R29 · Qua cận SSIM, trượt một thuộc tính

[Phản biện](SELF_REVIEW_R29.md) · [Bảng kết quả](../../artifacts/10_extension/v5/post_c3b/r29/review_tables.md) · [Thay đổi theo nguồn](../../artifacts/10_extension/v5/post_c3b/r29/guard_changes.json).

Trên 560 đoạn từ 80 bản Val, project29 trừ A0 có ΔPQ −0,027495 [−0,061295, +0,002006], ΔSSIM +0,201236 [+0,187914, +0,214440], ΔKL × 1.000 −0,143995 [−0,174278, −0,112724] và ΔFAD −0,056738 [−0,077233, −0,055876] theo phân vị hiệu từng lượt. So ở cùng PQ với 192 đối chứng, ΔSSIM +0,001639 [+0,000311, +0,002902]. 10.000 lượt ghép theo bản, seed 42. Không dùng cận này để suy ra ưu thế qua toàn bộ các lần phát triển.

Tỷ số clip +0,189428 [−0,038500, +0,217440] trên 96 đoạn của 63 bản. Chỉ lần bỏ 1458848 làm thay đổi quyết định điểm. Bỏ 632410 làm bright cũng trượt. Giữ cả hai. Đây là tỷ số lỗi độ phẳng phổ đã định trước, tách khỏi số mẫu tín hiệu vượt biên. Phép chiếu làm đầu ra gần nền hơn free29 về ma trận chuẩn hóa nhưng vẫn xa tham chiếu sạch hơn free29 về hiệp phương sai và độ rộng. Không đề cử, không chọn lại flat29.

Qua 16 vòng có quyết định, 42 ứng viên. Trong 214 phương án đăng ký đến R33, 187 phân tích đủ, 20 thuộc R12 dừng kỹ thuật, bảy ở R31 và R32 đang mở. R30 giữ nguyên vai trò chẩn đoán. R31 đã thu hai đầu ra khớp 560 bộ chẩn đoán. Không đọc điểm riêng để chọn. Chưa mở R3 hoặc hai tập khóa.

## R30 · Cùng 197 đối chứng cho từng ứng viên

[Kiểm riêng](SELF_REVIEW_R30.md) · [126 hàng](../../artifacts/10_extension/v5/post_c3b/r30/projection.csv). Val đã dùng, 80 bản, 560 đoạn. Khóa các kết quả trước khi đọc chẩn đoán. Khi hiệu chỉnh chung 16.548 tọa độ trên 10.000 lượt lấy mẫu lại, hai cận R16 vẫn dương với danh sách gốc và với X. Chuyển sang mọi hệ còn lại, chênh SSIM của h100k5 là −0,001233 [−0,004445, −0,000345], n100k5 là −0,002426 [−0,006399, +0,001371]. Cả hai vẫn bảo đảm khớp. Chỉ 3/42 điểm dương và không có cận dưới dương kèm bảo đảm. Phép chiếu chỉ xét tập đã khóa, không thay quyết định chọn hay CI riêng của bất kỳ vòng nào.

## R31 · Tích hợp mức và sai phân dự báo trên lưới phổ

[Phản biện](SELF_REVIEW_R31.md) · [Dữ liệu](../../artifacts/10_extension/v5/post_c3b/r31/review_tables.md). Huấn luyện một mạng trên 420 bản SonicMaster với 2.940 đoạn, không dùng PQ trong loss. Bốn đầu ra trên 560 đoạn từ 80 nguồn Val có vai trò cố định. Khi so joint31 với damp31 cùng mức làm trơn, SSIM tăng 0,007406 nhưng PQ giảm 0,021705. So với A0, ΔPQ −0,046608 [−0,080845, −0,016464], ΔSSIM +0,204285 [0,191138, 0,217268], ΔKL × 1.000 −0,128632 và ΔFAD gộp −0,053483 [−0,074079, −0,051881].

Chỉ joint31 được xét. Đủ 10.000 lượt hỗ trợ với 201 đối chứng. Chênh SSIM −0,001817 [−0,002783, −0,001111] và âm ở cả 80 lần bỏ bản. Tỷ số clip +0,376946 [−0,038918, +0,429507] trên 96 đoạn, 63 nguồn. Giữ bản 1458848 trong phép so chính. Không đề cử. Sau 17 vòng có ứng viên đã xét, 191 trong 214 phương án đăng ký qua R33 có phân tích đầy đủ, 20 giữ kỹ thuật ở R12 và ba phương án thuộc R32. Chưa huấn luyện lại bản cuối, chưa mở R3 hoặc hai tập khóa.

## Giới hạn kỹ thuật khi giữ mômen stereo

[screen20](SELF_REVIEW_SCREEN20.md) qua 36/36 ô và năm ca riêng. Ma trận trên hai kênh ở toàn sóng có sai số tương đối dưới 2,18 × 10⁻¹⁵ trước ghi khi giữ Gram, song sai số sau ghi ở ca quá tải vượt 0,0148. Tín hiệu dựng không cho biết tác động lên bản thu. [Điều kiện truy cập FMA](../../learn/v38_50_fma_permissions.md) chưa cho phép xác nhận một tập ghi âm mới.

## Đăng ký R34 trong khi R32 đang chạy

[Thiết kế](SELF_REVIEW_R34_DESIGN.md) thay cách giữ mômen trên cùng đề xuất sau tổng hợp. Qua R34 có 217 phương án đăng ký, gồm 191 đã phân tích, 20 thuộc R12 và sáu ở R32, R34 chưa xét xong. Bài tại 7b91c9c báo phạm vi qua R33. Không cộng kiểm thử dựng vào số phương án phát triển. Chưa có điểm hoặc đề cử mới.

## R32 · Cải thiện pha chưa đủ để chọn phương pháp

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r32/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r32/receipts.json) · [Phản biện](SELF_REVIEW_R32.md) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r32/review_tables.md).

Giữ biên độ của free29, xoay hai kênh cùng góc sau một lần tổng hợp và phân tích lại. Mạng fitboth cố định, teacher có prompt. Trên 560 đoạn Val của 80 bản, so với A0, common32 có ΔPQ −0,033379 [−0,067372, −0,003691], ΔSSIM +0,203154 [+0,190042, +0,216190], ΔKL × 1.000 −0,122578 [−0,159191, −0,082560], ΔFAD gộp −0,054964 [−0,075655, −0,053614]. Khoảng BCa cho ba hàng đầu và phân vị của hiệu FAD từng lượt, 10.000 lượt ghép theo bản với seed 42.

So với free29, sai số chênh pha giảm 0,0001993, khoảng của hiệu [−0,0002324, −0,0001707]. Không có đoạn trọng số bằng 0. Sai số độ rộng lại tăng. Chênh SSIM trực tiếp +0,000315 đi kèm giảm PQ. Ở cùng PQ với 204 đối chứng, chênh SSIM −0,000014 [−0,000523, +0,000014], đủ 10.000 lượt ghép được. Tỷ số clip +0,323812 [−0,039357, +0,369435] trên 96 đoạn của 63 bản vượt 0,05. [Bảng bỏ từng bản](../../artifacts/10_extension/v5/post_c3b/r32/omissions.csv) cho một lần chênh dương còn trượt clip. [Lần qua điểm](../../artifacts/10_extension/v5/post_c3b/r32/guard_changes.json) có chênh âm. Giữ đủ mọi nguồn. Không đề cử hoặc đổi sang đối chứng.

Đến R34 có 217 phương án đã đăng ký. Đã phân tích 194, giữ 20 ở R12 vì lý do kỹ thuật và ba phương án R34 đang chấm. Đã kiểm [danh mục AlbumDB](SELF_REVIEW_ALBUM_CATALOG.md), chưa chọn R3.

## Bản thảo sau R32 và bước kiểm tính độc lập

[Phụ lục](paper/supplement.pdf) trình bày R32 tại Bảng 68–71. Ba lần dựng cách ly cho kết quả giống hệt nhau trên cùng máy. Đã kiểm [sổ 241 phiên](run_index.csv), kể cả ba phiên R32. [Hướng dẫn](REPRODUCE.md) có lệnh dựng, SHA và phạm vi tái kiểm. [Bàn giao giữa kỳ](HANDOFF_FOR_TEAM_V38.md) phân biệt 44 ứng viên đã xét với 217 phương án đăng ký gồm cả đối chứng.

[Kiểm DEAM](SELF_REVIEW_DEAM.md) chỉ dùng metadata. Mười hai cặp tên nghệ sĩ và bài khớp lịch sử MedleyDB đã đo, một cặp khác khớp phần học. Chưa kiểm được từng bản ghi. Không chọn tập xác nhận. R34 đã dựng 560 đoạn mỗi nhánh và đang chấm PQ lúc 07:48 VN ngày 17/12. Chưa có phép so tổng hợp.

## R34 · Gần nền hơn nhưng xa bản sạch hơn

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r34/protocol.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r34/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r34/receipts.json) · [Phản biện](SELF_REVIEW_R34.md)

Trên 560 đoạn từ 80 bản Val, lapped34 so với A0 có ΔPQ −0,031799 [−0,066137, −0,001728] và ΔSSIM +0,203073 [0,189991, 0,216123]. Tỷ số clip +0,108033 [−0,039311, 0,125513] vượt trần. Một lần bỏ bản làm đổi quyết định điểm. Không loại bản đó. Với 207 đối chứng, chênh SSIM ở cùng PQ là −0,000255 [−0,000483, −0,000152] và âm ở cả 80 lần bỏ. 10.000 lượt ghép theo bản đều có nghiệm. Không đề cử.

So với free29, khoảng cách mômen sau xuất tới nền giảm 0,0520914 còn khoảng cách tới bản sạch tăng 0,0016489. Giữ đặc trưng nền có thể giữ cả sai số. Bốn phiên dùng 22.112,411 giây CPU cộng dồn, không huấn luyện thêm. Tới R34 có 29 mã vòng kể cả chẩn đoán, 217 phương án, 197 phân tích đủ và 20 thuộc R12 giữ kỹ thuật. [Hai danh mục giọng hát](SELF_REVIEW_VOICE_CATALOG.md) chưa đủ bằng chứng độc lập và quyền dùng.

## Bản thảo sau R34

[Bảng 6 trong bài chính](paper/main.pdf) giữ hệ số hiệu chỉnh cố định. Trong 42 ứng viên, số trường hợp luôn có nghiệm ghép PQ tăng từ 17 lên 30, trong khi số cận dương giảm từ hai xuống không. [Bảng 72–75](paper/supplement.pdf) ghi riêng kết quả mômen. Dấu của điểm lapped34 đổi sau khi thêm đối chứng, cận dưới đã âm từ trước. [Tự phản biện](SELF_REVIEW_MOMENT_DRAFT.md) vẫn dự đoán reject. [Ba bản dựng](REPRODUCE.md) trùng byte. Sổ 245 phiên giữ nguyên 241 dòng cũ.

## Đăng ký R35

Đã kiểm [biên nhận bản dựng R34](paper/build_inputs_r34.json) với bản nguồn 246ea94. [R35](SELF_REVIEW_R35_DESIGN.md) đăng ký ba phương án gồm hai đối chứng và một ứng viên mới. Tính cả đăng ký này có 30 mã vòng, 220 phương án, trong đó 197 đã phân tích, 20 giữ kỹ thuật và ba chưa có kết quả. Số ứng viên đã có quyết định vẫn là 45. Chưa huấn luyện lại cấu hình cuối.

## R35 · Phép học và ba phiên dựng

[Đã học hai hồi quy](SELF_REVIEW_R35_FIT.md) trên 420 bản với 2.940 cặp. Một phiên CPU dùng 669,836 giây trong mã học. Nạp lại đúng, sai số phương trình đều dưới 1e−9. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r35/training.json) gắn bộ hệ số với mã và dữ liệu. Ba phiên share35, linear35 và mean35 đã nhận cùng bộ hệ số. Chưa có số đo đánh giá R35 tại mốc này. Chưa có quyết định mới về V5.

## R36 · Kiểm thời điểm hiệu chỉnh

Đã đăng ký [hai phương án](SELF_REVIEW_R36_DESIGN.md) trước khi xem điểm R35. Tổng cộng 31 mã vòng từ R06 đến R36 kể cả chẩn đoán, 222 phương án đăng ký, 197 đã phân tích, 20 giữ kỹ thuật ở R12 và 5 chưa có điểm. Chưa cộng các lần chạy vào số ứng viên đã được xét. R35 xét trước. R36 chỉ xét agree36 với 212 đối chứng gồm uniform36 có cùng năng lượng thay đổi trước ép kiểu. Không mở tập xác nhận. [Kiểm kê Chopin](SELF_REVIEW_CHOPIN_CATALOG.md) ghi nhận thông tin tác phẩm mâu thuẫn và thiếu căn cứ nối quyền với từng tệp.

## Rà soát trước khi có kết quả gộp

[Screen21](SELF_REVIEW_SCREEN21_PREFLIGHT.md) chỉ kiểm khả năng thực hiện một lệnh thay đổi phổ trên tín hiệu dựng. Đã tách tác dụng của mức tham chiếu khỏi kiểm tổng hàng ở công suất rất nhỏ trước khi đo. [Bộ xuất R36](../../scripts/v38/agreement_tables.py) đọc được các trường giả lập của phép so cùng năng lượng, có kiểm trật tự quyết định R35. Phải thử bằng kết quả thật sau phản biện. Không tính các ca kiểm mã vào thí nghiệm. [Kiểm danh mục](SELF_REVIEW_ENSEMBLE_CATALOG.md) ghi nhận mọi bài JazzSAMBA dùng chung hai người chơi và quyền từng tác phẩm chưa được xác minh. Không mở bản thu.

## Kiểm bổ sung khi R35 và R36 đang chạy

[Phân tích trước đo](../../learn/v38_61_mel_after_export.md) cho cận của mức giảm mục tiêu do ghép dải. Hai phép giải có thể cho cùng giá trị ngay cả khi dải chồng lấn. Cận này không chứng minh cải thiện trên dạng sóng. [Screen21](SELF_REVIEW_SCREEN21_PREFLIGHT.md) đã đóng gói sau khi kiểm đăng ký, chưa cấp lúc 18:07 VN. [Hai kho lưu trữ](SELF_REVIEW_CONCERT_CATALOG.md) chưa đủ căn cứ về độc lập từng bản và điều kiện sử dụng. Giữ hai tập khóa đóng. Chưa có điểm gộp R35 hoặc R36.

## Nguy cơ sai đơn vị xác nhận

Một bản thu có thể xuất hiện ở nhiều mục lưu trữ. Trong [bốn mục kiểm sâu](SELF_REVIEW_NETLABELS.md), một cặp có cùng chữ ký WAVE gốc và hai chữ ký MP3 khác nhau. Không coi hai tệp đó là hai nguồn. Ở khâu thống kê, nếu sắp lại mã đoạn mà để mã bản thu theo thứ tự cũ, tỷ số gộp có thể giữ nguyên dù khoảng tin cậy đổi. [Thiết kế screen22](SELF_REVIEW_SCREEN22_DESIGN.md) kiểm riêng trường hợp này bằng mã dựng. Chưa có tập xác nhận mới hoặc kết luận về cấu hình cuối.

## Kiểm phép giải Mel

[Screen21](SELF_REVIEW_SCREEN21.md) đạt năm phép thử và 24 tổ hợp. So với tổng hàng, mức giảm mục tiêu chuẩn hóa lớn nhất trên nhiễu ngắn và dài lần lượt là 0,000100236 và 0,000128559. Đây là cực đại theo khung trước tổng hợp. Chưa biết hiệu quả với bản thu. Chưa có R37. Phiên dựng share35 đã thu và kiểm đủ 560 đoạn của 80 bản, chưa gộp với hai đối chứng.

## Đối chiếu phép ghép theo nguồn

[Screen22](SELF_REVIEW_SCREEN22.md) đã kiểm 302.736 giá trị ở hai trường dày và 12.720 tra cứu lỗi thưa. 480 phép kiểm thống kê cho tám hệ mỗi ca có sai lệch lớn nhất bằng 0. Toàn bộ là mã nguyên dựng. Không có phép thử âm thanh hoặc ứng viên mới.

## R35 · Sai số cân bằng giảm nhưng lỗi stereo vượt ngưỡng

[share35](SELF_REVIEW_R35.md) học tỷ lệ công suất mid/side theo dải trên 420 bản. Trên 560 đoạn của 80 bản Val, sai số cân bằng sau xuất giảm 0,010992 dB [0,008873, 0,013761] so với hồi quy không có tích chéo. Khi so với free29, sai số cân bằng giảm 0,055342 dB nhưng sai số độ rộng tăng 0,004404. [Các phép so ghép](../../artifacts/10_extension/v5/post_c3b/r35/review_tables.md) dùng 10.000 lượt theo bản, seed 42. Điểm PQ 7,614243, SSIM 0,802006, KL × 1.000 bằng 0,719271 và FAD gộp 0,078020.

| Phép kiểm | Điểm | KTC95 | Nhận định |
|---|---:|---:|---|
| ΔPQ với A0 | −0,032609 | [−0,066200, −0,002911] | Đạt ở điểm, khoảng còn chứa mức dưới sàn |
| ΔSSIM với A0 | +0,203893 | [+0,190789, +0,216905] | Đạt |
| Clip, 96 đoạn của 63 bản | +0,160777 | [−0,038026, +0,185005] | Trượt ở điểm |
| Stereo, 81 đoạn của 47 bản | +0,095228 | [+0,064720, +0,118853] | Trượt cả khi bỏ từng bản |
| ΔSSIM cùng PQ, 208 hệ cũ | +0,000407 | [−0,000292, +0,001188] | Chỉ mô tả |
| ΔSSIM cùng PQ, đủ 210 đối chứng | −0,000033 | [−0,000292, +0,000027] | Trượt cận |

Cả hai danh sách có nghiệm ở mọi lượt. Thêm mean35 và linear35 làm biên tăng trong 8.958 lượt. Có 7.314 lượt đổi dấu từ dương sang âm ngoài biên số học. [Bỏ từng bản](../../artifacts/10_extension/v5/post_c3b/r35/omissions.csv) cho hiệu cùng PQ luôn âm. Chỉ khi bỏ nguồn 1458848 thì clip qua ngưỡng. Không loại bản nào. Năm phiên riêng dùng tổng 21.896,090274 giây CPU. Không đề cử hoặc thay bằng đối chứng. Qua R35 có 30 mã vòng gồm cả chẩn đoán, 220 phương án đăng ký, 200 phân tích và 20 giữ kỹ thuật ở R12. Hai phương án R36 đã đăng ký riêng, chưa xét.

[Screen23](SELF_REVIEW_SCREEN23.md) qua năm phép kiểm và 12 ca dựng. Trên nhiễu dài, hai bộ giải cùng lệnh cho chênh hình dạng tuyệt đối trung bình 0,00363115 dB sau xuất. Mốc này chỉ kiểm tính phân biệt được của phép xử lý. Không thêm ứng viên hoặc điểm phát triển.

# Một hệ có thể tăng SSIM ở cùng PQ và vẫn làm sai thuộc tính âm thanh

**Chưa chốt V5.** Trên 560 đoạn từ 80 bản thu phát triển, 29 trong 45 ứng viên thuộc 19 vòng đã xét đạt ngưỡng tuyệt đối. Năm ứng viên vượt cận dưới về độ tương đồng cấu trúc trên phổ log-Mel (SSIM) khi so cùng chất lượng sản xuất dự đoán (PQ). Chưa có ứng viên nào đạt cả hai.

## Vì sao chưa chọn?

A0 là SonicMaster dùng prompt mô tả suy hao. Lõi hybrid M0 kết hợp đầu vào và teacher. Bước sau có thể sửa dạng sóng trên mọi đoạn hoặc quyết định đoạn nào giữ bản đã sửa. Khi chỉ thay cách sửa phổ, R13 tăng PQ và SSIM trong 24 phép so có cùng quyết định theo đoạn. Chính bộ sửa áp dụng trên mọi đoạn đã là đối chứng mạnh.

Trong R15, g100k5 lấy trung bình bốn dự đoán sau khi hoàn tác biến đổi dấu và đổi kênh. Hiệu SSIM cùng PQ là +0,000657 [0,000185, 0,001128]. Tuy nhiên tỷ số sai số stereo vượt A0 là 0,331704 so với ngưỡng 0,05. SSIM được tính trên trung bình hai kênh và không giữ phần chênh lệch trái phải.

R16 học ba phân vị của mức phổ sạch. n100k5 chỉnh về trung vị. h100k5 chỉ thay đổi khi mức phổ nằm ngoài khoảng dự báo. So với 162 đối chứng, cả hai có cận dưới SSIM dương sau hiệu chỉnh. Có đối chứng ở cùng PQ trong cả 10.000 lượt lấy mẫu lại theo nguồn.

| Phương án | ΔPQ so A0 | ΔSSIM cùng PQ [KTC 95%] | Cận dưới điều chỉnh | Điều kiện trượt |
|---|---:|---|---:|---|
| n100k5 | −0,054183 | 0,005483 [0,004150 … 0,006935] | 0,003961 | PQ, airy, boom |
| h100k5 | −0,034331 | 0,002747 [0,001687 … 0,004633] | 0,001557 | clip |

Riêng h100k5, tỷ số clip bằng 0,105700 [−0,038448 … 0,122794] ở 96 đoạn thuộc 63 bản thu. Chỉ một lần bỏ nguồn làm thay đổi kết luận, tỷ số khi đó bằng −0,025396. Vẫn giữ đầy đủ dữ liệu. Cổng này xét sai số độ phẳng phổ trên nhóm mang nhãn clip. Nó không đếm số mẫu bị cắt đỉnh.

## Vì sao một bản thu có ảnh hưởng lớn?

[Chẩn đoán R19](../SELF_REVIEW_R19.md) cho thấy một bản thu chiếm 86,87% tổng sai số đầu vào ở nhóm clip. Trong 10.000 lượt lấy mẫu lại, h100k5 qua tiêu chí này ở cả 3.670 lượt vắng bản thu đó và trượt ở mọi lượt có mặt nó. Bỏ bản thu đó đổi riêng quyết định clip của 24 trong 164 hệ. Đây là phân tích sau khi đã quan sát độ nhạy, trên cùng dữ liệu. Giữ đủ bản thu và mọi tiêu chí gốc.

## Có thể giữ riêng kênh hiệu không?

[R17](../SELF_REVIEW_R17.md) tách kênh tổng và hiệu. Giữ kênh hiệu của hai dự đoán không đổi thứ tự trái phải giúp đưa tỷ số lỗi stereo xuống 0,014600 ở b100k5 và 0,014605 ở e100k5. Cả hai qua ngưỡng 0,05. Sai số độ rộng giảm nhưng khoảng cách giữa hai ma trận phổ lại tăng 0,031164 [0,018779, 0,047706] ở e100k5 so với power17, khi kênh tổng được giữ cố định. Chỉ một tỷ số chưa mô tả hết quan hệ giữa hai kênh.

| Phương án | Hiệu SSIM ở cùng PQ với 167 đối chứng [KTC 95%] | Cận dưới điều chỉnh |
|---|---|---|
| b100k5 | +0,000124 [−0,002728, +0,000344] | −0,003560 |
| e100k5 | +0,000231 [−0,002601, +0,000564] | −0,003400 |

Cả hai cận âm. Dù các phép bỏ riêng từng bản thu đều cho điểm dương, khi lấy mẫu lại nhiều nguồn thì lợi ích vẫn chưa chắc chắn. Không đề cử phương án nào.

[R22](../SELF_REVIEW_R22.md) đếm riêng những đoạn e100k5 giảm lỗi độ rộng nhưng tăng lỗi ma trận so với power17. Hiện tượng này có trên 53/81 đoạn gắn nhãn stereo và 198/560 đoạn khi xét toàn tập. Đây là phân tích sau khi đã biết chênh lệch trung bình. Không suy ra người nghe thích hệ nào.

## Khi cả hai hệ đều có PQ thấp

[R18](../SELF_REVIEW_R18.md) kết hợp đầu vào và đầu ra SonicMaster bằng bộ lọc phức, rồi trộn với hệ chỉnh phổ R13. So với 173 đối chứng cùng PQ, f100k5 tăng SSIM +0,000600 [0,000300 … 0,000816]. Tuy nhiên PQ so với A0 thay đổi −0,173290 [−0,220672 … −0,131996]. Ngay cả đầu trên vẫn thấp hơn sàn của nhóm. Ứng viên cũng trượt 6 kiểm tra thuộc tính, trong đó có stereo. Cả hai đầu mút so khớp đều trượt ngưỡng tuyệt đối.

## Nếu giữ cố định bản thu thì kết quả có đổi không?

[R24](../SELF_REVIEW_R24.md) đối chiếu các phiên bản của 47 bản thu có cả hai nhóm. So với power17, e100k5 giảm sai số độ rộng đồng thời tăng sai số ma trận ở 64,36% phiên bản gắn nhãn stereo và 31,81% phiên bản còn lại khi lấy trung bình theo bản thu. Hiệu 32,55 điểm phần trăm [18,25, 45,73]. Cả hai nhóm đều có hai kênh. Không thể tách ảnh hưởng của các suy hao đi kèm từ phép so này.

## Giữ năng lượng theo tần số có đủ không?

[R20](../SELF_REVIEW_R20.md) dùng mạng dự đoán cách chia năng lượng theo thời gian trong từng dải. time20 giữ tổng năng lượng mỗi bin trước khi tổng hợp. ΔPQ so với A0 bằng −0,045944 [−0,081210, −0,016368], qua ngưỡng điểm. Khi khớp PQ với 178 đối chứng, ΔSSIM +0,000263 [−0,000899, 0,000640]. Dù cả 80 lần bỏ một nguồn đều cho hiệu dương, cận vẫn âm và tỷ số clip 0,579400 vượt trần 0,05. Giữ mọi nguồn.

## Độ chắc chắn và phần chưa có

Đến R20, nhóm đã đăng ký 189 phương án trong 15 vòng, đo ít nhất một phần 173 phương án và phân tích đủ 169. R22, R24, R25 và R27 chỉ chẩn đoán. Tính đến R34, có 29 mã vòng từ R06, gồm cả chẩn đoán. Nhóm đã phân tích đủ 197 trong 217 phương án đã đăng ký. R12 dừng kỹ thuật sau 4 trong 20 đầu ra nên giữ lại cả 20, không xét chọn. Trong ba phương án ở [R34](../SELF_REVIEW_R34.md), chỉ lapped34 được xét làm ứng viên. Hai phương án còn lại là đối chứng. Số phương án gồm cả các đối chứng mới và các phép chọn chẩn đoán. Các phép so dùng lại validation chính thức. Phần học gồm 420 bản thu riêng. [Có 15 bản đánh giá](../R3_SOURCE_AUDIT.md) trùng tên ghi công với phần học. Chưa chứng minh khả năng khái quát sang nghệ sĩ mới hoặc sở thích người nghe.

[R25](../SELF_REVIEW_R25.md) kiểm thêm lựa chọn trả lại âm thanh suy hao X. Cả bốn cận dương đều còn dương. Với n100k5, lợi thế ở cùng PQ giảm từ 0,005483 xuống 0,003340 [0,002410, 0,004251]. Không có ứng viên nào đạt đồng thời. Bảng 45 và tệp Input_policies.csv kèm phụ lục ghi kết quả. [Kiểm thêm trên Val](../SELF_REVIEW_SCREEN06.md) cho thấy cả 133 quy tắc giữ nguyên quyết định khi tính lại sáu cột đầu vào từ nhạc.

[R27](../SELF_REVIEW_R27.md) kiểm độ nhạy khi cả PQ và SSIM có sai số. Với X, 18/37 ứng viên luôn có hỗn hợp cùng PQ trong miền đã dựng. Trong bốn trường hợp ở Bảng 45, chỉ n100k5 và h100k5 còn cận dương. g100k5 có thể mất đối chứng cùng PQ, còn f100k5 có miền chênh đi qua 0. Xem Bảng 46 và Projection_policies.csv. Đây là phân tích bổ sung sau khi đã biết R25. Không thay luật chọn hoặc coi là xác nhận mới.

[R30](../SELF_REVIEW_R30.md) so từng ứng viên trong 42 ứng viên đầu với 197 hệ còn lại. Giữ độ rộng khoảng theo danh sách lớn hơn mà vẫn dùng đối chứng cũ thì hai cận dưới vẫn dương. Khi mở rộng đối chứng, chênh SSIM của n100k5 chuyển từ +0,003340 xuống −0,002426, còn h100k5 từ +0,002747 xuống −0,001233. Cả hai vẫn ghép được PQ. Bảng 6 ở bài chính và Bảng 63–64 của phụ lục cho thấy danh sách đối chứng có thể đổi kết luận ngay cả khi vẫn so ở cùng mức chất lượng dự đoán.

## Tám ứng viên ngoài nhóm đã kiểm độ nhạy ở R27

| Ứng viên | Chênh SSIM ở cùng PQ [KTC 95%] | Vì sao chưa chọn |
|---|---|---|
| [balance21](../SELF_REVIEW_R21.md) | −0,000677 [−0,001564, +0,000191] | Tỷ số clip 0,170597. ΔPQ −0,049992 vừa đủ trên mẫu đầy đủ |
| [blend26](../SELF_REVIEW_R26.md) | −0,104811 [−0,112040, −0,097870] | Mạng dạng sóng đã huấn luyện đủ 16 epoch. Phép phối trượt PQ, SSIM, KL và 12 thuộc tính |
| [rise28](../SELF_REVIEW_R28.md) | +0,000261 [−0,000267, +0,000583] | Tỷ số clip 0,106087. Cận dưới SSIM âm |
| [shape23](../SELF_REVIEW_R23.md) | +0,000136 [−0,000212, +0,001042] | Qua mọi ngưỡng tuyệt đối. Khoảng tin cậy vẫn chứa 0 khi so với 188 đối chứng |
| [project29](../SELF_REVIEW_R29.md) | +0,001639 [+0,000311, +0,002902] | Trượt clip 0,189428 so với ngưỡng 0,05 |
| [joint31](../SELF_REVIEW_R31.md) | −0,001817 [−0,002783, −0,001111] | Trượt clip 0,376946 và có chênh âm ở cả 80 lần bỏ từng bản |
| [common32](../SELF_REVIEW_R32.md) | −0,000014 [−0,000523, +0,000014] | Trượt clip 0,323812 và khoảng chứa 0 |
| [lapped34](../SELF_REVIEW_R34.md) | −0,000255 [−0,000483, −0,000152] | Trượt clip 0,108033 và chênh âm ở cả 80 lần bỏ từng bản |

Phép chiếu của project29 làm ma trận stereo gần tín hiệu nền hơn so với free29, nhưng sai số hiệp phương sai và độ rộng so với bản sạch đều tăng. Độ gần với tín hiệu nền có thể giữ cả sai số sẵn có. Tỷ số clip ở đây dùng sai số độ phẳng phổ. Chỉ khi bỏ bản có đóng góp lớn nhất vào mẫu số thì tỷ số mới đạt. Giữ đủ 80 bản trong đánh giá.

## Vì sao bỏ từng bản thu đều đạt mà vẫn chưa chọn shape23?

Hệ này giữ trung bình cộng và trung bình nhân của công suất phổ stereo trong từng khung trước khi tổng hợp. So với A0, PQ giảm 0,031705 và SSIM tăng 0,202503. Tỷ số lỗi lớn nhất là 0,032678 ở nhóm airy, dưới trần 0,05.

Khi bỏ lần lượt từng bản thu, cả 80 lần đều cho chênh lệch SSIM dương ở cùng PQ. Khi lấy mẫu lại, nhiều bản có thể xuất hiện lặp lại hoặc vắng mặt cùng lúc. Nhóm tìm lại hỗn hợp đối chứng tốt nhất ở cùng PQ trong từng lượt. Cả 10.000 lượt đều có đối chứng phù hợp, nhưng cận dưới âm. Vì vậy chưa đủ bằng chứng về lợi thế của shape23. Xem Bảng 57 và 58 của phụ lục cùng tệp Shape_policies.csv.

[Phân tích R33](../SELF_REVIEW_R33.md) ở Bảng 59 dùng lại cùng các mẫu. Có 2.284 lượt shape23 không hơn đối chứng sau khi ghép lại. Trong số đó, 2.224 lượt vẫn cho chênh dương nếu giữ cả hai hệ và tỷ lệ ban đầu. Nhưng ở 2.208 trong 2.224 lượt này, không thể phối hai hệ cũ theo bất kỳ tỷ lệ nào để đạt đúng PQ đích. Chỉ 16 lượt còn lợi thế khi thay tỷ lệ để khớp PQ và mất lợi thế khi xét thêm các hệ khác. Việc giữ nguyên hỗn hợp có thể làm lệch PQ. Không dùng kết quả đó để chọn lại shape23.

## Mạng đã huấn luyện có giúp chốt V5?

R31 đã học trên 2.940 đoạn của 420 bản SonicMaster trong 10 epoch. Mạng dự báo mức và sai phân theo cả thời gian lẫn tần số. Cách kết hợp cho SSIM cao hơn và PQ thấp hơn từng cách chỉ dùng một phần thông tin. Khi so cùng PQ, 198 hệ lịch sử và 201 hệ đầy đủ đều cho cùng kết luận bất lợi ở Bảng 66. Không chọn một nhánh đối chứng làm ứng viên sau khi thấy điểm. Chưa huấn luyện lại V5 cuối.

## Giảm sai số pha có đủ để chọn V5?

[R32](../SELF_REVIEW_R32.md) dùng cùng một góc xoay cho cả hai kênh ở từng ô thời gian và tần số. So với free29, common32 giảm sai số chênh pha sau khi xuất tệp 0,0001993 [0,0001707, 0,0002324]. Sai số độ rộng lại tăng nhẹ. Chưa có căn cứ kết luận người nghe thích cách xử lý này.

So với A0, PQ thay đổi −0,033379 và SSIM tăng 0,203154. Khi ghép cùng PQ với 204 đối chứng, chênh SSIM còn −0,000014 [−0,000523, +0,000014]. Tỷ số clip là 0,323812 trên 96 đoạn thuộc 63 bản, vượt trần 0,05. Trong 80 lần bỏ lần lượt từng bản để kiểm tra độ nhạy, không lần nào cùng đạt các ngưỡng điểm và có chênh dương. Giữ mọi bản và không đề cử common32. Xem Bảng 68 đến 71, [các hệ](generated/r32_policies.csv) và [các phép đo ghép](generated/r32_diagnostics.csv).

## Giữ đặc trưng của bản nền có đưa âm thanh gần bản sạch hơn?

[R34](../SELF_REVIEW_R34.md) điều chỉnh free29 để giữ năng lượng và quan hệ giữa hai kênh của b100k5 trên từng khối. Khi đo lại sau xuất, khoảng cách đến b100k5 giảm 0,0520914 còn khoảng cách đến bản sạch tăng 0,0016489. Mỗi phép đo chia cho năng lượng của bản tham chiếu tương ứng. Không so trực tiếp hai độ lớn hoặc suy ra chất lượng nghe.

Với 205 đối chứng cũ, lợi thế ước tính là +0,000259 [−0,000470, +0,000834]. Khi thêm energy34 và direct34, chênh chuyển sang âm dù vẫn ghép được PQ ở cả 10.000 lượt. Cận dưới vốn đã âm trước khi thêm hai đối chứng. Tỷ số clip dùng sai số độ phẳng phổ trên 96 đoạn gắn nhãn, khác với số mẫu vượt biên trước khi xuất. Bảng 72–75 trình bày [208 hệ kể cả ứng viên](generated/r34_policies.csv) và [chẩn đoán](generated/r34_diagnostics.csv). Bảng 74 ghi phân vị các hiệu FAD trên embedding gộp từng lượt. Đoạn 38.1 ghi riêng ước lượng và khoảng jackknife.

Tám ứng viên bổ sung đều dùng lại tập phát triển. Chưa có xác nhận độc lập mới, phiếu nghe thật hoặc điểm Official Test. Locked Confirm vẫn đóng.

[Bài tiếng Anh](main.pdf) · [Phụ lục](supplement.pdf) · [Nguồn số liệu](SOURCE_MAP.md) · [Kiểm trích dẫn](CITATION_CHECK.md) · [Phản biện](../SELF_REVIEW_MOMENT_DRAFT.md) · [Báo cáo](../REPORT_V38.md)

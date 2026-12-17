# Các đối chứng cần dựng mới nếu có ứng viên R3

**Bản kiểm phụ thuộc, chưa có ứng viên hoặc dữ liệu xác nhận.** [Mã đối chiếu](../../scripts/v38/control_roster.py) chỉ đọc giao thức đã commit và các biên nhận R10, R13, R16, R18, R20 và R26. Không đo chất lượng. Không dùng danh sách dưới đây để chọn giữa các ứng viên. [Quyết định phát triển](../../scripts/v38/eligibility.py) cần có biên nhận đầy đủ và phản biện riêng.

## Đếm đầu ra và chính sách

Một chính sách có thể chọn giữa hai tệp đã dựng từ cùng nguồn. Tính riêng số đầu ra trực tiếp cần tạo và số chính sách cần đánh giá. Không dùng lại điểm, chỉ số hàng hay mặt nạ 560 đoạn từ Val.

| Giả định về ứng viên duy nhất | Đối chứng | Chính sách tính điểm kể cả ứng viên | Dạng sóng trực tiếp cần có mỗi đoạn | Chính sách có quyết định dùng A0 |
|---|---:|---:|---:|---:|
| [R15](../../artifacts/10_extension/v5/post_c3b/r15/protocol.json) với g40k5, g50k5, g65k5 hoặc g75k5 | 154 | 155 | 20 | 136 |
| R15 với g100k5 | 154 | 155 | 20 | 135 |
| [R16](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) với n100k5 hoặc h100k5 | 162 | 163 | 24 | 139 |
| [R17](../../artifacts/10_extension/v5/post_c3b/r17/protocol.json) với b100k5 hoặc e100k5 | 167 | 168 | 29 | 139 |
| [R18](../../artifacts/10_extension/v5/post_c3b/r18/protocol.json) với f100k5 | 173 | 174 | 35 | 139 |
| [R20](../../artifacts/10_extension/v5/post_c3b/r20/protocol.json) với time20 | 178 | 179 | 40 | 139 |
| [R21](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) với balance21 | 183 | 184 | 45 | 139 |
| [R23](../../artifacts/10_extension/v5/post_c3b/r23/protocol.json) với shape23 nếu đủ điều kiện | 188 | 189 | 50 | 139 |
| [R26](../../artifacts/10_extension/v5/post_c3b/r26/protocol.json) với blend26, kể cả X có sẵn | 182 | 183 | 44 | 139 |

Ở hàng đầu cần dùng dạng sóng g100k5 khi bộ chọn giữ đầu ra đã chỉnh. Chính sách luôn áp dụng g100k5 không thuộc tập đối chứng trong hàng đó. Không chấm riêng một ứng viên thứ hai. Ở R16, n100k5 và h100k5 dùng cùng mạng dự báo với hai đầu vào. R17 giữ cả hai đầu ra này làm đối chứng. Nếu cần xác nhận, chỉ một trong b100k5 và e100k5 được xét. Bốn lượt dự đoán thô để ghép tổng và hiệu được dùng chung với R15. Các tiền tố n và h ở R08 là luật điều biến với ngưỡng khác. Kiểm theo mã đầy đủ và vòng đăng ký. Không phân loại chỉ theo ký tự đầu.

## Tham số có thể giữ và dữ liệu phải thay

- Đã đối chiếu các bộ tham số với tệp lưu riêng. SHA-256 tuyến tính M3 là 015ca41f876987214df5466bfd2e05752fcc3967891f5025c831aad2fcbc30dd theo [R10](../../artifacts/10_extension/v5/post_c3b/r10/protocol.json). SHA-256 mô hình Q là b20a9ca27ad3b4ad6200ae57f3b6eedb765626b25731f0e36d4f39aba4185dd8 theo [biên nhận fit](../../artifacts/10_extension/v5/post_c3b/r10/receipts.json). Bộ chỉnh paired SHA-256 016df4ae08a9c4fc7c39e291da06b603a4a740fff7a8a78f9c5a3ccc4d838214 khớp [R13](../../artifacts/10_extension/v5/post_c3b/r13/training.json). Ba tệp NPZ của R16 đã kiểm với [biên nhận huấn luyện](../../artifacts/10_extension/v5/post_c3b/r16/training.json), gồm fitboth, fitx và fits. Ba mạng của [R18](../../artifacts/10_extension/v5/post_c3b/r18/training.json) có mã băm riêng cho fitphase, fitreal, fitpower. simple18 không dùng mạng mới, direct18 dùng fitphase và không dùng đầu ra paired. Xác nhận mới phải tính lại các đặc trưng của chính dữ liệu mới. Không đưa tệp hệ số, trọng số hay khóa vào Git.
- Tính lại utility, độ tương đồng với đầu vào, độ biến thiên điều biến và các đặc trưng M3 chỉ từ tín hiệu mới. Dùng hệ số chuẩn hóa, hệ số tuyến tính, cây và ngưỡng đã học. [Mã Q](../../scripts/v38/method10.py) nhận giá trị đặc trưng, không sử dụng quyết định cũ. [Bản M3 gốc](../../scripts/v37/m3route.py) có kích thước cố định cho Val, không thể dùng trực tiếp cho mẫu có cỡ khác.
- Hai đối chứng R1_matched_k0 và R1_matched_k5 dùng thứ hạng rủi ro theo lô với số vị trí bằng số đoạn có utility dưới 0,5. Đây là quy tắc phụ thuộc lô. Phải khóa thứ tự định danh, xử lý hòa và thời điểm cố định quyết định trước khi chấm. Nếu mục tiêu là chính sách đã triển khai trên đoàn hệ, giữ mặt nạ mới cố định sau suy luận rồi mới lấy mẫu lại theo nguồn như trong R10. Không mô tả đây là quy tắc độc lập từng đoạn. Không lấy thứ hạng đã quan sát trên Val hoặc chọn ngưỡng từ điểm của đoàn hệ mới.
- Chạy lại bộ chấm đã khóa trên từng dạng sóng mới, tự ghép đúng hàng sau khi đã cố định quyết định. FAD dùng cả tập embedding đúng theo từng lượt. Không trộn điểm FAD tuyến tính hoặc lấy trung bình FAD theo clip.

## Việc còn thiếu trước khi xác nhận

Phải có một ứng viên đạt R2 và phản biện, đối chiếu lại các đối chứng áp dụng được theo giả thuyết, chuẩn bị mã suy luận độc lập với kích thước mẫu và kiểm parity trên dữ liệu phát triển được phép. Phải kiểm [lịch sử và nguồn](R3_SOURCE_AUDIT.md), quyền từng bản thu, trùng âm thanh, nghệ sĩ, tác phẩm và bằng chứng không giao. Giao thức R3 riêng cần khóa trước cách chọn và thay nguồn, kích thước mẫu, suy hao và prompt, các SHA, đối chứng, thống kê và điều kiện dừng trước khi sinh dữ liệu. Không tái dùng MAESTRO r05 hoặc C5, không truy cập hai tập khóa để đối chiếu. Nếu thiếu chứng cứ độc lập, không gọi kết quả là xác nhận.

## Kiểm mã chọn trước khi suy luận trên nguồn mới

[Hàm với số đoạn bất kỳ](../../scripts/v38/frozen_routes.py) và [phạm vi dự kiến kiểm](SELF_REVIEW_SCREEN03_DESIGN.md) tách khóa phá hòa khỏi thứ tự đọc tệp. Ứng dụng thực tế cần tạo khóa trước khi xem tín hiệu, tính quyết định một lần trên đầy đủ lô đã đăng ký rồi ghép chính sách. Không mang thứ tự mẫu cũ sang tập mới. Quy tắc theo lô cần báo riêng khi diễn giải kết quả cho từng bản nhạc.

Đã [kiểm mã với chín cỡ lô](SELF_REVIEW_SCREEN03.md). Không thấy thay đổi quyết định ngoài dự kiến. Xem phần kiểm M3 từ tín hiệu thật bên dưới. Các trường hợp kiểm thử không thay cho xác nhận.


[Kiểm trích đặc trưng](SELF_REVIEW_SCREEN04_DESIGN.md) tách mạng utility của V5 khỏi bộ giải mã, sử dụng tín hiệu phát triển. [Đã kiểm 139 quyết định](SELF_REVIEW_SCREEN04.md) sau khi trích đủ 30 đặc trưng trên tín hiệu phát triển. Hai đặc trưng khác của các đối chứng cũ vẫn lấy từ bộ đệm. Xác nhận trên nguồn mới phải tính lại mọi đầu vào.

## Kiểm hai đặc trưng từ tín hiệu gốc

[Thiết kế screen06](SELF_REVIEW_SCREEN06_DESIGN.md) tách S đã căn của khối utility khỏi S chưa căn của hai đặc trưng so với tín hiệu đầu vào. [Mô đun mới](../../scripts/v38/observed06.py) dùng chung một phổ Mel cho mỗi dạng sóng, còn [bộ chọn](../../scripts/v38/frozen_routes.py) nhận các giá trị phù hợp. Chỉ kiểm sự đồng nhất của 133 luật cục bộ trên dữ liệu phát triển, không suy ra xác nhận toàn tuyến. Không mang hai cột đã đo hoặc mặt nạ Val sang cohort mới.

## Ghép hồ sơ sau khi có quyết định

[Thiết kế screen07](SELF_REVIEW_SCREEN07_DESIGN.md) kiểm việc xáo độc lập thứ tự bảng của từng đầu ra. Bản đăng ký tương lai cần giữ mã băm của thứ tự, ánh xạ nguồn, danh sách cánh và quyết định trước khi ghép điểm. Dùng cùng mặt nạ cho các trường của một đoạn, kể cả embedding. Tính FAD trên các hàng đã chọn và cùng bội số nguồn trước khi lấy hiệu hai hệ. Hồ sơ màu phổ theo thuộc tính cần chỉ rõ miền hợp lệ của từng chỉ số riêng. Cấm xem giá trị thiếu là sai số bằng không. Chưa có tập xác nhận mới.

[Kiểm screen07 đã qua](SELF_REVIEW_SCREEN07.md) trên dữ liệu dựng ở bốn lược đồ, hai cỡ nguồn. Trong bốn lược đồ đã kiểm, chỉ f100k5 và time20 còn có thể được xem xét theo thứ tự nếu đạt R2. Cả hai ứng viên R17 đã trượt và vẫn là đối chứng. Không dùng các kiểm thử này để mở bất kỳ nội dung R3 nào.

## Lược đồ R21

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) thêm năm dạng sóng trực tiếp vào 40 dạng sóng của R20. Nếu balance21 đủ điều kiện, cần đúng 183 đối chứng, 184 hệ tính cả ứng viên, 45 đầu ra trực tiếp và 139 chính sách dùng quyết định. Không phát sinh mạng mới. Cần kiểm riêng lược đồ này trên dữ liệu dựng trước xác nhận vì screen07 không có R21.

## Sai số chỉ tồn tại ở một số đoạn

[screen09](SELF_REVIEW_SCREEN09_DESIGN.md) tách miền áp dụng khỏi giá trị sai số thật. Không lấy nhãn từ các hàng còn lại sau khi chấm. Khóa quyết định và thứ tự đoạn trước khi đọc các trường đánh giá. Loại bỏ cách điền 0 cho ô trống. Nhóm thiếu sai số hợp lệ cần kiểm kỹ thuật riêng, không tự giảm số mẫu. Không cấp quyền chấm trên dữ liệu thật.

[Đã kiểm R21](SELF_REVIEW_SCREEN08.md) trên lô 12 và 40 nguồn dựng với 45 đầu ra. [Kiểm thuộc tính](SELF_REVIEW_SCREEN09.md) đã qua trên cả ba lược đồ gồm 174, 179, 184 hệ. Không được coi dữ liệu dựng là kết luận về điểm thật, giấy phép, độ phủ hoặc độc lập của một tập xác nhận.

## Trường hợp R26

Đây là nhánh từ tập đã đo qua T. X cùng ba đầu ra mới đưa số đầu ra trực tiếp cần có lên 44, trong đó X có sẵn. 139 chính sách dùng quyết định nhị phân nâng tổng lên 183 hệ, 182 đối chứng và một ứng viên blend26. Không thêm các kết xuất chưa xong của P hoặc R23. Hàng X phải dùng cùng mã định danh và cùng số khi vừa làm đối chứng vừa làm mẫu số. [Phản biện thiết kế](SELF_REVIEW_SCREEN13_DESIGN.md) ghi rõ điều kiện mới. [screen06](SELF_REVIEW_SCREEN06.md) đã xác minh sáu cột và 133 luật cục bộ. Chưa có xác nhận R3 hay kết luận ứng viên mới.

[screen13](SELF_REVIEW_SCREEN13.md) đã qua trên cả ba cỡ nguồn dựng. Dùng InputAttributePanel khi X là đối chứng trực tiếp, giữ AttributePanel cho các vòng mà X chỉ làm mẫu số. Vẫn cần đối chiếu chính sách trên đầu vào thật và khóa toàn bộ điều kiện trước khi tạo bất kỳ tập xác nhận nào.

## Quyết định giữa hai đầu ra cố định

[Thiết kế R28](SELF_REVIEW_R28_DESIGN.md) dùng 181 đối chứng, 182 chính sách khi tính ứng viên. Cần 41 đầu ra trực tiếp gồm X và 40 đầu qua T. Có 139 chính sách cũ và hai chính sách chọn giữa n100k5 và h100k5. Không mặc định đầu còn lại là A0. Tính lại dấu từ từng cặp X và A0 gốc khi được phép trên một tập mới. Không mang quyết định 560 đoạn, thứ tự hay mã đoạn Val sang xác nhận. Kiểm `scripts.v38.control_roster r28 --verify-cache` sau khi giao thức có trong Git. [Mô đun quyết định](../../scripts/v38/method28.py) chỉ nhận một vectơ thay đổi điều biến.

[screen14](SELF_REVIEW_SCREEN14_DESIGN.md) khóa hai đầu theo thứ tự và dùng một vectơ điều biến mới theo mã đoạn. Chỉ cho phép đưa từ ngoài 139 mặt nạ của các luật cũ được tạo cho danh sách tương ứng. Không nhận mặt nạ của hai chính sách R28, không dùng X làm đầu trả về. Dữ liệu dựng chỉ kiểm việc gắn hàng và phép cộng, không mở R3.

[Đối chiếu screen14](SELF_REVIEW_SCREEN14.md) đã đạt. Không coi việc ghép đúng hàng giả như xác minh thời điểm, nguồn, đặc trưng thực hay nhãn trên dữ liệu mới.

## Khả năng dựng đối chứng cho hướng giữ ma trận

Chỉ là kiểm phụ thuộc tại 12:41 ngày 16/12. Chưa đăng ký phép đo mới, chưa chọn ứng viên hoặc nguồn. Đã kiểm lại tập đầu vào của [b100k5](SELF_REVIEW_R17.md) qua API cho phiên CPU v1 riêng tư, một kho và bảy phiên nguồn. Phiên tạo ba phép biến đổi của [R15](SELF_REVIEW_R15.md) vẫn COMPLETE, riêng tư, đúng mã đã kiểm. Biên nhận tệp đầu ra b100k5 gồm 560 mục và khớp SHA của bảng kê. Mạng fitboth của [R16](SELF_REVIEW_R16.md) khớp mã băm. Điều này xác minh liên kết, không khẳng định một phiên mới có thể tái tạo đúng các byte.

Dùng registry('r21') được 45 đầu ra trực tiếp và 139 quy tắc chuyển về A0. Hợp với X, ba đầu ra R26 và hai chính sách R28 cho 190 tên khác nhau. 49 đầu ra trực tiếp kể cả X, 139 quy tắc chọn với A0, hai quy tắc chọn giữa hai bộ xử lý. Trong đó có A0, M0, h100k5, n100k5, b100k5, teacher17 và rise28. Tập này tính các phép so đã hoàn tất. Nếu R23 có kết quả hợp lệ trước mốc khóa tiếp theo, phải ghi rõ cách xử lý các đầu ra R23 và thứ tự ưu tiên trong giao thức mới. Không thay tập đối chứng của R23.

## Kế hoạch đối chứng R29

[Thiết kế](SELF_REVIEW_R29_DESIGN.md) dùng 192 đối chứng và một ứng viên. [Sổ phụ thuộc](../../scripts/v38/control_roster.py) ghép 52 đầu ra trực tiếp, 139 luật có nhánh A0 và hai luật R28. Gồm mạng từ dạng sóng R26 và các mạng tới R20. Các đầu ra của R23 chưa được đo gộp lúc đăng ký nên không nằm trong biên cố định này. Không được dùng thứ tự, mã bản, mặt nạ hoặc thống kê Val để dựng lại dữ liệu R3. Chưa có đề cử.

## Đối chứng phụ thuộc thứ hạng toàn tập

[Kiểm thiết kế](SELF_REVIEW_SCREEN17_DESIGN.md) ghép danh sách riêng của R23 và R29 với [quy tắc tính mới](../../scripts/v38/fresh_panel.py). Trong mỗi lần áp dụng, ghim danh sách mã, thứ tự phá hòa, nguồn, tham số và bảng đặc trưng trước khi ghép điểm. Tính quyết định của cả tập một lần. Chỉ sau đó mới chia công việc theo đoạn. Hai luật R1_matched dùng thứ hạng chung. Tổng số đoạn giữ đúng chưa chứng minh từng đoạn được gắn đúng. X chỉ làm mẫu số ở R23, trong R29 còn là đối chứng. Phép thử không dùng nhạc và không thay đổi giao thức của hai vòng.

[Đối chiếu screen17](SELF_REVIEW_SCREEN17.md) qua cả sáu ca, hai thứ tự đầu vào và 14 loại đầu vào sai ở mỗi ca. Ràng buộc mã nguồn, mã đoạn, tham số và đặc trưng cần biên nhận từ đường xuất độc lập. Không dùng điểm, nhãn hoặc quyết định Val để phá hòa.

## R31 và tập đối chứng hợp nhất

[Thiết kế R31](SELF_REVIEW_R31_DESIGN.md) chỉ xét joint31. Có 198 hệ trong giao thức R30, cộng local31, damp31, edge31 và joint31. Cần 61 tín hiệu trực tiếp gồm X, A0 và M0, 139 luật có nhánh A0 và hai luật chọn giữa n100k5 và h100k5. So với R29, chín tín hiệu thêm gồm năm đầu ra R23 và bốn đầu ra R31. Khi xét R31, project29 và shape23 là đối chứng.

[Mã ghép](../../scripts/v38/fresh_panel31.py) kiểm hai SHA của screen17, thứ tự danh sách và các hệ đích. Trên Kaggle, tính lại các quyết định một lần từ bảng đặc trưng của toàn tập mới rồi gắn chữ ký với đúng danh sách 202 hệ. Chữ ký của riêng danh sách 193 hệ không dùng được ở đây. Mã không nhận trường nhập mặt nạ cũ. Mỗi nguồn phải có đủ bảy phiên bản. Phải xác minh độc lập mã nguồn, thứ tự, tham số và bảng đặc trưng trước khi dùng.

Dùng `"$P" -B -m scripts.v38.fresh_panel31` để kiểm danh sách từ Git, SHA-256 `9291c46541b817f735c455a386e9ca1939276518d56a49cb712cb1ce03e9ac6a`. [Bốn kiểm thử](../../scripts/v38/test_fresh_panel31.py) chỉ kiểm metadata và tra cứu mã với phần tính quyết định được thay bằng đối tượng kiểm thử. Không chuyển công nhận sáu ca dựng của screen17 sang R31, chưa có thử số hoặc dữ liệu xác nhận mới.

### Kiểm bảng có cùng mã đoạn

[screen19](SELF_REVIEW_SCREEN19_DESIGN.md) bổ sung kiểm danh mục dữ liệu và từng cột cho 202 chính sách trước ghép. Mã cột tính ở bên xuất gồm nhãn hệ, khóa có thứ tự, kiểu phần tử, hình dạng và byte. [Mã kiểm](../../scripts/v38/sealed_outputs.py) nối thêm trường và chữ ký chính sách. Phải giữ mã danh mục gốc riêng với dữ liệu truyền. Các thử nghiệm này dùng số nguyên dựng, chưa có thủ tục xác nhận thực.

## Thêm đối chứng pha của R32

[Danh sách R32](../../scripts/v38/fresh_panel32.py) giữ 202 chính sách trước đó, thêm mirror32, separate32 và common32. Chỉ common32 được xét. Trong 205 hệ có 64 đầu ra trực tiếp, 141 luật chọn. free29 xuất hiện một lần. Dấu kiểm R31 hết hiệu lực với danh sách mới. SHA-256 của kế hoạch là `8f3750148ecaccd1b007b5e604f86a31613ca125ccb06e46a283ea00bbbf2794`.

Bốn [kiểm thử](../../scripts/v38/test_fresh_panel32.py) kiểm thành phần, phụ thuộc, lỗi sửa hai lớp và từ chối chữ ký cũ. Chưa áp dụng cho âm thanh. Không chuyển công nhận kiểm số của screen19 sang 205 hệ. Khi có ứng viên, khóa đúng danh sách của ứng viên ấy, tính lại quyết định từ toàn bộ đặc trưng của tập mới và kiểm riêng chữ ký xuất của từng cột.

## Nếu lapped34 được xét sau R32

[Danh sách R34](../../scripts/v38/fresh_panel34.py) có 208 hệ, gồm 67 đầu ra trực tiếp và 141 luật trên các đầu ra. Ba tín hiệu thêm là energy34, direct34 và lapped34. Giữ nguyên cả ba đầu ra R32 làm đối chứng và chỉ cho xét lapped34 trong R34. Không học lại. Đã kiểm mã băm các trọng số trong bộ nhớ đệm. Mã danh sách `8dc225369dddf1bf1fbd0e3e4c53082da45c889072899e1950a11d5ecfa94424`.

[Bốn ca kiểm](../../scripts/v38/test_fresh_panel34.py) giữ thứ tự, đối chiếu toàn bộ phần phụ thuộc, phát hiện thay đổi lồng trong kế hoạch và bác chữ ký của danh sách R32. Chưa chạy số, chưa chọn nguồn xác nhận hoặc chấp thuận đề cử. Không dùng kế hoạch này để thay phép so riêng của common32.

## Cân bằng đã học

[Kế hoạch R35](../../scripts/v38/fresh_panel35.py) gồm 211 hệ, 70 đầu ra trực tiếp và 141 luật đã khóa. Kế thừa cả 208 hệ R34, thêm mean35, linear35 và share35. Hai hệ đầu là đối chứng. Mã danh sách `dfa9a03a828a8b956de6b3b0c80a0f0d0b676eff47a2a09b4ac62fd28d7283c7`. Dùng [biên nhận học](../../artifacts/10_extension/v5/post_c3b/r35/training.json) để khóa trọng số, tuyệt đối không học lại trên tập xác nhận. Các mặt nạ chọn theo bản phải sinh từ dữ liệu mới theo luật cũ. [Kiểm thử](../../scripts/v38/test_fresh_panel35.py) bảo vệ thứ tự, thay đổi lồng nhau và chữ ký. Đây là kiểm khả năng dựng đối chứng. Chưa có đề cử hoặc phép chạy R3.

## Đối chứng cùng năng lượng hiệu chỉnh

[Kế hoạch R36](../../scripts/v38/fresh_panel36.py) có 213 hệ, gồm 72 đầu ra trực tiếp và 141 luật cũ. Mã danh sách `7d76743b8ce8d0e7cc7bcd3177ad9e8c8d8e0ea6a39be10fd412e15621879a78`. Giữ riêng thứ tự R35 nếu share35 được xem xét. Với R36, cả ba hệ R35 là đối chứng nên cần giữ bộ hệ số của chúng. Hai phép dựng mới không đọc bộ hệ số đó. [Kiểm thứ tự và chữ ký](../../scripts/v38/test_fresh_panel36.py) bác việc dùng lại chữ ký R35. Đây là kiểm thiết kế. Chưa xử lý âm thanh xác nhận.

## Cùng thứ tự cho mã đoạn, bản thu và phép chọn

[Phần ghép mới](../../scripts/v38/fresh_attributes.py) giữ riêng hai mã băm của danh mục. Đầu vào phải đúng cả mã đoạn và thứ tự bản thu gốc. Sau khi khóa quyết định, lấy từng cặp mã đoạn và bản thu rồi sắp theo mã đoạn. Các bảng dày theo [VerifiedOutputs](../../scripts/v38/sealed_outputs.py) và thưa theo [AttributePanel](../../scripts/v38/attribute_panel.py) cùng dựa trên danh sách chuẩn và chữ ký bao gồm danh mục gốc, kế hoạch và quyết định. Mã bản thu lấy từ danh mục, không tách chuỗi tên đoạn. Phải lưu biên nhận của bên xuất độc lập với các giá trị truyền đi và bảo toàn liên kết đến bản thu gốc.

[Phản biện trước đo](SELF_REVIEW_SCREEN22_DESIGN.md) nêu lý do cần kiểm lại nhóm lấy mẫu dù tổng điểm có thể đúng. Chỉ nhận nhãn sau khi chốt các đích. Dùng đúng một bảng lỗi X. Các nhãn vang không có cột lỗi vẫn được ràng buộc. [Giao thức dựng](../../artifacts/10_extension/v5/post_c3b/screen22/protocol.json) tách khỏi R2 và R3. Không sao chép mặt nạ hoặc nhãn cũ sang tập mới. Chưa áp dụng cho một bản thu mới.

[Screen22](SELF_REVIEW_SCREEN22.md) đã xác minh các trường hợp dựng trên cả hai kế hoạch. Đã kiểm tra cứu tất cả hệ, kiểm tỷ số và khoảng chỉ trên tám hệ mỗi ca. Giữ riêng mã đã đăng ký, không chuyển công nhận sang một danh sách kế tiếp hoặc một tập tín hiệu thực.

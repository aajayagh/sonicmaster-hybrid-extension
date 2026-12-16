# Khi nào phân tích lại phổ có thể làm thay đổi tín hiệu?

## Tài liệu đã kiểm

- [Griffin và Lim, 1984, tóm tắt](https://doi.org/10.1109/TASSP.1984.1164317) xét sai số giữa phổ đã sửa và phổ của tín hiệu tái tạo, tiếp theo là bài toán chỉ cho độ lớn. Đích phức và đích độ lớn dẫn tới hai bài toán khác nhau.
- [Le Roux và Vincent, 2013, tóm tắt](https://doi.org/10.1109/LSP.2012.2225617) xem xét tính nhất quán của STFT trong bộ lọc Wiener tách nguồn với ràng buộc cứng hoặc phạt mềm. Cách giải ở đó không trực tiếp cho một quy tắc phục hồi nhạc stereo.
- [Wisdom và cộng sự, bản arXiv 2018, §3.1, phương trình 3 và hình 1](https://arxiv.org/pdf/1811.08521) định nghĩa phép chiếu bằng cách tổng hợp rồi phân tích lại. Hệ số sau chiếu có thể thay đổi cả biên độ và pha.
- [Sturmel và Daudet, số in 2013, tóm tắt](https://doi.org/10.1109/TASL.2012.2215597) luân phiên giữa nhất quán theo thời gian và tần số với điều kiện trộn lại nhiều nguồn trong tín hiệu mono. Ở đây hai kênh là hai tọa độ cùng bản phối, không có tổng nguồn cho trước.

Bảy mục pre32- trong [sổ nguồn](../docs/v38/source_checks.csv) gồm một toàn văn và ba cặp bản ghi Crossref cùng tóm tắt OpenAlex. Các mốc năm của ba bài IEEE lấy theo số in. Chưa có cơ sở tuyên bố phép chiếu pha là mới.

## Một đối chứng có thể bác bỏ ngay bằng đại số

Gọi $A$ là phân tích và $B$ là tổng hợp cùng chiều dài. Nếu $BA=I$ thì $P=AB$ thỏa $BP=B$. Với phổ stereo đã chỉnh $T$, chỉ thay $T$ bằng $PT$ rồi kết xuất sẽ thu lại cùng dạng sóng. Thêm bội vô hướng chung của $T-PT$ cũng vậy. Phải kiểm sai số tái tạo trong cài đặt thực trước mọi so sánh. Không cần một vòng Val cho phép thay thế tuyến tính này.

## Một bước có thể tạo đầu ra khác

Tại mỗi ô, đặt $W=(PT)_i$ và $t=T_i$ là hai vectơ phức hai chiều trái và phải. Tìm một số phức $u$ với $|u|=1$ để $ut$ gần $W$ nhất. Khai triển bình phương khoảng cách cho hạng phụ thuộc $u$ là $-2\,\mathrm{Re}(\bar u\, t^*W)$. Vì thế chọn

$$u=\frac{t^*W}{|t^*W|}\quad\text{khi }t^*W\ne0,\qquad u=1\quad\text{khi }t^*W=0.$$

Đặt $Q_i=u t$. Trước tổng hợp, $Q_i Q_i^*=t t^*$, kể cả pha tương đối ở ô có cả hai kênh khác không. Với DC và Nyquist, tích trong là thực nên chỉ có thể giữ hoặc đổi dấu. Phép xoay liên hợp $\bar u$ có cùng độ dời so với $t$, thường đi theo hướng khác. Xoay riêng từng kênh có thể đạt sai số nhỏ hơn bằng cách thay quan hệ hai kênh. Các so sánh phải giữ nguyên lệnh mức, đường tổng hợp, khớp RMS và xuất PCM24.

Đẳng thức chỉ đúng trước khi tổng hợp lần cuối. Nghiệm cực tiểu là cho $W$ đã cố định. Không có bảo đảm giảm sai số với bản sạch, cải thiện SSIM, giữ mọi thuộc tính sau lượng tử hóa hay hội tụ toàn cục. Không suy ra phép chiếu trực giao cho toàn bộ toán tử với đệm phản xạ ở biên. Trường hợp tích trong rất nhỏ có thể gây nhạy pha. Cần kiểm số hữu hạn, đổi kênh, ô triệt tiêu và cực trị.

## Khác các hướng đã thử ở đâu?

[R16](../docs/v38/SELF_REVIEW_R16.md) thay mức theo khoảng. [R18](../docs/v38/SELF_REVIEW_R18.md) học cách trộn phức hai quan sát. [R20](../docs/v38/SELF_REVIEW_R20.md) và [R23](../docs/v38/SELF_REVIEW_R23.md) ràng buộc tổng hoặc độ phẳng. [R29](../docs/v38/SELF_REVIEW_R29_DESIGN.md) phân bổ lại công suất trong dải. [R31](../docs/v38/SELF_REVIEW_R31_DESIGN.md) học riêng hiệu có dấu. Câu hỏi ở đây là khi giữ nguyên độ lớn từng hệ số đề xuất, một bước chỉnh pha lấy từ chính dạng sóng vừa tổng hợp có thay đổi sai số sau xuất hay không.

Kiểm kỹ thuật trước bằng dữ liệu dựng, gồm nhánh không xoay, xoay chung, xoay riêng và xoay liên hợp. Không dùng kết quả mô phỏng để chọn số bước, cường độ, mạng hoặc bản nhạc. Một thí nghiệm phát triển khác nếu có phải đăng ký trước, có đối chứng ở cùng PQ và so với chính phương án giữ nguyên pha. Không mở tập xác nhận.

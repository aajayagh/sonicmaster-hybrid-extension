# Độ rộng không xác định hướng của trường âm stereo

[Steinmetz và cộng sự, 2020, §2.3](https://arxiv.org/abs/2010.10291v1) xét phổ tổng và hiệu. [Koo và cộng sự, 2023, §2.3](https://arxiv.org/abs/2211.02247v3) và [Evans và cộng sự, 2024, §4.1](https://arxiv.org/abs/2407.14358v2) thảo luận thêm thông tin trái và phải. Dưới đây là suy luận đại số riêng cho [hàm đo của C](../scripts/v38/spatial17.py). Không dùng điểm của R22.

## Hai thành phần sai khác

Trong một dải có năng lượng dương ở cả hai tín hiệu, đổi cơ sở trực chuẩn từ trái và phải sang tổng và hiệu, cùng chia cho $\sqrt{2}$. Giá trị Frobenius và vết không đổi. Viết ma trận đã chuẩn hóa vết là
$$
C=\begin{pmatrix}1-q & c\\ \bar c&q\end{pmatrix}.
$$
$q$ là phần năng lượng kênh hiệu trong dải. Tính nửa xác định dương cho $|c|^2\le q(1-q)$. Giữa hai ma trận, bình phương khoảng cách của C trong dải bằng $(q-q')^2+|c-c'|^2$. Khi đổi trái và phải, $c'=-c$ và $q'=q$. Khoảng cách bằng $2|c|$, không vượt quá $2\sqrt{q(1-q)}$. Dấu bằng đạt được nếu hai thành phần tỷ lệ trong dải. Một tỷ số RMS toàn bài còn ít thông tin hơn dãy các $q$.

## Phản ví dụ có thứ tự đảo hẳn

Chọn một tín hiệu đơn kênh khác không $a$. Lấy $(a,0)$ làm đích, $(a/2,a/2)$ và $(0,a)$ làm hai đầu ra. Tín hiệu trung bình kênh bằng nhau tại mọi mẫu, nên đặc trưng Mel trên trung bình kênh cũng bằng nhau. Trong mọi dải đích không im lặng, ma trận đích có duy nhất phần tử trái trên bằng một. Hai đầu ra có khoảng cách lần lượt là $1/\sqrt{2}$ và $1$. Đổi từ bản giữa sang bản phải làm sai số độ rộng giảm về không, đồng thời sai số ma trận tăng đến cực đại. Hệ số ổn định ở mẫu số RMS không thay kết quả về hướng vì ba tín hiệu có cùng kênh tổng. Các dải đích im lặng có trọng số không.

Đây là chứng minh về hai phép đo. Nó không mô tả tần suất trên dữ liệu, mức người nghe phân biệt được hay dấu của PQ. Không thay đổi guard. [R22](../docs/v38/SELF_REVIEW_R22_DESIGN.md) tách câu hỏi thực nghiệm về tần suất đồng thời khỏi ví dụ trên.

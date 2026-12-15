# Khi một nhóm có nhiều bài nhưng ít nguồn đóng góp sai số

[R16](../docs/v38/SELF_REVIEW_R16.md) có một trường hợp qua cổng khi bỏ một bản thu duy nhất. Sai số tuyệt đối của riêng đoạn ấy chưa cho biết vai trò của tử số và mẫu số. Đây là lý do kiểm nồng độ đóng góp, không phải lý do loại nguồn.

- [Hill, 1973, tóm tắt](https://doi.org/10.2307/1934352) mô tả họ chỉ số đa dạng suy từ entropy Rényi. [Jost, 2006, tóm tắt](https://doi.org/10.1111/j.2006.0030-1299.14714.x) giải thích diễn giải theo số thành phần đồng trọng số. Ở đây lấy tỷ phần sai số đầu vào thay cho tỷ phần loài. Phép tương tự này không biến chỉ số thành cỡ mẫu cho kiểm định.
- [Efron, 1992, tóm tắt](https://doi.org/10.1111/j.2517-6161.1992.tb01866.x) nghiên cứu khai thác thêm thông tin ảnh hưởng từ các lượt bootstrap. Xem phân phối theo số lần một nguồn được lấy là một mô tả độ nhạy. Không coi đó là kiểm định độc lập thứ hai.
- [Định nghĩa của dự án](../scripts/v37/paired.py) dùng tỷ số tổng ở mỗi lượt, cùng hệ số lặp cho mọi đoạn của bản thu. [Hàm clip gốc](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py#L389-L402) dùng độ phẳng phổ. Không thể suy ra số mẫu bị giới hạn biên độ từ tên thuộc tính.

## Phân rã

Với một thuộc tính, ký hiệu $x_i$ là tổng sai số đầu vào của bản thu i và $z_i$ là tổng chênh lệch sai số giữa đầu ra và A0 trên các đoạn cùng bản thu. Đặt $D=\sum_i x_i>0$, $R=\sum_i z_i/D$ và $w_i=x_i/D$. Với $w_i<1$,

$$z_i/D = R-(1-w_i)R_{-i}.$$

Công thức này không chia cho sai số của riêng bản thu nên vẫn xác định nếu $x_i=0$. Cộng đóng góp phải khôi phục R. Số thành phần có cùng trọng số cho mức tập trung tương đương là $1/\sum_i w_i^2$. Nếu mọi bản đóng góp đều, giá trị bằng số bản. Nếu một bản gần chiếm toàn bộ, giá trị gần một. Chỉ số chỉ xét mẫu số. Một nguồn có tỷ trọng nhỏ vẫn có thể quan trọng vì sai số ở đầu ra lớn.

## Giới hạn

Cần đối chiếu đóng góp với sai số từng đoạn trên các hệ còn bản ghi. Dùng nguồn có $x_i$ lớn nhất theo từng thuộc tính để báo số lần lấy 0, 1 hoặc nhiều lần trong bootstrap. Tách lựa chọn nguồn theo X khỏi đánh giá lỗi đầu ra. Việc chọn câu hỏi clip xảy ra sau khi xem R16. Phải công khai điểm này, không sửa bất kỳ cổng nào, không dùng tỷ trọng để xác định ngưỡng mới.

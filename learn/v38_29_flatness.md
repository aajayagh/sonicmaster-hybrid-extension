# Giữ độ phẳng và năng lượng khi chỉnh cường độ từng ô phổ

## Căn cứ

- [SonicMaster, kho mã 2025, dòng 92–95](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py#L92-L95) tạo bình phương biên độ rồi gọi hàm tính độ phẳng. Đầu vào của phép tính ở các dòng 555–558 đã chuyển về mono.
- [librosa 0.11.0, tài liệu năm 2025](https://librosa.org/doc/0.11.0/generated/librosa.feature.spectral_flatness.html) và [mã nguồn, dòng 681–798](https://github.com/librosa/librosa/blob/0.11.0/librosa/feature/spectral.py#L681-L798) cho thấy mặc định tiếp tục bình phương đối số S, chặn dưới ở $10^{-10}$ và lấy trung bình nhân chia cho trung bình cộng theo tần số. Vì thế bộ chấm dùng lũy thừa bốn của biên độ. Độ phẳng của tổng công suất hai kênh trước tổng hợp là một đại lượng khác.
- [Guo và cộng sự, 2017, §4.2](https://arxiv.org/abs/1706.04599) thay nhiệt độ của phân phối softmax để điều chuẩn phân loại nhiều lớp. Dưới đây dùng một tham số tương tự cho hình dạng phổ. Tự suy ra tham số từ năng lượng của từng khung, không tối ưu trên nhãn hoặc tập phát triển.
- [Wisdom và cộng sự, 2019, tóm tắt](https://arxiv.org/abs/1811.08521) chỉ ra vấn đề nhất quán của phổ sau xử lý. Giữ giá trị trước STFT nghịch không bảo đảm giữ nó khi phân tích lại.

## Bài toán

Cho công suất cộng trên hai kênh $p_i>0$ ở những ô có tín hiệu của một khung và đề xuất hệ số công suất dương $u_i$. Giữ nguyên các ô 0. Đặt $x_i=\log p_i-\overline{\log p}$, $z_i=x_i+\log u_i-\overline{\log u}$. Đặt $J(x)=\log(\sum_i\exp x_i/n)$. Với vectơ đã trừ trung bình, $J$ bằng âm log độ phẳng và bằng KL từ phân phối đều tới phân phối năng lượng. Chọn $b\geq 0$ sao cho $J(bz)=J(x)$. Hệ số công suất cuối là $\exp(bz_i-x_i)$. Nhân biên độ của cả hai kênh với căn bậc hai của hệ số này.

Trung bình log công suất được giữ vì trung bình hai vectơ đều bằng 0. Giữ $J$ đồng thời bảo toàn tổng công suất. Khi $z$ không hằng, đạo hàm thứ hai theo $b$ là phương sai của $z$ dưới trọng số softmax, dương, còn đạo hàm tại 0 bằng 0. Do đó $J(bz)$ tăng nghiêm ngặt khi $b>0$. Cận dưới $b\max z-\log n$ cho khoảng chia đôi hữu hạn. Trong mã, dùng $z/\max z$ để chặn độ lớn của nghiệm khi đề xuất gần phẳng.

## Vì sao cần kiểm riêng?

Dùng cả hai kênh làm cơ sở cho một hệ số chung tránh khuếch đại kênh còn lại tại điểm triệt tiêu riêng của mono. Đổi lại sẽ không trùng công thức của bộ chấm. Không dùng PQ, thông tin tập con hoặc nhãn khi tạo hệ số. Phổ không có năng lượng, phổ một ô hay đề xuất phẳng không cho phép thay đổi đáng tin cậy. Giữ nguyên khung trong những trường hợp đó. Giữ nguyên toàn khung nếu có hệ số vượt biên đã đặt, tránh cắt riêng một ô gây sai đẳng thức. Cách xử lý này có thể tạo thay đổi gấp giữa các khung. Cần báo tỷ lệ và tác động của nó nếu thí nghiệm trên nhạc.

[R18](../docs/v38/SELF_REVIEW_R18.md) cho thấy nâng SSIM bằng cách thay cả tín hiệu dễ làm giảm PQ. Câu hỏi ở đây là có thể đổi vị trí tương đối của năng lượng trong từng khung trong khi giữ hai trung bình khác nhau không. Khác với giữ tổng trên từng tần số trong [R21](../docs/v38/SELF_REVIEW_R21_DESIGN.md). Trước khi cân nhắc một vòng phát triển mới, kiểm phép tính trên trường hợp dựng. Không mở thử nghiệm trên nhạc hoặc chọn hằng số theo một bản thu.

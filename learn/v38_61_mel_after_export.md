# Từ mức Mel dự báo đến sai số trên tệp nghe được

## Đích học cần tách khỏi bộ chấm

[Valin, 2017, tóm tắt](https://arxiv.org/abs/1709.08243) đã học hệ số theo dải cho khử nhiễu tiếng nói. [Wang và cộng sự, 2016, tóm tắt](https://arxiv.org/abs/1607.05666) dùng chuẩn hóa theo mức biến thiên cho nhận dạng từ khóa. [Wisdom và cộng sự, 2018, tóm tắt](https://arxiv.org/abs/1811.08521) phân biệt phổ phức dự đoán và phổ có thể tổng hợp từ dạng sóng. Các tiền lệ này không cho biết liệu một thay đổi có lợi cho bản phối stereo sau lượng tử hóa.

Cần kiểm ba phép đo tách biệt.

1. Tại đầu vào của [bộ giải](../scripts/v38/mel_step.py), công suất mono là $p=|(Z_L+Z_R)/2|^2$. Ma trận $B$ dùng tam giác đỉnh đơn vị. [STFT dựng](../scripts/extension/v4_models.py) gọi torch.stft với biên mặc định phản xạ theo PyTorch [2.11, 2026](https://github.com/pytorch/pytorch/releases/tag/v2.11.0), [dòng 508–515 và 673–679](https://github.com/pytorch/pytorch/blob/v2.11.0/torch/functional.py#L508-L515). Tối ưu mục tiêu ở một khung chỉ bảo đảm sai số của phép tuyến tính hóa có phạt.
2. Để kiểm cơ chế, xuất PCM24, đọc lại, lấy trung bình kênh và phân tích với chính cửa sổ, biên, dải và mốc năng lượng của đích học. Giữ tất cả các khung. Mọi phép so với bản sạch bắt đầu sau khi đã khóa đầu ra. Kiểm thêm lỗi giữa dự báo và đích trước khi ra lệnh, để phân biệt dự báo sai và lệnh không thực hiện được.
3. [Bộ chấm](../scripts/extension/a1_followup_score.py) gọi [spectral_scores](../scripts/extension/v4_runtime.py) và [eval_dev](../scripts/extension/eval_dev.py) trên mono. Cùng 2.048 điểm, bước 512, 128 dải, nhưng [librosa 0.11.0, 2025, spectral.py dòng 2013–2024 và 2148](https://github.com/librosa/librosa/blob/0.11.0/librosa/feature/spectral.py#L2013-L2024) đệm số 0. [filters.py, dòng 128–136 và 242–245](https://github.com/librosa/librosa/blob/0.11.0/librosa/filters.py#L242-L245) chuẩn hóa diện tích Slaney. [power_to_db, dòng 1698–1703 và 1807–1821](https://github.com/librosa/librosa/blob/0.11.0/librosa/core/spectrum.py#L1807-L1821) đặt sàn công suất $10^{-10}$ và giới hạn 80 dB so với đỉnh. SSIM còn đưa từng ma trận về khoảng đơn vị, KL lấy trung bình theo thời gian trước khi chuẩn hóa. Không đồng nhất sai số dB, hai điểm đó và lỗi độ phẳng của thuộc tính clip.

## Khi nào giải chung có thể khác giải theo từng hàng?

Theo [mục tiêu đã định](v38_60_band_response.md), đặt $M=BPB^\top$, $D=\mathrm{diag}(m+q)$, $C=\mathrm{diag}(M\mathbf{1})$, $L=C-M$, $b=m\odot t$. Nghiệm theo tổng hàng là $h_0=(2D+C)^{-1}b$, nghiệm ghép là $h=(2D+M)^{-1}b$. Trừ hai hệ cho $(2D+M)(h-h_0)=Lh_0$. Mỗi phần tử của $Lh_0$ là tổng sai phân so với hai dải bên cạnh, nhân với mức giao tương ứng. Để hai nghiệm khác nhau, phải có ít nhất một cặp dải có năng lượng chung mà hai phần tử của $h_0$ khác nhau. Ngay cả khi $t$ hằng, $h_0$ vẫn có thể thay đổi vì $m$ và $q$ khác nhau theo dải.

Đặt $Q=D^{-1/2}MD^{-1/2}$, $v=D^{-1/2}Lh_0$. Do $M$ là Gram và $L$ là Laplace của đồ thị có trọng số không âm, $0\preceq M\preceq C\preceq D$. Sai khác mục tiêu tại hai nghiệm là

$$
J(B^\top h_0)-J(B^\top h)
=(h-h_0)^\top(MD^{-1}M+2M)(h-h_0)
=v^\top Q(2I+Q)^{-1}v
\leq \tfrac13\lVert v\rVert^2.
$$

Đẳng thức thứ nhất dùng điều kiện dừng tại $h$. Đẳng thức thứ hai thay hiệu hai nghiệm. Cận dùng $0\leq\lambda(Q)\leq1$. Nếu $h_0$ hằng trên từng thành phần liên thông, mức giảm bằng 0. Nếu $v$ khác 0 nhưng nằm trong hạt nhân của $Q$, mức giảm vẫn bằng 0. Không thể suy từ mức giao lớn ra ưu thế của phép giải chung. Không có cận tương tự ở đây cho PQ, cho lỗi thuộc tính hoặc cho sai số sau tổng hợp.

## Một giả thuyết có thể bác bỏ

Dự báo đường bao của bản sạch trên mono theo từng khung. Chia công suất dải đã cộng $q$ cho tổng công suất các dải đã cộng $q$ trong cùng khung rồi lấy dB. Mốc theo khung loại một bậc tự do về mức chung ở tín hiệu mạnh, nhưng vẫn nhạy với thay đổi mức gần sàn. Khi mono im hoàn toàn, kết quả là tỷ lệ các $q_j$. Hồi quy trên hai quan sát X và teacher có prompt. Dùng cùng một dự báo cho hai cách giải, cùng giới hạn và cùng nền. Đối chứng thứ ba dùng trung bình hai quan sát để tách đóng góp của học. Kết quả cần có sai số sau xuất với bản sạch và điều kiện cùng PQ, kể cả khi mục tiêu trước tổng hợp giảm.

[R16](../scripts/v38/method16.py) dùng tổng công suất stereo trên 64 dải rời, [R31](../docs/v38/SELF_REVIEW_R31_DESIGN.md) dự báo sai phân, [R35](../docs/v38/SELF_REVIEW_R35_DESIGN.md) dùng tỷ lệ giữa tổng và hiệu hai kênh. Mono không xác định thành phần hiệu. Khi hai kênh triệt tiêu nhau, độ rộng stereo có thể thay đổi ở ô mà hàm mục tiêu không nhìn thấy. Đó là giới hạn cần báo cùng sai số theo nguồn.

Đây là phân tích trước đo. [Screen21](../docs/v38/SELF_REVIEW_SCREEN21_DESIGN.md) có giao thức riêng đã đóng, không thêm chỉ tiêu hoặc sửa cách chấm. Chưa đăng ký phép học hay chọn nguồn xác nhận.

# Đáp ứng dải Mel và sai số ở mức thấp

## Điều biết trước khi đo

- [Valin, 2017, tóm tắt](https://arxiv.org/abs/1709.08243) học hệ số theo dải thính giác và ghép với xử lý tín hiệu. Bài toán là khử nhiễu tiếng nói. Không thể xem ý tưởng học hệ số dải là đóng góp mới của SC203.
- [librosa 0.11.0, 2025, filters.py dòng 228–245](https://github.com/librosa/librosa/blob/0.11.0/librosa/filters.py#L228-L245) và [convert.py dòng 1216–1232, 1290–1304](https://github.com/librosa/librosa/blob/0.11.0/librosa/core/convert.py#L1216-L1304) cho công thức tam giác và trục Slaney. [Phép nghịch đảo Mel, dòng 99–107](https://github.com/librosa/librosa/blob/0.11.0/librosa/feature/inverse.py#L99-L107) giải bình phương tối thiểu không âm để khôi phục phổ từ Mel. Bài toán ở đây chỉ tìm một thay đổi nhỏ xung quanh phổ hiện có.
- [SciPy 1.15.2, 2025, solveh_banded](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.linalg.solveh_banded.html) nêu điều kiện xác định dương để giải hệ dải. Cần kiểm tập trung cả trên khung im lặng.
- [SonicMaster, 2025, dòng 92–95 và 389–400](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py#L92-L95) và [librosa, 2025, dòng 691–692 và 794–796](https://github.com/librosa/librosa/blob/0.11.0/librosa/feature/spectral.py#L691-L796) cho đại lượng dùng ở thuộc tính clip. [Bộ chấm SSIM](../scripts/extension/eval_dev.py) dùng log-Mel với mức đỉnh làm mốc. Hai đại lượng khác nhau khi đổi mức.

## Từ phổ tới một hiệu chỉnh

Gọi $B$ là ma trận 128 tam giác với đỉnh đơn vị trên trục Mel, không chuẩn hóa diện tích. Mỗi cột có tổng không quá một và tối đa hai phần tử dương liền kề. Xét một khung với công suất mono $p$, $P=\mathrm{diag}(p)$, $m=Bp$. Hệ số $g_i$ dB dùng chung cho trái và phải nhân công suất với $10^{g_i/10}$. Với mong muốn thay đổi $t_j$ dB ở dải $j$, tuyến tính hóa cả hai phía tại 0 rồi chia cho $\ln(10)/10$ cho phần dư $BPg-m\odot t$.

Đặt $q_j=(2^{-15})^2(768/12)\sum_i B_{ji}$ và $D=\mathrm{diag}(m+q)$. Đây là mức quy chiếu cố định lấy từ mô hình sai số đều một bước PCM16 mono qua cửa sổ Hann tuần hoàn 2.048 mẫu, có tổng bình phương bằng 768. Không giả định bản thu có nhiễu độc lập kiểu này. Giữ xuất PCM24. Xét

$$J(g)=\lVert D^{-1/2}(BPg-m\odot t)\rVert^2+2g^\top Pg.$$

Đặt $M=BPB^\top$. Với $(2D+M)h=m\odot t$, chọn $g=B^\top h$. Thay vào đạo hàm $2PB^\top D^{-1}(BPg-m\odot t)+4Pg$ cho 0. Bài toán lồi. Nghiệm $h$ duy nhất vì $D$ xác định dương và $M$ nửa xác định dương. Tại ô $p_i=0$ hàm mục tiêu không xác định duy nhất $g_i$. Quy tắc trên vẫn xác định hệ số cho ô đó, có thể tác động phần hiệu stereo khi mono triệt tiêu.

$M$ ba đường chéo với tổng mỗi hàng không quá $m_j$. Xét chỉ số đạt $\lVert h\rVert_\infty$. Dùng bất đẳng thức tam giác ở hàng này cho

$$\lVert g\rVert_\infty\leq\lVert h\rVert_\infty\leq\lVert t\rVert_\infty\max_j\frac{m_j}{m_j+2q_j}.$$

Hệ số phạt 2 cho chặn này mà không cắt riêng từng ô. Khi mọi mức cùng giảm tới 0, chặn tiến về 0. Đối chứng thay $M$ bởi ma trận chéo từ tổng hàng. Nó có cùng đáp ứng với mọi nghiệm $h$ hằng và cùng chặn. Cần so cả hai cách trên cùng lệnh để tách vai trò của phần chồng lấn.

## Mối nối với thuộc tính clip

Trước sàn số học, độ phẳng trên lũy thừa bốn của biên độ bất biến khi nhân mức. Nếu mọi ô nằm dưới sàn, tỷ số giữa trung bình nhân và trung bình cộng trở thành 1. Cùng một hình dạng phổ có thể cho hai kết quả khác nhau. [C3c](../scripts/extension/v5_c3c_probe.py) đã tách phần thay đổi theo mức RMS với mốc X1. Các cột quiet_delta và active_delta trong [bản tổng hợp](../scripts/extension/v5_c3c_summarize.py) là hai tổng có dấu chia cho toàn bộ số khung. Chúng không cộng trực tiếp thành chênh sai số tuyệt đối so với bản sạch. Không dùng độ phẳng của từng mẫu Val để điều chỉnh hệ số.

Suy dẫn chỉ áp dụng với $J$ ở một khung. Chưa có bảo đảm cho biến đổi phi tuyến, tổng hợp chồng lấn, sàn của bộ chấm, giới hạn đỉnh, độ sáng, PQ hoặc chất lượng nghe. [Phép kiểm kỹ thuật](../docs/v38/SELF_REVIEW_SCREEN21_DESIGN.md) tách các điều kiện trước khi cân nhắc học và đo trên nhạc.

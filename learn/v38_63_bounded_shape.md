# Dự báo hình dạng phổ khi mỗi khung có một mức chưa biết

## Đích nào xác định được?

[Aitchison, 1982, tóm tắt và tr. 139–160](https://doi.org/10.1111/j.2517-6161.1982.tb01195.x) đặt vấn đề phân tích các phần của một tổng. [Egozcue và cộng sự, 2003, tr. 279–300](https://doi.org/10.1023/A:1023818214614) nghiên cứu biến đổi log tỷ số đẳng cự. Đây là tiền lệ về biểu diễn. Phần dưới suy ra trực tiếp từ công thức, không gán tính mới cho log tỷ số hay coi 128 tọa độ là độc lập.

Dùng đúng tam giác $B$ và mốc $q_j>0$ của [screen21](../docs/v38/SELF_REVIEW_SCREEN21.md). Ở một khung, lấy trung bình phức hai kênh, bình phương môđun rồi cộng theo dải thành $m$. Đặt $z_j=10\log_{10}(m_j+q_j)$ và $P=I-\mathbf 1\mathbf 1^\top/J$, $J=128$. Đích là $Pz$. Nếu trước tiên chia từng $m_j+q_j$ cho tổng rồi lấy dB như [ghi chép trước](v38_61_mel_after_export.md), áp dụng $P$ vẫn cho cùng vectơ. Mọi log tỷ số hai dải giữ nguyên, $\mathbf 1^\top Pz=0$ và

$$
\|Pv\|^2=J^{-1}\sum_{j<k}(v_j-v_k)^2.
$$

Khai triển hai vế cho cùng $\sum_j v_j^2-(\sum_jv_j)^2/J$. Có thể đo sai số mọi cặp mà không lưu ma trận các cặp. Dịch toàn bộ $z$ một hằng số không đổi kết quả. Nhân dạng sóng với một hằng số thường vẫn đổi kết quả vì $q$ cố định. Khi mono im, tọa độ là $P(10\log_{10}q)$, không nhất thiết bằng 0 vì bề rộng dải khác nhau. Trong hiệu hai tọa độ có thể trừ cùng vectơ mốc này để tính với log1p ở mức thấp.

## Bỏ mức chung và chặn lệnh trong cùng một phép

Gọi $d$ là dự báo trừ quan sát trên nền. Nếu chặn $Pd$ riêng từng dải thì tổng thường khác 0. Chẳng hạn ba giá trị $(8,-4,-4)$ dB có tổng 0, sau chặn thành $(4,-4,-4)$. Trừ trung bình lần nữa lại vượt trần. Thay vào đó, tìm phép chiếu Euclid của $d$ lên giao của hộp $[-L,L]^J$ với mặt phẳng tổng bằng 0, lấy $L=4$ dB như [bộ giải đã kiểm](../scripts/v38/mel_step.py).

Với hệ số nhân $b$ cho tổng, nghiệm theo từng dải là $t_j = \operatorname{clip}(d_j-b,-L,L)$. Tổng $F(b)=\sum_jt_j$ liên tục, không tăng, có dấu ngược nhau tại $\min d-L$ và $\max d+L$. Một nghiệm cho điểm khả thi có tích vô hướng $(d-t)^\top(u-t)\leq0$ với mọi $u$ khả thi. Thật vậy phần $b\mathbf 1$ triệt tiêu, phần dư ở cận trên không âm nhân với sai phân không dương, ở cận dưới thì ngược lại. Suy ra $t$ là duy nhất dù $b$ có thể nằm trên cả một đoạn khi mọi dải bão hòa. Kiểm $t$ và điều kiện tối ưu, không so hai giá trị $b$. Với ví dụ trên, nghiệm là $(4,-2,-2)$.

Hàm $F$ cũng là đối dấu đạo hàm theo $b$ của tổng mất mát Huber. [Huber, 1964, tr. 73–101](https://doi.org/10.1214/aoms/1177703732) nghiên cứu ước lượng vị trí. Dùng định nghĩa từng đoạn của [scipy.special.huber, 1.15.2](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.special.huber.html) và kiểm nghiệm độc lập bằng [brentq, mục Parameters và Notes](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.optimize.brentq.html), [bản phát hành 2025](https://github.com/scipy/scipy/releases/tag/v1.15.2). Đạo hàm bị chặn cho từng dải. Không suy từ đó ra khả năng kháng một bản thu có mẫu số lớn trong điều kiện clip. Không đổi cách tính tỷ số theo nguồn.

## Phép kiểm cần phân biệt điều gì?

1. Cùng một dự báo hình dạng và cùng phép chiếu qua hai cách giải của screen21. Tính riêng sai số dự báo, độ bão hòa, chênh hệ số và độ khác trên tệp PCM24. Dùng đích dựng thay vì bản sạch trong phép kiểm cài đặt. Ca đơn âm, im, ngược pha, quá tải và nhiễu phải được giữ lại. Kiểm chéo cả những khung mà nghiệm theo mức không duy nhất.
2. Lệnh tổng bằng 0 theo dải không bảo toàn công suất, mức dạng sóng hoặc độ phẳng phổ. Phép giải còn nhân theo công suất, các dải chồng lấn và có cửa sổ tổng hợp. [Wisdom và cộng sự, 2018, tóm tắt](https://arxiv.org/abs/1811.08521) chỉ ra vấn đề nhất quán phổ khi tổng hợp. Cần đo lại từ tệp ở đúng tọa độ đã học, phân biệt sai số với đích dự báo và với bản sạch. So ở cùng mức PQ và giữ nguyên mọi ngưỡng.
3. Nếu kiểm kỹ thuật qua, hướng học có thể bác bỏ là dự báo phần dư hình dạng bản sạch so với trung bình tọa độ của X và teacher có prompt. Đối chứng không học dùng chính trung bình đó. Đối chứng còn lại giữ cùng mô hình và thay bộ giải. Phải đăng ký trên phần học SonicMaster trước khi ước lượng hệ số. Kiểm hiệu ứng dự báo trên từng bản sau xuất, sau đó kiểm so với đối chứng cùng PQ. Không dùng nhãn suy hao, PQ hoặc mã nguồn làm biến giải thích.

[Valin, 2017, tóm tắt](https://arxiv.org/abs/1709.08243) đã dự báo hệ số dải cho tiếng nói. [RESTORE, 2026, tóm tắt](https://arxiv.org/abs/2609.28683) phân tách các thành phần để điều khiển phục hồi nhạc. Cách trên không tách nguồn, không có điều khiển ngữ nghĩa và không phục hồi được phần hiệu từ mono. Phép chiếu hữu hạn tự nó chưa tạo đóng góp thực nghiệm. Câu hỏi còn mở là liệu bớt sai số hình dạng từ hai quan sát có làm thay đổi kết luận sau tổng hợp và so cùng PQ trên nhạc hay không. Chưa mở Val hoặc chọn cấu hình theo ghi chép này.

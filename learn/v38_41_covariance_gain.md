# Giữ quan hệ giữa hai kênh trong từng dải khi chỉnh mức

## Căn cứ có thể kiểm

- [Hendel, Rafaely và Kolossa, 2026, §3 và §5.3](https://arxiv.org/abs/2611.32910v1) so sánh mặt nạ dùng chung và mặt nạ theo kênh trong tăng cường lời nói có thông tin không gian. Bài toán, tín hiệu và đích đánh giá khác phục hồi bản nhạc.
- [Boyd và Vandenberghe, 2004, §10.1.1](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf) trình bày tối ưu bậc hai với ràng buộc đẳng thức tuyến tính. Dùng phép chiếu trực giao trong hệ tọa độ đã nhân căn trọng số.
- [Wisdom và cộng sự, bản arXiv 2018, tóm tắt](https://arxiv.org/abs/1811.08521) xét tính nhất quán STFT. Một đẳng thức trên hệ số chưa bảo đảm giữ sau tổng hợp rồi phân tích lại. Ba mục tương ứng msp18-spatial, boyd-convex và quant16-consistency trong [danh mục đã kiểm mã băm](../docs/v38/source_checks.csv).

## Giả thuyết từ SC203

Ở [R17](../docs/v38/SELF_REVIEW_R17.md), hai phép thay kênh hiệu sửa được lỗi độ rộng nhưng chưa bảo đảm đúng hướng không gian. [R16](../docs/v38/SELF_REVIEW_R16.md) tăng SSIM ở cùng PQ, vẫn trượt tiêu chí điểm. Chỉnh mức như nhau trên hai kênh giữ tỷ số phức trong từng ô có tín hiệu. Khi cộng theo thời gian và tần số, mỗi ô lại mang một trọng số mới. Chẳng hạn hai ô có cùng năng lượng nhưng chỉ phát trái ở ô đầu và phải ở ô sau. Tăng riêng ô đầu bằng hệ số chung vẫn đẩy tỷ lệ năng lượng về bên trái. Đây là câu hỏi độc lập với việc giữ tổng năng lượng trên hai trục ở R21.

## Suy luận riêng

Trong một dải phân tích, viết $z_i=(L_i,R_i)^T$ và $w_i=\lVert z_i\rVert^2/\sum_j\lVert z_j\rVert^2$. Bỏ qua các ô im lặng. Ma trận $z_i z_i^*/\lVert z_i\rVert^2$ có vết bằng một. Ba số $v_i$ gồm hiệu hai phần tử chéo, hai lần phần thực và hai lần phần ảo của phần tử trên phải xác định ma trận này. Gọi $\bar v=\sum_i w_i v_i$. Với đề xuất hệ số công suất $d_i$, đặt $m=\sum_i w_i d_i$. Muốn giữ tổng năng lượng đã đề xuất và [ma trận chuẩn hóa](../scripts/v38/spatial17.py) ban đầu, đủ yêu cầu

$$\sum_i w_i (g_i-m)=0,\qquad \sum_i w_i(v_i-\bar v)(g_i-m)=0.$$

Chiếu $\sqrt{w_i}(d_i-m)$ ra khỏi không gian cột của ma trận có hàng $\sqrt{w_i}(v_i-\bar v)^T$. Các cột trực giao với vectơ căn trọng số. Chia phần dư cho căn trọng số và cộng $m$ là nghiệm gần nhất theo bình phương sai số có trọng số khi chưa giới hạn biên. Nếu vượt biên, co toàn bộ phần dư theo một hệ số chung lớn nhất trong đoạn từ 0 đến 1. Vì trung bình $m$ luôn khả thi, phép co giữ ràng buộc tuyến tính. Sau bước co không khẳng định tối ưu toàn cục có hộp. Biên tính trên công suất. Nhân cả hai kênh với căn của hệ số tìm được.

## Điều có thể bác bỏ

Cần kiểm với nghiệm độc lập, các trường hợp mất hạng, ô im lặng và hoán vị kênh. Suy biến gần hạng thấp có thể làm hệ số co rất nhỏ. Nếu phép co làm phẳng mọi đề xuất thì một hệ số chung theo dải là đối chứng cần thiết. Giữ ma trận của tín hiệu nền cũng có thể giữ nguyên sai số nền. Nếu thử trên nhạc, phải tách sai số trước và sau tổng hợp, báo cả sai số so với bản sạch và so với nền, đồng thời so cùng PQ với bộ xử lý gốc, bản không chiếu và bản chỉ giữ tổng. Không dùng dữ liệu R23, nhãn, PQ, mẫu đối chiếu sạch hoặc mã nguồn để đặt hệ số. Đây chưa phải đăng ký đo trên nhạc.

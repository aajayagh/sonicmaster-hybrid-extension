# Một hướng dự phòng trên đầu ra của mạng đã học

Dấu của cả hai kênh và thứ tự kênh là hai phép biến đổi khác nhau. Khi xét cặp đã căn chỉnh, áp cùng một phép cho cả X và S rồi hoàn nguyên trên đầu ra. Trong [bộ mã hóa hiện có](../scripts/extension/v4_models.py), đầu vào có phần thực và ảo có dấu. [Bộ giải mã](../scripts/extension/v5_core.py) có hệ số chéo giữa mid và side và một phần dư cộng. Kiến trúc không áp đẳng thức tương đương dưới cả hai biến đổi. Chưa có phép đo độ lệch hoặc cải thiện nào theo hướng này.

- [Puny và cộng sự, 2022, v4, tóm tắt](https://arxiv.org/abs/2110.03336v4) nghiên cứu cách lấy trung bình qua các phép biến đổi để có tính bất biến hoặc tương đương. Không suy từ các ví dụ về dữ liệu hình học ra kết quả âm nhạc.
- [Chen, Dobriban và Lee, 2020, v4, tóm tắt](https://arxiv.org/abs/1907.10905v4) xét tăng cường dữ liệu theo tác động nhóm. [Elesedy và Zaidi, ICML 2021, tóm tắt](https://proceedings.mlr.press/v139/elesedy21a.html) nghiên cứu lợi ích khái quát dưới những giả thiết riêng. Chưa có lý do cho rằng phân phối của bản master thực bất biến chính xác hoặc có bảo đảm nào cho PQ.
- [Défossez và cộng sự, Demucs, bản v2 năm 2021, tóm tắt](https://arxiv.org/abs/1911.13254v2) đặt bài toán tách nhạc. Mã [FlipChannels và FlipSign, 2023](https://github.com/facebookresearch/demucs/blob/e976d93ecc3865e5757426930257e200846a520a/demucs/augment.py#L38-L63) dùng biến đổi kênh và dấu khi tăng cường dữ liệu. Mã [apply_model, 2023](https://github.com/facebookresearch/demucs/blob/e976d93ecc3865e5757426930257e200846a520a/demucs/apply.py#L237-L262) dùng dịch thời gian và lấy trung bình khi suy luận. Đây không phải phép đo cặp X, S hoặc chứng cứ cho chất lượng của Hybrid-V5.

## Phân biệt giả thuyết với hệ quả đại số

Gồm đồng nhất, đổi dấu đồng thời, hoán đổi trái phải và tổ hợp. Viết $v_g=g^{-1} f(gX,gS)$ và $m=\sum_g v_g/4$. Trong số học chính xác, $m(hX,hS)=h m(X,S)$ vì phép nhân bên phải bởi $h$ chỉ đổi thứ tự các hạng. Với mọi bản sạch $c$ có cùng số mẫu, trước bước hậu xử lý,

$$\tfrac14\sum_g \|v_g-c\|^2=\|m-c\|^2+\tfrac14\sum_g\|v_g-m\|^2.$$

Vì vậy chênh lệch do lấy trung bình có thể phân tích riêng. Đẳng thức không chứng minh m tốt hơn lượt đồng nhất trên một bản cụ thể. Nó không áp cho độ đo cảm thụ, SSIM, guard, chuẩn hóa lại RMS hoặc sai số sau cắt đỉnh. Tính tương đương của phép tổng hợp khi cả hai tín hiệu được biến đổi không bảo đảm tính tương đương của teacher khi phát sinh lại. Nếu giữ quyết định của bản gốc thì cũng chưa chứng minh tính tương đương của bộ chọn.

## Điều kiện đáng thử

Nếu R13 không đạt, xét thay đổi đầu ra bằng phép chiếu trên thay vì dò thêm ngưỡng. Lấy m làm can thiệp, tách tương phản với trung bình chỉ theo dấu, chỉ theo kênh và theo tích hai biến đổi. Giữ cùng cách chỉnh phổ tĩnh, mức RMS, ngưỡng giữ đoạn, độ sâu bit, cùng danh sách đoạn và toàn bộ đối chứng có kết quả hợp lệ. So sánh hiệp biến theo nguồn với tăng chi phí suy luận. Không dùng chênh lệch từ bản sạch làm đặc trưng. Không dùng kết quả từ nhóm chỉ để chọn một kênh hoặc dấu có lợi.

Trước phép đo cần ghi rõ giai đoạn căn chỉnh, xử lý im lặng, kiểm hoàn nguyên và sai số khi chuẩn hóa. Không tính chi phí chuẩn bị teacher vào riêng một nhánh. Nếu tất cả thành phần đã trùng nhau trong ngưỡng tái lập thì giữ kết luận kỹ thuật và chuyển hướng. Chưa đăng ký vòng mới bằng ghi chú này.

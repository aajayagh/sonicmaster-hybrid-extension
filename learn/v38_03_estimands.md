# Đơn vị so sánh và sai số

Đơn vị độc lập là bản thu. PQ là điểm dự báo. Mỗi lượt bootstrap giữ mọi phiên bản của cùng nguồn, tính lại cả FAD gộp lẫn hiệu. Không lấy trung bình các FAD từng clip.

- [Tjandra và cộng sự, 2025, §2.1](https://arxiv.org/abs/2502.05139) tách production quality khỏi content enjoyment. Không gọi PQ là MOS hay tuyên bố người nghe ưa thích.
- [Kilgour và cộng sự, 2018, abstract và định nghĩa FAD](https://arxiv.org/abs/1812.08466) so phân bố embedding, không cho một điểm ghép riêng theo clip.
- [Gui và cộng sự, 2023, §3.2–3.3](https://arxiv.org/abs/2311.01616) phân tích sai lệch theo kích cỡ mẫu, embedding và tập tham chiếu. Không xếp hạng xuyên tập từ FAD tuyệt đối.
- [SciPy, bootstrap, mục paired và method, tài liệu truy cập 2026](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) minh họa chỉ số chung cho mẫu ghép và khoảng BCa. Đơn vị lấy mẫu được chọn theo thiết kế nghiên cứu, không phải mặc định của thư viện.

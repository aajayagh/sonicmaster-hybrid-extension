# M1 · So sánh khi PQ bằng nhau

**Trước khi thử.** Tăng phần A0 đồng loạt có thể tự đổi PQ lấy SSIM. Nếu chỉ so với M0 thì chưa tách được lợi ích riêng của chuyển đường bao. Thử hệ số hằng ngay trong decoder, giữ các điểm không bị trội ở cả hai chỉ số. Nội suy SSIM giữa hai mức PQ lân cận, cấm ngoại suy. Đây là ước lượng trên đường nối các điểm đã đo.

**Phép thử.** Lấy lại nguyên nguồn đồng thời ở hai bên, dựng lại đường và hiệu SSIM mỗi lượt. Báo số lượt không khớp, đặc biệt ở biên. Chỉ nhận lợi ích khi có điểm so trong miền và cận dưới CI dương theo [đăng ký](../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json).

[pymoo về Pareto](https://pymoo.org/getting_started/part_1.html) · [Nội suy NumPy](https://numpy.org/doc/stable/reference/generated/numpy.interp.html) · [Bootstrap ghép cặp SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

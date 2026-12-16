# 49 · Giữ mômen bậc hai stereo sau khi dựng sóng

[R29](../docs/v38/SELF_REVIEW_R29.md) áp điều kiện trong miền phổ. Sau tổng hợp chồng khung, ngay cả ma trận trước khi ghi tệp cũng có thể đổi. [R31](../docs/v38/SELF_REVIEW_R31.md) cho thấy thay đổi phối hợp nhiều đại lượng chưa đem lại lợi thế cùng PQ. Câu hỏi hẹp hơn là có thực thi được một ràng buộc stereo *trên chính sóng* mà vẫn gần đề xuất hay không.

## Đối chiếu tài liệu ngày 17/12/2026

- [Higham, 2020, phần về ma trận gần nhất và SVD](https://nhigham.com/2020/07/28/what-is-the-polar-decomposition/) nối bài toán cột trực chuẩn với nhân tử cực. Tính duy nhất phụ thuộc hạng. Đó là lý do phải quy định trước trường hợp suy biến.
- [SciPy 1.18.0, polar, Returns và Examples](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.polar.html) kiểm quy ước nhân tử chữ nhật cao, các cột trực chuẩn. Bản hướng dẫn truy cập năm 2026.
- [SciPy 1.18.0, orthogonal_procrustes, Returns và Notes](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.orthogonal_procrustes.html) mô tả phép nhân trực giao bên phải, không tịnh tiến hoặc co giãn. Bản truy cập năm 2026. Chỉ quay hai kênh bên phải thường làm đổi Gram, nên không thể gọi trực tiếp để giải bài toán dưới đây.
- [Tran, Liang và Tu, IEEE TSP 51(6), 2003, tr. 1557–1571](https://doi.org/10.1109/TSP.2003.811222) có tiền lệ về tiền xử lý và hậu xử lý miền thời gian cho phép biến đổi chồng. Chỉ xác minh thư mục qua Crossref. Không gán dạng quay, chứng minh hay hiệu quả dưới đây cho bài đó. Mã băm bốn nguồn ở [sổ nguồn](../docs/v38/source_checks.csv).

## Tự suy ra phép chiếu

Cho Y và T là hai ma trận thực n×2 của sóng gốc và đề xuất sau cùng một phép biến đổi trực giao theo thời gian. Không trừ trung bình. Đặt G = YᵀY, H = TᵀT. Muốn cực tiểu ‖Z−T‖²_F với ZᵀZ = G. Vì ‖Z‖²_F cố định, chỉ cần cực đại ⟨Z,T⟩. Từ SVD mỏng của Y, giữ r trị kỳ dị khác 0, đặt B = ΣᵣVᵣᵀ. Khi đó BᵀB = G. Mọi nghiệm khả thi có dạng Z = QB với QᵀQ = Iᵣ. Thật vậy, lấy Q = ZB⁺. Hai ma trận Z và B có cùng không gian hàng vì cùng Gram, nên QB = Z và QᵀQ = Iᵣ.

Với A = TBᵀ = UΣVᵀ, cực đại ⟨Q,A⟩ bằng tổng trị kỳ dị của A vì mỗi tích vô hướng của hai véc tơ đơn vị tối đa bằng một. Q = UVᵀ đạt dấu bằng. Kiểm độc lập bằng bình phương tổng trị kỳ dị. Tổng bình phương bằng tr(GH), tích hai trị kỳ dị bằng √(det G det H), quy ước trị thứ hai bằng 0 khi hạng một. Vậy giá trị đích là √(tr(GH) + 2√(det G det H)). Đối chứng chỉ giữ năng lượng có đích ‖Y‖_F ‖T‖_F theo Cauchy–Schwarz, không bảo đảm cân bằng kênh.

Mỗi cặp mẫu ở hai bên biên dùng cùng góc cho cả hai kênh, biến (a,b) thành (ca+sb, cb−sa), với c²+s²=1. Các cặp không chồng nhau. Đảo bằng đổi dấu s. Tổng Gram các khối bằng Gram toàn sóng do tính trực giao. Sau đảo chỉ bảo đảm Gram **toàn sóng** và Gram từng khối **khi phân tích lại với đúng phép quay**. Không bảo đảm ở cửa sổ bất kỳ, từng dải tần, độ trễ khác 0 hay sau PCM. Hai sóng có cùng Gram vẫn có thể nghe hoàn toàn khác nhau. Chưa có căn cứ để suy ra hiệu quả khử clipping hoặc cải thiện PQ.

Trong số học hữu hạn bỏ trị thứ hai nếu ≤ 10⁻¹² lần trị đầu. Tổn thất Gram từ cắt hạng trong số học chính xác tối đa 10⁻²⁴ theo vết. Khi A thiếu hạng hiệu dụng, giữ nguyên Y để tránh chọn hướng tùy ý. Quy ước này giữ Gram nhưng có thể mất tối ưu. Phải đếm riêng và không nhận điểm tối ưu cho khối đó. Không dùng âm thanh thật để kiểm phép suy ra này.

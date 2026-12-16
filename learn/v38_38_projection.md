# Bất định khi đổi cạnh trên biên có cùng PQ

- [Boyd và Vandenberghe, Convex Optimization, 2004, §§2.1.4, 4.3 và 5.2](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf). Trộn các quyết định với xác suất không tùy đoạn cho phép tính kỳ vọng trên bao lồi. Ở hoành độ cố định, bài toán tìm tung độ lớn nhất là tuyến tính. Giá trị đối ngẫu là tung độ gốc thấp nhất của đường thẳng nằm trên mọi điểm.
- [Fang và Santos, arXiv 1404.3763v2, 2016, Định lý 3.1](https://arxiv.org/abs/1404.3763v2). Khi nhiều cạnh tối ưu, phép cực trị có thể chỉ khả vi theo hướng. Không mặc định phân vị của chênh lệch sau tối ưu cho độ phủ danh nghĩa ở điểm gãy.
- [Chernozhukov, Chetverikov và Kato, arXiv 1312.7614, bản sửa 2018, tóm tắt](https://arxiv.org/abs/1312.7614) nghiên cứu cực đại của các thống kê chuẩn hóa với nhiều bất đẳng thức, gồm bootstrap thực nghiệm. Không mặc định điều kiện tiệm cận của họ đúng với 80 bản, phương sai rất nhỏ hay lựa chọn lặp trên Val.

[Đề xuất R27](../docs/v38/SELF_REVIEW_R27_DESIGN.md) lấy mẫu trên hai hiệu trung bình ghép trước khi tìm cạnh. Một ngưỡng chung trên mọi tọa độ cho một hộp sai số. Sau đó xét tất cả đường biên có thể trong hộp. Hộp bỏ qua một số ràng buộc tương quan, vì vậy có thể rộng. Phải tách mất bảo đảm khớp PQ khỏi biên dưới SSIM không dương. Không chỉnh lại luật chọn cũ.

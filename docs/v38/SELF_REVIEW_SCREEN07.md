# screen07 · Kiểm riêng phép ghép và khoảng cách phân phối

**Qua kiểm kỹ thuật trên dữ liệu dựng.** [Thiết kế](SELF_REVIEW_SCREEN07_DESIGN.md) · [lỗi lần đầu](../../artifacts/10_extension/v5/post_c3b/screen07/failure.json) · [đăng ký sửa](../../artifacts/10_extension/v5/post_c3b/screen07/repair.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen07/receipt.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/screen07/result.json).

Phiên r1 lỗi ở trường hợp đầu do trả về cặp thay vì ma trận trực tiếp. Đã giữ nguyên bằng chứng và đối chiếu lại từ API trước khi chạy r2. Phiên sửa dùng đăng ký 64d6299 và đúng tệp thực thi SHA-256 616bced35701467a25db6eeb8854bd8bacde8c999c53e736ae1414b049b1a2b7. Máy riêng tư, không Internet, không GPU, không kho gắn thêm, không cấp quyền. Thời gian trong worker 114,455 giây. [Kiểm sau thu](../../scripts/v38/screen07_audit.py) đối chiếu mã băm 1dacdeed79f00cbf5dbfca650d3192f09ecba56637183559d2e2b46ead5acee0.

| Lược đồ | Đầu ra trực tiếp | Luật quyết định | Lệch lớn nhất với 12 nguồn | Với 40 nguồn |
|---|---:|---:|---:|---:|
| b100k5 | 29 | 139 | 1,6431 × 10⁻¹⁴ | 1,8430 × 10⁻¹⁴ |
| e100k5 | 29 | 139 | 1,7319 × 10⁻¹⁴ | 2,0872 × 10⁻¹⁴ |
| f100k5 | 35 | 139 | 1,8208 × 10⁻¹⁴ | 1,7764 × 10⁻¹⁴ |
| time20 | 40 | 139 | 1,5987 × 10⁻¹⁴ | 1,7986 × 10⁻¹⁴ |

Cả tám trường hợp đều kiểm từng hàng theo khóa và bác bỏ đủ 14 lỗi dựng. Mỗi nguồn có bảy đoạn. Kiểm 10.000 lượt lấy mẫu lại với seed 42, điểm gốc, bỏ từng nguồn và bỏ từng nhóm. Có 10.025 và 10.061 bộ trọng số tương ứng. So công thức nén với cách trải hàng và QR cho hai FAD cùng hiệu ghép. Lệch lớn nhất 2,0872192862952943 × 10⁻¹⁴, dưới ngưỡng đã khóa 10⁻⁷.

**Giới hạn phản biện.** Đã kiểm ánh xạ mọi chính sách ở từng lược đồ. Phần đối chiếu FAD chỉ dùng một cặp trong mỗi trường hợp và chiều dựng bằng tám, có chung thư viện đại số. Chưa kiểm điểm CLAP trên dữ liệu mới, thiếu dữ liệu theo thuộc tính hay sai lệch giữa các môi trường thật. Đây không phải lần xác nhận, không thay đổi quyết định R17 và không thêm biến thể. Tiếp tục kiểm phụ thuộc tín hiệu bằng screen06 trên Val khi tài khoản chủ có chỗ.

# Kiểm hai trung bình trong từng khung phổ

**Đạt 12 trường hợp số học đã đăng ký.** [Thiết kế](SELF_REVIEW_SCREEN12_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen12/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen12/receipt.json) · [Mã kiểm](../../scripts/v38/screen12_worker.py).

Đã xác minh một phiên CPU riêng tư v1, tắt Internet, không nguồn dữ liệu, không cấp quyền, đăng ký 394b514 trước LEASE 05:39:43. Thời gian 0,527 giây trong worker. SHA-256 2b67bc4879fe59d95024d5416ff0003a9c042b2897ed876295a95456b7a0154f. Không đo âm thanh.

| Trường hợp | Khung thay đổi / tổng | Sai khác với Brent | Độ lệch khi ép hệ số float32 |
|---|---:|---:|---:|
| Công suất hỗn hợp | 16/16 | dưới 10⁻⁸ | dưới 10⁻⁶ |
| Đỉnh hẹp | 16/16 | 2,16 × 10⁻¹² | 1,07 × 10⁻⁷ |
| Đủ 1.025 ô | 32/32 | 9,28 × 10⁻¹³ | 4,47 × 10⁻⁸ |
| Đổi đỉnh thành hõm vượt giới hạn | 0/16 | 0 | 0 |

Kiểm 16 khung mỗi tình huống còn lại, gồm im lặng, một ô, phổ đều, đề xuất làm phẳng, hệ số chung, hai ô, phổ thưa và lệnh tương quan. Các kiểm tra phủ trường hợp giữ nguyên và thay đổi thực sự. Sáu đầu vào sai đều bị từ chối. Đã kiểm cả tính lặp, bất biến khi hoán vị tần số, đổi mức chung và tính đồng nhất hệ số trên hai kênh.

**Có gì chưa biết?** Brent và chia đôi đều giả sử đẳng thức trong miền công suất, nên không kiểm chứng định nghĩa đó phù hợp cho người nghe. Không có kiểm tra biến đổi ngược, chuẩn hóa mức, mã hóa hay phân tích lại ở đây. Công thức theo hai kênh không bằng đại lượng clip của bộ chấm. Không có căn cứ suy ra sẽ qua PQ, các thuộc tính hoặc biên ở cùng PQ. Khi chuyển sang dữ liệu thật, cần giữ nguyên các đối chứng trước và tách tác dụng của từng trung bình, báo mọi lần giữ nguyên khung cũng như sai số của các khung đã sửa.

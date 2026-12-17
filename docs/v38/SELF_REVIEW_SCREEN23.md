# Screen23 · Phản biện sau khi chiếu lệnh và giải mã PCM24

**Qua kiểm kỹ thuật.** Hai cách giải cho kết quả phân biệt được với cùng lệnh trên cả hai ca nhiễu. Mức chênh trung bình về hình dạng phổ nhỏ. Chưa có phép đo trên bản thu, kết luận về khả năng nghe hoặc chứng cứ chọn cấu hình.

[Thiết kế](SELF_REVIEW_SCREEN23_DESIGN.md) · [Dẫn xuất](../../learn/v38_63_bounded_shape.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen23/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen23/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen23/receipt.json)

## Kiểm tra có thật sự độc lập?

- Đã đối chiếu bốn SHA của screen21, mã nguồn ở f42d580 trên origin, sổ cấp lúc 18:55:32 và ACK lúc 18:55:40. Một CPU riêng v1 không mạng, không gắn tập hoặc phiên, 4,433 giây theo đồng hồ chương trình, không cấp quyền. Cả năm phép thử riêng và 12 tín hiệu đều đạt.
- So tổng tỷ lệ đã chuẩn hóa với cách cộng mốc trong log1p, sai khác lớn nhất 1,093 × 10⁻¹³ dB sau làm tròn lên. Tổng lệnh có độ lớn tối đa 1,013 × 10⁻¹³ dB. Nghiệm brentq độc lập tại 36 khung lệch dưới 9,44 × 10⁻¹⁶ dB. Có thêm phép kiểm nghiệm không duy nhất về mức, đối chiếu lệnh chứ không yêu cầu cùng mức.
- Hai cách tính vẫn dùng chung biến đổi Fourier, công suất mono và tam giác. Điều kiện dấu ở biên được tính từ chính lệnh vừa chặn. Nếu sai phân đầu vào sai ở cả hai đường, các kiểm tra này có thể cùng đạt. [Chương trình đối chiếu](../../scripts/v38/screen23_audit.py) dùng chung cho hai môi trường. Vì vậy đã đọc riêng các trường cực đại, số ô và số mẫu thay đổi trong đầu ra.

## Phân biệt được bao nhiêu sau xuất?

| Nhiễu | Khung | Lệnh chạm biên | Mẫu kênh khác | Chênh hệ số lớn nhất, dB | Chênh mẫu lớn nhất | Trung bình chênh hình dạng tuyệt đối, dB |
|---|---:|---:|---:|---:|---:|---:|
| Ngắn | 87 | 2.850 | 88.171 | 0,166847 | 0,00185382 | 0,00358500 |
| Dài | 2.581 | 84.028 | 2.639.834 | 0,173981 | 0,00188148 | 0,00363115 |

Sau giải mã, sai số tuyệt đối trung bình so với đích dựng ở nhiễu dài là 2,173485 dB cho tổng hàng và 2,170593 dB cho giải ghép. So với đích sau chiếu, hai giá trị là 1,567895 và 1,564986 dB. Thay đổi đích tham chiếu làm thay đổi độ lớn sai số nhiều hơn thay đổi bộ giải ở ví dụ này. Số lần chạm biên trên cùng một lệnh dựng phụ thuộc nhau. Không suy rộng các số trên thành ước lượng cho nhạc hoặc so sánh xác suất thắng.

Cả hai cách cho cùng tệp giải mã ở ca im, đồng nhất và ngược pha dù lệnh có thể khác không. So với đầu vào, có thể có sai số do biến đổi và lượng tử hóa. Hai mẫu vượt biên ở mỗi cách trong ca quá tải. Độ lệch PCM lớn nhất 1,1921 × 10⁻⁷ so với dạng sóng **sau chặn**. Không dùng để kết luận rằng chặn đỉnh không làm hỏng tín hiệu.

## Điều gì đáng kiểm tiếp?

Điều cần thử là hình dạng dự báo có gần bản sạch hơn sau xuất, bằng cách giữ cùng bộ giải và thay dự báo. Một đối chứng riêng giữ dự báo và thay bộ giải. Không chọn giữa hai cách từ những chênh lệch trên, không tìm mức phạt hoặc giới hạn mới. Chưa cho phép chạy trên nhạc khi chưa đăng ký R2. Cần đối chiếu cả lỗi độ rộng stereo và lỗi theo nhãn clip vì phép chiếu tổng bằng 0 không ràng buộc hai đại lượng này.

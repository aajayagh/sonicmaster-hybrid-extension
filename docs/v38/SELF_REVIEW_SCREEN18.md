# screen18 · Một bước xoay pha chung có làm thay đổi tín hiệu?

**Đạt kiểm kỹ thuật trên 12 tín hiệu dựng. Chưa có kết quả trên bản thu.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen18/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_SCREEN18_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen18/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen18/receipt.json).

## Có thể giải thích kết quả chỉ bằng việc tổng hợp hai lần không?

Độ lệch cực đại khi phân tích rồi tổng hợp lại tín hiệu vừa dựng là 3,57628 × 10⁻⁷. Ở cả mười tín hiệu ngoài im lặng và đồng nhất, độ lệch cực đại của joint so với fixed sau khớp mức vượt 10⁻⁵. Ca dài 1.320.960 mẫu mỗi kênh có độ lệch 0,000556201. Mức 10⁻⁵ là dung sai kiểm kỹ thuật, chưa có ngưỡng cảm nhận. Phép xoay phi tuyến có tác động đo được. Chưa biết người nghe có nhận ra thay đổi hay thích hơn.

## Đã kiểm những gì ngoài cờ đạt?

Đối chiếu tệp đăng ký trên Git tại 2b2ea10, mã nguồn từng tệp, liên kết với [screen16](SELF_REVIEW_SCREEN16.md), biên nhận, SHA đầu ra và thứ tự đăng ký, LEASE, ACK. Một CPU riêng tư v1, không dữ liệu đính kèm, không Internet, 17,620 giây trong chương trình. Đọc riêng [công thức kiểm theo phần thực và ảo](../../scripts/v38/screen18_worker.py). Phép chiếu cực tiểu tính với phổ phân tích lại cố định. Bốn nhánh đều qua năm ô mẫu, kể cả tương quan triệt tiêu. Đối chiếu từng ngưỡng của 48 tổ hợp từ tệp đã lưu. Các số dưới đây làm tròn để trình bày.

| Đại lượng | Lớn nhất | Trần |
|---|---:|---:|
| Sai số hàm mục tiêu | 1,28883 × 10⁻⁷ | 10⁻⁶ |
| Vi phạm thứ tự cực tiểu | 4,37127 × 10⁻¹⁶ | 10⁻⁶ |
| Sai số công suất | 1,18418 × 10⁻⁷ | 10⁻⁶ |
| Tích chéo ở fixed, joint, mirror | 5,92144 × 10⁻⁸ | 10⁻⁶ |
| Chênh độ dịch của joint và mirror | 1,08667 × 10⁻⁷ | 10⁻⁶ |
| Hoán vị trái và phải | 2,38419 × 10⁻⁷ | 10⁻⁵ |
| Đồng nhất hoặc im lặng | 1,78814 × 10⁻⁷ | 10⁻⁵ |
| PCM24 so với tín hiệu đã chặn | 1,19209 × 10⁻⁷ | 2⁻²² |

## Có thể suy ra bảo toàn stereo sau xuất không?

Không. Mốc đo là ma trận của phổ đã chỉnh mức. Trong ca dài, độ lệch ma trận sau xuất của fixed, joint, mirror và independent lần lượt là 1,97271, 1,50713, 2,54053 và 2,99796 nhân 10⁻⁶. Ở ca có trễ, independent có độ lệch nhỏ hơn joint (0,000139296 và 0,000140162). Cả bốn nhánh đều có hai giá trị vượt biên trong ca quá tải. Giữ tích chéo của phổ mục tiêu trước tổng hợp không đủ để bảo đảm khớp bản sạch hoặc tránh cắt đỉnh. Không xếp hạng phương pháp bằng các tín hiệu này.

Các trường hợp dựng dùng chung mã tạo tín hiệu, STFT và xuất. Không kiểm được sai lệch chung của ba bước đó trên nhạc. Trước khi quyết định thử trên Val cần đối chiếu công trình pha đa kênh, xác định đóng góp riêng và khóa đường đối chứng có cùng biên độ, cùng cách xuất, cùng ngân sách suy luận. Không chọn mạng, cường độ hoặc số lần lặp từ các sai số trên. Giữ thứ tự xét project29 rồi joint31.

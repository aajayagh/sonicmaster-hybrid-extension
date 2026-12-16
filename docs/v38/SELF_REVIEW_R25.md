# R25 · Phản biện phép thêm X ở cùng mức PQ

**Giả thuyết không được ủng hộ.** Cả bốn ứng viên có cận dương ban đầu vẫn vượt cận khi cho phép đối chứng giữ nguyên X. Không có ứng viên mới qua cận hoặc đạt đồng thời. Chưa đủ điều kiện đề cử.

[Đăng ký tại 9684526](../../artifacts/10_extension/v5/post_c3b/r25/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_R25_DESIGN.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r25/receipt.json) · [Đầy đủ 37 trường hợp](../../artifacts/10_extension/v5/post_c3b/r25/sensitivity.csv) · [Từng lần bỏ nguồn và khoảng tin cậy](../../artifacts/10_extension/v5/post_c3b/r25/result.json).

## Mức chênh có thể đổi dù quyết định giữ nguyên?

Có. Mỗi hàng so với các đối chứng đã có ở chính vòng đó, rồi thêm quyền chọn X với trọng số chung. Khoảng hai phía là các phân vị ghép theo bản thu trên lượt có hỗ trợ. Cột cận dùng mức điều chỉnh theo số ứng viên cùng vòng và giữ phạt khi thiếu hỗ trợ.

| Ứng viên | Hiệu SSIM cũ | Hiệu mới | Khoảng 95% mới | Cận cũ | Cận mới |
|---|---:|---:|---:|---:|---:|
| g100k5 | 0,000657 | 0,000657 | [0,000185, 0,001128] | 0,000138 | 0,000137 |
| n100k5 | 0,005483 | 0,003340 | [0,002410, 0,004251] | 0,003961 | 0,002317 |
| h100k5 | 0,002747 | 0,002747 | [0,001687, 0,004633] | 0,001557 | 0,001557 |
| f100k5 | 0,000600 | 0,000600 | [0,000300, 0,000816] | 0,000300 | 0,000300 |

Với n100k5, cặp mới là fixed16 và X với xác suất X bằng 0,020187. Mức thay đổi −0,002143 [−0,003576, −0,001053] âm trong cả 10.000 lượt. Phải trình bày tác động lên độ lớn. Đây là hàng phụ nổi bật sau khi xem, không thay giả thuyết. [R16](SELF_REVIEW_R16.md) vẫn trượt ngưỡng PQ, airy và boom. Gần như giữ nguyên sau làm tròn không có nghĩa là bất biến ở mọi lượt. Chẳng hạn g100k5 có 43 lượt bị thu hẹp. Không có thêm lượt được hỗ trợ ở 37 trường hợp. Dấu âm trên các lượt chung đã có lý do hình học, không phải khám phá về âm học.

## Có được coi X là mốc khả thi không?

X chỉ là lựa chọn trong so sánh theo kỳ vọng. So với A0, X có ΔSSIM 0,172986 [0,157651, 0,188298] và ΔPQ −0,748627 [−0,840291, −0,661723]. X trượt PQ, KL và đủ 15 thuộc tính. Một đối chứng đạt mức PQ đích trong kỳ vọng không tự thỏa điều kiện thuộc tính. Không lấy trung bình FAD của hai hệ làm FAD của hỗn hợp.

## Vì sao một điểm FAD nằm ngoài khoảng?

Đối với X trừ M0-PCM24, hiệu gộp trực tiếp là 0,113842. Khoảng phân vị ghép là [0,110668, 0,150512]. Khoảng BCa chưa thay là [0,096588, 0,116929]. Theo hàm interval đã ghim, khi một đầu mút BCa ở ngoài khoảng ổn định của các lượt, phương án dự phòng xóa theo 20 nhóm dùng tâm là trung bình giá trị giả. Tâm này là 0,086347, khoảng t là [0,063115, 0,109578]. Không gắn khoảng cuối với điểm trực tiếp như thể chúng chung tâm. Hiệu trực tiếp khi bỏ từng bản nằm trong [0,110479, 0,117798]. Các cách báo đều cho cùng chiều, khác độ lớn. Đây là giới hạn của phép ước lượng, không phải lý do đổi thước đo sau khi thấy điểm.

## Kiểm độc lập và phạm vi

Đã kiểm định danh 11 nghiên cứu cũ, 179 hệ, thứ tự đủ 80 lần bỏ nguồn mỗi ứng viên, các khoảng, điều kiện kỹ thuật của đường bao tính theo hai cách, định hướng hiệu và SHA. Cả PQ và SSIM điểm cũ có sai lệch cực đại 0. Mỗi lần lấy mẫu gồm bản thu và bảy phiên bản, seed 42. Vẫn giữ cả nguồn có mẫu số clip lớn. Chỉ một phiên CPU, 59,943 giây trong worker, không có quyền tạm. Trước và sau phiên, 30 tệp trong kho riêng và không có cộng tác viên. Không phát hành kho.

Đã xem các điểm gốc trước thiết kế. Không lấy kết quả này để nhận độ phủ đồng thời cho nhiều vòng hoặc tính độc lập trên dữ liệu chưa chạm. Còn thiếu hệ học khác họ và R3. Nếu đưa vào bài, giữ thứ tự đăng ký, báo cả giả thuyết âm và thay đổi độ lớn, chỉ dùng số sinh từ Git.

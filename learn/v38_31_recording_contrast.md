# So sánh trong từng bản thu và khác biệt giữa các bản thu

- [Neuhaus và Kalbfleisch, Biometrics, 1998](https://doi.org/10.2307/3109770) phân biệt hai loại quan hệ với biến giải thích trong dữ liệu có cụm. [Curran và Bauer, Annual Review of Psychology, 2011, phần phân tách hiệu ứng](https://pmc.ncbi.nlm.nih.gov/articles/PMC3059070/) trình bày rủi ro gộp các cấp phân tích. Ở đây đơn vị là bản thu và các phiên bản suy hao, không phải người được theo dõi dọc.
- [Field và Welsh, JRSS B, 2007, Summary](https://doi.org/10.1111/j.1467-9868.2007.00593.x) phân tích các giả định khi lấy mẫu lại cụm. Không suy ra rằng bootstrap luôn có độ phủ chính xác. [Đối chiếu thứ hạng của SC203](../docs/v38/SELF_REVIEW_SCREEN11.md) còn cho thấy tính tỷ lệ trước khi cộng có thể thay số lượt hòa của BCa.

## Đại lượng của SC203

Dùng $n_{it}$ cho số phiên bản của bản thu $i$ với trạng thái nhãn $t$, $h_{it}$ cho số lần xảy ra đồng thời cả hai thay đổi. Khi cả hai nhóm đều có mặt, chênh lệch của bản thu là $d_i=h_{i1}/n_{i1}-h_{i0}/n_{i0}$. Mỗi bản đều có bảy phiên bản nên có thể biểu diễn $420d_i$ bằng số nguyên. Trọng số chính bằng nhau theo bản có đối chiếu.

Với hồi quy bình phương nhỏ nhất có hệ số chặn riêng cho mỗi bản và chỉ một biến nhị phân, trừ trung bình theo bản cho biến nhãn và biến kết quả. Tổng tích trong bản bằng $(n_{i0}h_{i1}-n_{i1}h_{i0})/7$. Tổng bình phương của nhãn đã trừ trung bình bằng $n_{i1}n_{i0}/7$. Tỷ số hai tổng qua các bản là trung bình $d_i$ theo số cặp khác trạng thái. Bản chỉ có một trạng thái đóng góp bằng không cho cả hai tổng. Không coi các cặp là quan sát độc lập.

Cách tính theo số cặp và tỷ lệ gộp đều là phụ. Việc giữ cùng bản thu giúp loại khác biệt cố định giữa các bài trong phép trừ. Nó không tách các suy hao đi kèm, thứ tự hiệu ứng, cường độ hoặc đặc tính riêng của từng phiên bản. Đây là phân tích mô tả sau khi biết các số gộp. [Phản biện thiết kế](../docs/v38/SELF_REVIEW_R24_DESIGN.md).

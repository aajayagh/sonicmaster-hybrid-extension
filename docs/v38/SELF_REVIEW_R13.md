# R13 · Phản biện sau khi gộp 19 phiên

**Đóng họ hiệu chỉnh tuyến tính theo giao thức. Chưa có ứng viên R3.** Đã kiểm lại [đăng ký](../../artifacts/10_extension/v5/post_c3b/r13/protocol.json), [thống kê huấn luyện](../../artifacts/10_extension/v5/post_c3b/r13/training.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r13/receipts.json), [bảng gốc](../../artifacts/10_extension/v5/post_c3b/r13/policies.csv), [hiệu trực tiếp](../../artifacts/10_extension/v5/post_c3b/r13/review_tables.md) và [kết quả đầy đủ](../../artifacts/10_extension/v5/post_c3b/r13/result.json). Phản biện này tách phép kiểm vai trò của chỉnh phổ khỏi phép kiểm vai trò của bộ chọn.

## Hai câu hỏi cho kết luận khác nhau

Ở mỗi ngưỡng, y giữ nguyên quyết định dùng A0 hoặc đầu ra đã xử lý khi so với t, v, w, c, e và i. Toàn bộ 24 cặp có hiệu PQ và SSIM dương, hai đầu khoảng danh nghĩa đều dương trên cả hai đại lượng. Hiệu KL và FAD tại điểm đều âm. Hiệu nhỏ. Cùng nguồn xuất hiện ở mọi phép so. Không coi đây là 24 lần lặp độc lập hoặc kết luận đồng thời đã hiệu chỉnh.

Khi giữ PQ thay cho ngưỡng, y40k5 là điểm duy nhất có hiệu dương, +0,001295. Cả 80 lần bỏ một nguồn vẫn dương, từ +0,000467 đến +0,002249. Tuy nhiên, khoảng theo nguồn [−0,004512, +0,003499] chứa 0 và cận dưới điều chỉnh là −0,006933. Kết quả bỏ từng nguồn chỉ kiểm ảnh hưởng của một quan sát. Bootstrap thay đổi trọng số nhiều nguồn và dựng lại toàn bộ biên. Không dùng tính ổn định khi bỏ nguồn để thay quy tắc đã khóa.

Cả y50k5, y65k5 và y75k5 có hiệu âm trong mọi lần bỏ nguồn. Cả bốn điểm có đủ 10.000 lượt trong miền đối chứng đầy đủ. Không thể giải thích thất bại bằng gán giá trị biên cho lượt thiếu. Cả bốn qua cổng điểm trong mọi lần bỏ nguồn. Riêng y40k5 có cận dưới khoảng ΔPQ so A0 ở trên −0,05. Không diễn giải qua cổng điểm là đã kiểm không thua kém ở quần thể.

## Đối chứng mạnh có hợp lệ không?

Đầu ra paired dùng bộ học trên toàn bộ clip, khớp vai trò đối chứng đã định trước. Nó đạt cổng điểm và không đảo khi bỏ nguồn. So M0, ΔPQ +0,019057 [0,015237, 0,023481] và ΔSSIM +0,002391 [0,001947, 0,002910]. Không nâng paired lên ứng viên sau khi xem số. Việc nó tham gia cả bốn đoạn thẳng tối ưu cho thấy cần phân biệt ích lợi của chỉnh phổ với lợi ích tăng thêm của từng quyết định theo clip.

Ở ba ngưỡng đầu, cả hai hệ kẹp t20k0 và paired đều qua cổng tại điểm gốc. t20k0 trượt ở 9 lần bỏ một nguồn. Ở y75k5, broad trượt clip. Không gọi mọi hỗn hợp là phương án triển khai hợp lệ. R14 đã khóa trên 114 hệ cũ, không thể dùng nó để chứng minh tính khả thi của 130 đối chứng R13.

## Bằng chứng kỹ thuật và giới hạn

Kiểm mã điều phối, nguồn từng fold và SHA của mô hình, vector FAD, gói gộp và đầu ra. Năm fold tách 420 nguồn với 80 nguồn phát triển theo mã. Bộ chỉnh không học PQ hay nhãn suy hao. Teacher dùng prompt. Đầu ra tại Val dùng một lõi cố định. Không có bằng chứng mới về khái quát ngoài miền.

Mức lệch cực đại giữa hai phương pháp giải hồi quy 2,683 × 10⁻¹³. Kiểm đồng nhất trên tám ID mỗi nhánh có mức lệch cực đại 9,537 × 10⁻⁷. Giữ đủ 2.240 đầu ra. Không có độ trôi ở bất kỳ chỉ số điểm hoặc guard của 114 hệ cũ. Sai lệch cực đại so mốc r05 ở PQ và KL × 1000 lần lượt 4,65 × 10⁻⁷ và 4,25 × 10⁻⁷. Bốn khoảng FAD so A0 dùng phương án jackknife theo nhóm, [tâm và khoảng phân vị](../../artifacts/10_extension/v5/post_c3b/r13/fad_intervals.csv) phải tách khỏi hiệu điểm. Cả hai quyền đọc crop và bốn quyền embedding đã đóng, kiểm HTTP 403.

## Quyết định

Không chỉnh lại mức hồi quy, cường độ hay ngưỡng của R13. Hướng tiếp theo phải thay đổi cách tạo dạng sóng và phải giữ paired, bốn luật y cùng toàn bộ hệ đã kiểm trong đối chứng. [Đổi kênh và dấu](../../learn/v38_18_symmetry.md) là cơ chế mới có đối chứng tách riêng. Chỉ xem là có ích nếu vượt biên cùng PQ theo giao thức mới. Không mở tập xác nhận hoặc chấm chính thức.

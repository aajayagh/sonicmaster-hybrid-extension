# Phản biện thiết kế bộ lọc phức chung R18

**Đánh giá trước huấn luyện.** [Giao thức](../../artifacts/10_extension/v5/post_c3b/r18/protocol.json) · [căn cứ và công thức](../../learn/v38_22_shared_filter.md) · [bộ lọc](../../scripts/v38/method18.py) · [học](../../scripts/v38/train18.py) · [kiểm cấu trúc](../../scripts/v38/test_r18_contract.py). Khi lập kế hoạch, R16 và R17 chưa có kết quả tổng hợp. Không dùng điểm riêng một phiên để chọn giả thuyết.

## Hệ nào được quyền đi tiếp?

Chỉ f100k5 phối đều dạng sóng paired với đầu ra bộ lọc trên cùng hai tín hiệu. Giữ 169 hệ cũ và thêm bốn đối chứng. Cận dưới hiệu chỉnh phải dương trên toàn bộ 173 đối chứng. Mọi cổng tuyệt đối vẫn giữ nguyên. Dừng họ này nếu không đạt. Thiếu kết quả R17 thì không gộp với một danh sách ngắn hơn.

| Đối chứng | Điều bị thay đổi | Điều chưa chứng minh được |
|---|---|---|
| direct18 | Bỏ đầu ra paired của V5 | Không so tốc độ chỉ từ thời gian chấm |
| real18 | Tắt quay pha của hệ số trong cả học và dùng | Vẫn có tương quan phức ở đầu vào, số bậc tự do hiệu dụng có thể thấp hơn |
| level18 | Che hai đặc trưng tương quan chéo khi dự đoán | Vẫn dùng hai tín hiệu để tổng hợp và tính mất mát |
| simple18 | Đặt hệ số thực cố định bằng nhau, không học | Giữ chuẩn RMS và phép trộn với paired |

## Những ngộ nhận cần tránh

1. Cấu trúc mạng nhỏ gần R16 giúp giữ quy mô tương tự nhưng không phải so sánh chỉ thay một tham số. Mô hình mới dự báo hệ số trộn phức cho X và S, dùng sai số tái tạo cùng log năng lượng. Không suy lợi ích từ mức mất mát trong huấn luyện. Chỉ quy tác dụng riêng cho việc quay pha hoặc đặc trưng tương quan khi đạt tiêu chí chính và khoảng trực tiếp tương ứng có cận SSIM dương.
2. Học trên 2.940 đoạn ngắn từ 420 nguồn, tách khỏi 80 nguồn đánh giá theo ID bản thu. S chỉ được căn với X. Tín hiệu sạch chỉ tạo phần đích của hàm mất mát. Không dùng PQ, nhãn suy hao, tên nghệ sĩ hoặc kết quả R16, R17 trong mô hình. Các bản ghi có thể cùng nghệ sĩ như đã nêu ở [kiểm nguồn](R3_SOURCE_AUDIT.md).
3. Bộ lọc áp cùng hệ số cho cả hai thành phần ở một ô. Điều này vẫn có thể thay đổi vị trí không gian do tỷ lệ giữa X và S thay đổi. Giữ mọi đối chứng thất bại về stereo và toàn bộ cổng, không đặt trước chiều thay đổi sai số.
4. Mục tiêu trên phổ trước tổng hợp chưa chắc phản ánh sai số của tín hiệu đã qua STFT nghịch, chuẩn hóa và cắt đỉnh. Kiểm riêng đẳng thức năng lượng ở lô học đầu, tính hữu hạn, mã băm, số bước và tính toàn vẹn của từng lần kết xuất. Không coi 5 giây là bằng chứng về nhạc dài.
5. Nếu R16 hoặc R17 đủ điều kiện, giữ quyền ưu tiên trước R18. Không chọn giữa các kết quả xác nhận. Huấn luyện độc lập có thể chạy trên hai tài khoản đã đóng quyền từ R16, chỉ sau đối chiếu quota và giao thức trên origin. Phải xác minh thu quyền ngay khi đủ đầu ra của mỗi tài khoản.

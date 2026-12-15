# Phản biện riêng R11 · Điều chỉnh mức theo thời gian

**Không có ứng viên cho R3.** Phản biện tách biệt với việc chạy mã. Kiểm lại danh sách trước khi đọc kết luận, đối chiếu độc lập bảng CSV, kết quả JSON, mã worker tại 1d6c057, 12 biên nhận và ba lượt thu quyền. Nguồn gốc, bảng và SHA có trong [gói R11](../../artifacts/10_extension/v5/post_c3b/r11/receipts.json).

**Cổng kỹ thuật.** Mỗi phiên đo 560 đoạn trên đủ 80 nguồn. Ba đầu ra có manifest khác nhau. Sai số tái tạo cực đại 9,537×10⁻⁷ trong các phép thử đã đăng ký. Cả 99 điểm đã lưu, các guard và ba mốc M3 phát lại không trôi. So mốc R05, độ lệch tối đa ở PQ 4,65×10⁻⁷ và ở KL×1000 là 4,25×10⁻⁷. Đúng ma trận trọng số cũ. Tám phần phủ toàn bộ chỉ số, gồm cả lượt bỏ từng nguồn. Không có sai lệch đủ lớn để giải thích kết luận.

**Liệu chất lượng đủ tốt dù trượt so cùng PQ?** Bốn ứng viên đạt mọi ngưỡng điểm, kể cả khi lần lượt bỏ một nguồn. Cận dưới ΔPQ so A0 đều thấp hơn −0,05. Vì vậy chỉ nói qua cổng điểm. Cả ba đầu ra không phân tuyến trượt guard clip.

**Kết luận có do một đầu mút không đạt hay một ngoại lệ không?** Ba ngưỡng đầu được kẹp bởi v40k5 và v75k5. Cả hai đạt cổng ở mọi lượt bỏ nguồn. w75k5 dùng một đầu t90k5 trượt clip. Dù vậy, v75k5 cùng ngưỡng với w75k5 tự nó đã có PQ và SSIM cao hơn. Tại cả bốn ngưỡng, so trực tiếp với phương án một dải hoặc phương án tĩnh có cùng mặt nạ cho hai hiệu PQ và SSIM đều âm, cả hai đầu KTC ghép danh nghĩa đều âm. So với bản đối xứng thì SSIM của phương án chỉ giảm lại cao hơn. Đây là so sánh phụ trong giao thức, không kiểm định đồng thời mọi ablation. Không khẳng định mọi hỗn hợp đều đạt guard hoặc một hệ vượt mọi thước đo.

**Có đủ miền so không?** Cả bốn điểm đầy đủ có 10.000 lượt hỗ trợ và cả bốn KTC điều kiện nằm dưới 0. Mọi lượt bỏ từng nguồn vẫn âm. M1 hẹp có vẻ thuận lợi hơn, song w75k5 chỉ được bao 9.484 lượt, dưới ngưỡng 9.500. w40k5 có KTC so M1 dương nhưng mất 334 lượt. Không thay cổng bằng M1. Cận −2 ở một số hàng M1 do quy tắc đặt sàn trên lượt ngoài miền.

**Tại sao hiệu FAD có thể nằm ngoài khoảng?** Xem [từng hiệu](../../artifacts/10_extension/v5/post_c3b/r11/fad_intervals.csv) và [hàm interval](../../scripts/extension/v5_plan_dev_stats.py). Có 120/351 hiệu dùng phương án jackknife t theo 20 nhóm khi BCa bất ổn, gồm cả bốn hiệu ứng viên so A0. Ví dụ w40k5 có hiệu trực tiếp −0,057909 và tâm jackknife −0,042659. Bảng tách điểm gốc, khoảng BCa và tâm của khoảng báo cáo. Mọi hiệu đều ghép trước khi tính khoảng, FAD dùng embedding gộp. Không lấy khoảng quanh tâm đã hiệu chỉnh làm lý do chọn mô hình.

**Quyết định.** Bằng chứng bất lợi không phụ thuộc riêng vào một điểm hay đối chứng quá mạnh. Đóng hướng chỉ giảm công suất ngắn hạn. Không thăng hạng một đối chứng sau khi thấy số. Thử thay đổi hệ số phức có giữ chuẩn thay đổi trước nghịch đảo nếu được đăng ký mới. Chưa có đánh giá ngoài mẫu, chưa xác định người nghe ưu tiên hệ nào.

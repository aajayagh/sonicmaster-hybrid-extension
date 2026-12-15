# R10 · Phản biện riêng

**Không chọn q60k5, q70k5, q80k5 hay q90k5.** Rà soát kỹ thuật và thực nghiệm theo [trục ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Không phải quyết định phản biện ngoài.

- Bốn luật qua cổng tuyệt đối trên toàn bộ Val. Hiệu SSIM so biên tại cùng PQ âm cho cả bốn, cận trên của từng khoảng phân vị có giao cũng dưới 0. Không gọi mức ý nghĩa trên Val là bảo đảm sau nhiều vòng. Khi bỏ từng nguồn, không hiệu nào dương.
- q60k5 chỉ có 7.744 lượt được M1 bao, q90k5 có 9.404. Không dùng M1 để thay quyết định. t40k5 và t75k5 cùng qua cổng, bao ba điểm từ q70k5 trở lên. Tại điểm thấp nhất còn có t20k0 vốn nhạy với nguồn. Không kết luận về khả năng triển khai của mọi hỗn hợp.
- Bỏ nguồn 632410 làm bright của q60k5 từ 0,041430 lên 0,050052. PQ, KL và SSIM vẫn qua. Ba ứng viên khác không đảo. Khoảng cách matched của q60k5 ở lượt đó vẫn âm, −0,005786. Việc một quyết định bright đổi không phải lý do chính loại họ phương pháp. Giữ nguồn trong báo cáo.
- Chênh lệch MR-STFT của các crop train là đại lượng thay thế. Đầu ra train ngắn, suy luận Val dùng cue trung bình nhiều chunk. Tỷ lệ giữ thật bão hòa dưới giới hạn utility. Không có phân tích nhân quả quy lỗi cho dịch chuyển này. Không dùng lại thông tin r09 làm nhãn, không huấn luyện với PQ.
- Xác nhận đúng 420 nguồn train và 80 nguồn Val, tách hoàn toàn, năm fold cố định. Tái hiện dự báo cây từ cấu trúc đã lưu không sai khác. Kiểm 73 hệ có trước, ba mốc M3 và hash ma trận bootstrap, không lệch điểm. Sáu bản sao sửa sai ở bước chọn, đối chiếu M3, trọng số, tỷ lệ giữ, số lượt có giao và bỏ nguồn đều bị từ chối.
- Hạn chế quan trọng là cả năm vòng V38 cùng bộ phát triển. Chưa có ứng viên để xác nhận. Dừng chỉnh mô hình xếp tầng trên ba đại lượng và mục tiêu này. Chuyển sang thay đổi chính đầu ra có thể lựa chọn, bắt đầu bằng kiểm dữ liệu và chi phí.

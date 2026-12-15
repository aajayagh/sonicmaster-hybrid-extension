# Phản biện riêng bản L có phân tích ảnh hưởng

**Dự đoán reject ở ICME.** Đã kiểm [bài tiếng Anh](paper/main.pdf) SHA-256 59ec06e19986cc039fc5f6f87f6f43c14a98ff2f09dd12d7cb6b5f3a5b70cc77 cùng [phụ lục](paper/supplement.pdf) SHA-256 b967876906f33593154b4d1a1fccfbd1c2055e0e697f00c211d28aa988650982. Đây là lượt tự phản biện sau khi đóng hai bản dựng, tách khỏi lượt [kiểm chẩn đoán](SELF_REVIEW_R19.md). Dùng [tiêu chí 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/) theo bản lưu trong [sổ nguồn](source_checks.csv). Chưa có bằng chứng về thang điểm của biểu mẫu 2027.

| Tiêu chí | Đánh giá và điều cần giải quyết |
|---|---|
| Phù hợp | Cao. Chọn hệ phục hồi qua chất lượng dự báo, âm sắc và stereo là câu hỏi sát thực hành. |
| Độ mới | Trung bình. Điểm tốt nhất của bản mới là lượng hóa nguồn chi phối mẫu số và đối chiếu ba nhóm bootstrap trên cùng phép đo. Đồng nhất thức đại số là công cụ. |
| Độ đúng | Khá trong phạm vi mô tả. Chỉ kết luận trên tập đã xem. Tỷ lệ 24/164 không phải ước lượng tần suất trong một quần thể mô hình. |
| Thí nghiệm | Còn yếu về tính tổng quát. Cả phân tích ban đầu lẫn chẩn đoán đều dùng cùng 80 bản thu. Không có xác nhận độc lập và chưa đo nghe. |
| Tái lập | Khá. Hai bản dựng, 60 tệp sinh, 126 phiên được đối chiếu. Chưa tái tạo ở máy khác, chưa có đối chiếu từng byte của lớp mẫu gốc. |
| Trình bày | Khá. Bài chính sáu trang, tóm tắt 129 từ. Phụ lục chín trang có bảng 24 cùng phần giải thích. Kết luận chính ở trang năm tiếp sang trang sáu. Cần giảm số mã cánh nếu bổ sung kết quả. |
| Tài liệu | Khá. 24 khóa, Efron chỉ làm cơ sở cho việc tái khai thác bootstrap. Phân tầng theo số lần xuất hiện là mô tả của nhóm. |
| Tin cậy | Khá về truy xuất số liệu. Thấp về mức chuyển miền. Không đề xuất giải thưởng. |

## Thử bác bỏ các phát biểu nổi bật

- **Mẫu số là lời giải thích duy nhất?** Không. Cùng một đầu vào nhưng n100k5 qua clip và h100k5 trượt. Tử số còn phụ thuộc tín hiệu ứng viên. Công thức trong phụ lục chỉ ra cả hai thành phần. Không suy từ tỷ trọng 86,87% sang lỗi dữ liệu.
- **Các lượt bootstrap là một phép tái lập?** Không. Đều từ cùng mẫu ban đầu. Việc đã biết nguồn làm đảo kết luận trước ngày đăng ký chẩn đoán được công bố. Chia nhóm theo nguồn đó trong từng lượt không là xác nhận mới. Giữ R19 tách khỏi số vòng phát triển phương pháp.
- **Sai nguồn M0 có làm mất kết luận?** Đã đọc lại [bộ chấm](../../scripts/v38/summary.py) và [bảng đính chính](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json). Nguồn của cột M0 trong phép so chính đúng ngay từ đầu. Kiểm sửa dãy trực tiếp trong phân tích bổ sung và truy xuất [r1 lỗi](../../artifacts/10_extension/v5/post_c3b/r19/failure.json) trước khi nhận [kết quả](../../artifacts/10_extension/v5/post_c3b/r19/result.json).
- **So với các bài được nhận?** [Năm bài cùng venue](ICME_COMPARISON_UDMGQ.md) vẫn nêu các khoảng trống đã thấy ở [bản L](SELF_REVIEW_L_DRAFT.md). So với SongFormer, thiếu nhiều miền. So với GAANet, thiếu phân tách tốc độ suy luận. SenSE gợi một thước đo nội dung độc lập. Với AudioMoG cần điểm nghe bên cạnh đối chứng chi phí. Robust Generative Audio Quality Assessment đặt câu hỏi về độ tin cậy PQ ngoài miền. Phép phân rã mới chưa lấp các khoảng trống đó.

**Quyết định.** Giữ bản này làm mốc phát triển. Không chốt cấu hình, không phát hành. Tiếp tục đo trực tiếp theo thứ tự đã đăng ký. Ưu tiên xác nhận sạch cho ứng viên đủ điều kiện. Chưa lập SELF_REVIEW_FINAL.

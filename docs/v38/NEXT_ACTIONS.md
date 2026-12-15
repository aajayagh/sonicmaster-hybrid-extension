# V38 · R13 và chẩn đoán R14

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 kết thúc với technical_hold. Xem SELF_REVIEW_R12.md, LEASE.md và r12/parity.json. Đã dùng hết ba lần sửa. Không tính FAD, không so cặp, không gửi lại, không cấp quyền cho R12.
3. R13 ở 4a5aa82. Đã kiểm scripts.v38.training13 và tệp training.json. Không gửi lại các fold hoặc fit. Không mở lại bộ crop. Kiểm từng phiên kết xuất trước khi thu. R11 là họ đối chứng có kết quả hợp lệ gần nhất.
4. Đã cập nhật bản giấy và chỉ mục qua R12. Phân biệt số đã đăng ký, đã đo từng phần và đã phân tích đủ. Sau khi gộp R13, lưu bảng và phản biện riêng trước khi viết tiếp.
5. Chưa đủ điều kiện R3. Không mở nguồn xác nhận, Official Test hoặc Locked Confirm. Screen01 và screen02 đã thu, không gửi lại. Không dùng MAESTRO r05 làm xác nhận mới. Không nộp bài hoặc phát hành.

6. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Dùng một dispatcher dưới caffeinate -i, từ W. Kiểm scripts.v38.round13.protocol(True), thư mục $K/r13, jobs, submitted, collected, pins, crops và access. Không lặp nếu đã có yêu cầu. Đọc lại bốn tệp trước GPU. Mỗi lần gửi kiểm hạn mức và LEASE trước API.
7. R13 đã gửi bốn đầu ra paired, intercept, single và stationary. Chỉ dùng round13 collect trên phần chưa thu. Kiểm cùng một SHA bộ hệ số, toàn bộ bản kê xuất, thử đồng nhất và phiên bản bộ chấm. Không đọc điểm để chọn bước kỹ thuật.
8. Sau bốn đầu ra dùng share13 waves prepare, upload một lần, verify. Chỉ sau khi có biên nhận riêng tư dùng share13 access grant và readback cho bốn người, mỗi người hai phần theo giao thức. Sau khi thu đủ từng người phải access revoke và denied. Sau đó stage prepare, upload, verify rồi round13 build, submit, collect summary. Kiểm độc lập R6 trước mọi kết luận.
9. Sau summary dùng scripts.v38.audit13 và scripts.v38.report13. Kiểm lần đầu thực tế kết quả, thống kê, quyền và thời gian riêng từng loại thiết bị. Không dùng dữ liệu R12 bị giữ để bổ sung so sánh. Xem SELF_REVIEW_FMA_DIRECTORY.md trước bất kỳ dự thảo nào về xác nhận.
10. Sau R6 riêng và commit số đo R13 mới dùng make_tables --through r13. Chưa sửa mô tả bài theo kết quả chưa có. Kiểm số liệu, tách chi phí CPU và GPU, cập nhật TeX và tự phản biện trước khi dựng bản mới. Lịch gốc thực sự chạy, không tạo lịch hoặc goal khác.

11. R14 đã thu, audit14, report14 và SELF_REVIEW_R14. Không gửi lại. Chỉ sau khi kết quả R13 và R14 có trong Git mới dựng số cả hai vòng bằng make_tables --through r14. Đối chiếu số giờ và chỉ mục theo thời gian gửi. Giữ R3 độc lập.

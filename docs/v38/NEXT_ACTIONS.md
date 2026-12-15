# V38 · Gộp R17 khi đủ năm phiên, giữ nguyên thứ tự R18 và R20

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Dựng bài qua R16 với phân tích hậu kiểm R19. Đã kiểm influence-02/03 với 24 khóa và 60 tệp. Xem SELF_REVIEW_INFLUENCE_DRAFT.md. Bản tiếp theo còn phải kiểm SHA, phông, hai lượt dựng mới, nguồn, ẩn danh và phản biện sau đóng băng.
4. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Một điều phối dưới caffeinate -i, kiểm origin và LEASE trước gửi.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. R16 đã kiểm đủ 17 phiên và một phiên lỗi riêng. Xem influence_correction.json thay một ô minh họa M0 trong influence.json. Tất cả kết quả gộp gốc đã dùng đúng panel0.
7. R18 học xong theo d783d81, cả hai quyền đóng. Không gửi lại mạng. Không dùng điểm riêng. Xem SELF_REVIEW_R18_TRAINING.
8. R15 và R16 đều chưa đạt. Giữ cả các hệ trượt điểm trong nhóm đối chứng. Không cấp lại quyền cũ.

9. screen01–05 đã kiểm. Sổ 124 dòng đã qua run_index --through r16 --check. Chỉ đưa kết quả mới vào sau khi có Git.
10. R17 đã thu b100k5, e100k5, reverse17 và power17. Chỉ còn teacher17 RUNNING lúc 02:59 VN. Kiểm $K/r17/collected và LEASE trước thu. Không gửi lại hoặc chọn từ tệp lẻ.
11. Xem SELF_REVIEW_R17_DESIGN, round17, share17, audit17, report17. Thu đầy đủ kết xuất trước khi dùng waves. Kiểm đã đóng quyền R16 trước khi cấp quyền embedding R17. Thu từng cặp rồi thu hồi ngay và kiểm denied. Bộ gộp R17 cần đủ bằng chứng R16 trong Git. Không chọn giữa các kết quả xác nhận.
12. R18 đã gửi f100k5, direct18, real18, level18, đang RUNNING lúc 02:59. Chỉ gửi simple18 sau khi thu summary R17, kiểm chỗ trống trước. Không mở quyền embedding R18 khi còn quyền R17.
13. R19 xong. Không gửi lại r1 hoặc r2. Đã cập nhật và kiểm run_index --through r19, cả 126 dòng và hai phiên R19. Các vòng còn chạy không được coi là hoàn tất.
14. Đang ưu tiên kết quả mới và cơ chế có thể kiểm được trên nhiều nguồn. Kiểm lại phiếu ICME và lớp mẫu từ nguồn chính thức trước khi tự chấm cuối. Chưa có xác nhận R3.
15. R20 đã học xong. Cả hai quyền đóng, xem SELF_REVIEW_R20_TRAINING. Đã kiểm và tạo đủ năm gói CPU. Không build hoặc train lại. Tận dụng chỗ sau khi R18 có đủ việc và đảm bảo chỗ gộp của mỗi vòng.
16. R20 còn time20, free20, input20, teacher20 và mean20. Tối đa bốn CPU R20 trước khi R18 gộp xong. Kiểm R18 đã đóng quyền trước khi cấp quyền embedding. Không gộp trước khi R18 có bằng chứng Git.
17. screen06 kiểm các đầu vào còn thiếu của 133 luật, chỉ trên Val. Xem SELF_REVIEW_SCREEN06_DESIGN và screen06/protocol.json. Gói đã build sau b8f942a, chưa gửi. Không build lại. Kiểm origin, $K/screen06 và LEASE trước khi gửi. Chỉ dùng CPU chủ gốc khi đủ hạn mức và không ảnh hưởng lượt gộp. Không dùng chỗ cho summary R17 hoặc R18.
18. Đoạn LaTeX phương pháp R17 chuẩn bị ở $K/paper/cross-methods-01. Chưa gắn số hoặc dựng. Khi đủ bằng chứng R17 trong Git, dùng make_tables --through r17 và kiểm ba dấu đã đăng ký bằng interpret17. Giữ kết luận đúng phạm vi, không lấy phân tích phụ thay điều kiện đề cử.

19. screen07 chỉ kiểm ghép trên mảng dựng. Xem SELF_REVIEW_SCREEN07_DESIGN, scripts.v38.screen07_dispatch và screen07_audit. Trước khi build, submit hoặc collect phải đối chiếu Git, $K/screen07, API và LEASE. Chỉ một phiên CPU riêng gianghuongtruong. Không lặp lần thành công. Không thay nghĩa của R17, R18, R20.

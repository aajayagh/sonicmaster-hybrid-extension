# V38 · Ưu tiên gộp R17 rồi R18, tận dụng GPU cho R20

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Bản thảo qua R16 đã kiểm, xem SELF_REVIEW_L_DRAFT.md, REPRODUCE.md và đính chính M0. Chưa đủ R6. Không chạy lại các bản dựng đã có.
4. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Một điều phối dưới caffeinate -i, kiểm origin và LEASE trước gửi.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. R16 đã kiểm đủ 17 phiên và lỗi riêng trong sổ 124 dòng. Minh họa cũ trong influence.json có một ô M0 bị thay bằng influence_correction.json. Các kết quả gộp gốc đã dùng đúng panel0.
7. R18 học xong theo d783d81, cả hai quyền đóng. Không gửi lại mạng. Không dùng điểm riêng. Xem SELF_REVIEW_R18_TRAINING.
8. R15 và R16 đều chưa đạt. Giữ cả các hệ trượt điểm trong nhóm đối chứng. Không cấp lại quyền cũ.

9. screen01–05 đã kiểm. Sổ 124 dòng đã qua run_index --through r16 --check. Chỉ đưa kết quả mới vào sau khi có Git.
10. R17 đã gửi đủ b100k5, e100k5, reverse17, power17, teacher17. Kiểm $K/r17 và LEASE. Chỉ thu những phiên chưa có đầu ra trên máy. Tận dụng chỗ CPU trống cho R18 dưới hạn mức, giữ chỗ cho summary R17.
11. Xem SELF_REVIEW_R17_DESIGN, round17, share17, audit17, report17. Thu đầy đủ kết xuất trước khi dùng waves. Kiểm đã đóng quyền R16 trước khi cấp quyền embedding R17. Thu từng cặp rồi thu hồi ngay và kiểm denied. Bộ gộp R17 cần đủ bằng chứng R16 trong Git. Không chọn giữa các kết quả xác nhận.
12. R18 đã build cả năm CPU, chưa gửi. Không build lại. Chỉ gửi một lần từng vai trò f100k5, direct18, real18, level18, simple18 khi có chỗ. Trước khi thu summary R17 chỉ dùng tối đa bốn CPU cho R18. Không cấp quyền embedding R18 khi còn quyền R17.
13. R19 xong. Không gửi lại r1 hoặc r2. Sau khi R19 vào Git, cập nhật run_index --through r19 và kiểm lại, gồm hai phiên R19. Các vòng còn chạy không được coi là hoàn tất.
14. Đang ưu tiên kết quả mới và cơ chế có thể kiểm được trên nhiều nguồn. Kiểm lại phiếu ICME và lớp mẫu từ nguồn chính thức trước khi tự chấm cuối. Chưa có xác nhận R3.
15. R20 xem SELF_REVIEW_R20_DESIGN, protocol và origin. Đối soát $K/r20/jobs, submitted, crops, LEASE và API. Chỉ gửi từng vai trò mới một lần. GPU fitpair và fitinput trên vyonle, fitteacher trên gianghuongtruong. Sau khi thu đủ từ từng người, thu hồi quyền ngay và kiểm 403, rồi training20.
16. Không dành chỗ CPU của R17 và R18 cho R20. Chuẩn bị năm gói CPU sau khi kiểm việc học. Bảo toàn năng lượng chỉ trước tổng hợp. Không gộp trước khi R18 hoàn tất và có bằng chứng Git. Không chạm dữ liệu khóa.

# V38 · Dựng bài qua R16, chẩn đoán R19 và giữ chỗ cho R17, R18

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Bản thảo đã kiểm đến R15. Xem SELF_REVIEW_V_DRAFT.md và REPRODUCE.md. Giữ mốc này tới khi gộp đủ R16, phản biện và kết quả ở Git. Chưa đạt R6.
4. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Một điều phối dưới caffeinate -i, kiểm origin và LEASE trước gửi.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. R16 hoàn tất, xem SELF_REVIEW_R16.md. Không chạy lại. Không chọn hệ trượt gate. Đưa kết quả vào bản thảo sau khi có Git. Đối chiếu 17 biên nhận và một lỗi r1 tách riêng.
7. R18 đã hoàn tất ba mạng theo d783d81, training18 đã kiểm, đóng quyền cả hai tài khoản. Không gửi lại. Xem SELF_REVIEW_R18_TRAINING. CPU ưu tiên teacher17 sau summary R16.
8. R15 đã đóng ở c98f24d, xem SELF_REVIEW_R15.md. Đã kiểm eligibility, run_index, make_tables qua R15. Ghi cả trường hợp g100k5 qua cận nhưng trượt stereo. Không mở lại quyền R15.

9. screen01–05 đã kiểm xong. Không gửi thêm. Xem SELF_REVIEW_SCREEN04.md và SELF_REVIEW_SCREEN05.md. Đã kiểm run_index --through r15 --check với 106 phiên, giữ nguyên thứ tự. Kiểm số liệu R16 khi có kết quả sẵn trong Git, không suy từ tệp lẻ.
10. R17 đã gửi đủ b100k5, e100k5, reverse17, power17, teacher17. Kiểm $K/r17 và LEASE. Chỉ thu những phiên chưa có đầu ra trên máy. Tận dụng chỗ CPU trống cho R18 dưới hạn mức, giữ chỗ cho summary R17.
11. Xem SELF_REVIEW_R17_DESIGN, round17, share17, audit17, report17. Thu đầy đủ kết xuất trước khi dùng waves. Kiểm đã đóng quyền R16 trước khi cấp quyền embedding R17. Thu từng cặp rồi thu hồi ngay và kiểm denied. Bộ gộp R17 cần đủ bằng chứng R16 trong Git. Không chọn giữa các kết quả xác nhận.
12. R18 đã build cả năm CPU, chưa gửi. Không build lại. Chỉ gửi một lần từng vai trò f100k5, direct18, real18, level18, simple18 khi có chỗ. Trước khi thu summary R17 chỉ dùng tối đa bốn CPU cho R18. Không cấp quyền embedding R18 khi còn quyền R17.
13. R19 là phép kiểm ảnh hưởng, không thêm phương pháp. Kiểm đăng ký trên origin, kiểm $K/r19 và LEASE. Chỉ chạy scripts.v38.round19 build, submit một lần, collect khi hoàn tất, rồi scripts.v38.audit19. Không chọn lại. Phản biện riêng trước kết luận.
14. Các đoạn LaTeX chuẩn bị cho R16 ở $K/paper/level-methods-01/assembled gồm main.tex, supplement.tex, references.bib, CITATION_CHECK.md và hai tệp tóm tắt tiếng Việt. Chỉ dùng khi đã kiểm, phản biện, commit R16 và chạy make_tables --through r16. Giữ bản chính không quá sáu trang, đối chiếu ẩn danh, khóa trích dẫn và cả hai PDF.

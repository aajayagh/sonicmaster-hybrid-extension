# V38 · Thu R16 và kiểm cơ chế stereo sau R15

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Bản thảo đã kiểm đến R15. Xem SELF_REVIEW_V_DRAFT.md và REPRODUCE.md. Giữ mốc này tới khi gộp đủ R16, phản biện và kết quả ở Git. Chưa đạt R6.
4. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Một điều phối dưới caffeinate -i, kiểm origin và LEASE trước gửi.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. R15 đã đóng ở c98f24d, xem SELF_REVIEW_R15.md. Đã kiểm eligibility, run_index, make_tables qua R15. Ghi cả trường hợp g100k5 qua cận nhưng trượt stereo. Không mở lại quyền R15.
7. R16 đã thu đủ ba mạng. Hai quyền crop đóng 403. Đã gửi cả năm CPU. onlyx16-r1 ERROR không tệp đầu ra vì lệch SHA nền R13. Lưu failure_onlyx16.json. Sửa theo repair_onlyx16.json tại 54ec9ff, đã gửi duy nhất onlyx16-r2. Không gửi trùng. Kiểm $K/r16/{pins,jobs,submitted,collected,failed} và LEASE. Chỉ thu n100k5, h100k5, onlyx16, onlys16, fixed16 bằng caffeinate -i "$P" -B -m scripts.v38.round16 collect nếu thiếu. Lệnh tự dùng r2 cho onlyx16.
8. Nếu r2 lỗi, giữ log và số thứ tự nếu có, không bỏ đoạn hoặc hạ tiêu chuẩn. Kiểm bộ nền, xác minh có chấm hay không rồi chọn phương án kỹ thuật riêng nếu cần. Không lặp phép đo thành công.
9. Nghiên cứu tách kênh tổng và hiệu theo bằng chứng R15 song song với việc thu R16. Không dùng kết quả gộp chưa có để chọn cách chạy. Chưa chạm tập xác nhận.
10. Chỉ sau khi đã thu đủ năm kết xuất R16 hợp lệ mới chuẩn bị waves. Tách READER của embedding tương tự R15 nhưng phải kiểm denied R15 trước. Thu và đóng quyền từng cặp rồi stage, summary. Cần đủ R15 để gộp R16. Xem scripts.v38.audit16, report16 và run_index. Không thay biên hoặc chọn đối chứng sau khi đo.
11. screen03 đã kiểm ở r2, xem SELF_REVIEW_SCREEN03.md. Đã có 104 dòng sổ qua R15 và screen03. Không coi kiểm kỹ thuật là xác nhận trên dữ liệu thật.

# V38 · R15 và bản thảo qua R14

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Đã dựng và kiểm bài, bảng và phụ lục đến R14, xem SELF_REVIEW_YF_DRAFT.md. Giữ nguyên mốc đã kiểm. R15 chỉ đưa vào bài sau gộp, kiểm, phản biện và lưu kết quả vào Git. Chưa đạt R6.
4. R15 xem learn/v38_18_symmetry.md và SELF_REVIEW_R15_DESIGN.md. Giữ đủ 134 hệ đã kiểm qua R13. Không khởi chạy trước khi kiểm origin chứa giao thức. Một điều phối dưới caffeinate -i và đúng LEASE. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. Đã đối chiếu origin và gửi views đúng một lần. Kiểm scripts.v38.round15.protocol(True) và $K/r15/{pins,jobs,submitted,collected,access}. Chỉ dùng caffeinate -i "$P" -m scripts.v38.round15 collect views nếu chưa thu. Không gửi lại.
7. Kiểm biên nhận và toàn bộ SHA kết xuất. Sau đó chạy 5 nhánh CPU neg, lr, neglr, anchor và g100k5 tại chủ gốc theo chỗ còn trống. Kế tiếp dùng share15 waves prepare, upload một lần và verify. Chỉ cấp access grant và readback cho 4 người đọc mới trong thời gian đo FAD. Thu đủ hai phần mỗi người thì thu quyền, xác minh denied ngay. stage prepare, upload, verify riêng tại chủ gốc. Cuối cùng dùng round15 build, submit, collect summary, audit và phản biện. Không xử lý lại phần đã hoàn tất.

8. Kiểm trước gộp bằng scripts.v38.test_r15_contract. Mã audit15 và report15 đã có. Kiểm gói stage đúng 19 tệp từ API gồm một chỉ mục, 10 tệp điểm và 8 phần FAD. Sau khi thu summary, chạy bằng "$P" -B -m scripts.v38.audit15 rồi scripts.v38.report15. Tự phản biện riêng trước mọi kết luận. Chỉ cập nhật run_index.csv qua R15 khi kết quả và LEASE đủ trên Git.

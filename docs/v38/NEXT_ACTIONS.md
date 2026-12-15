# V38 · R12

1. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. B=~/Documents/ChatGPT/sc203-hybrid-v36, P=$B/.git/v36-runtime/bin/python, K=$B/.git/v38. Dùng một dispatcher dưới caffeinate -i. Đối chiếu scripts.v38.round12.protocol(True) và SHA 09d877fb08dab3e1379e7f1064d1c9a2868708b369a1faad2bd68565c00436e8. Đọc $K/r12 gồm inventory, packages, pins, jobs, submitted, collected, stage, access. Luôn đối soát intent và trạng thái từng phiên, không suy từ thời gian hoặc bản 0 của danh sách.
3. Bốn nhánh ở chủ gốc đã gửi. Đã thu joint và uncertain. Kiểm trạng thái oriented và uniform, không gửi lại. Dùng scripts.v38.round12 status từng tên. Khi API báo COMPLETE thì collect. Kiểm bốn proof, 560 ID, 8 phép đồng nhất, kiểm mặt nạ và mass. Khi lỗi xem log đã lọc, không sửa kết quả cũ. Chỉ ba cách khắc phục có bằng chứng.
4. Sau bốn proof dùng scripts.v38.share12 waves prepare, waves upload một lần, waves verify. Chỉ khi bộ riêng đã kiểm mới grant và readback cho hoangan269, doanemily, nthkhanh, hngnguynqucc. Mỗi người hai phần theo giao thức. Thu đủ phần của từng người qua round12 rồi share12 revoke và denied ngay. Đủ 8 phần mới stage prepare, stage upload một lần, stage verify. Cuối cùng round12 build, submit, collect summary, scripts.v38.audit12 và scripts.v38.report12.
5. Phản biện R6 riêng, cập nhật REPORT, EVIDENCE_MAP, DECISIONS. Chưa có ứng viên R3. Không mở Official Test và Locked Confirm. Quay lại R2 nếu không đạt.
6. Bản thảo và bàn giao qua R11. Chỉ sinh số R12 từ Git sau kiểm. Tiếp tục điều tra xác nhận độc lập, nguồn và phiếu ICME. Không nộp hoặc phát hành.

7. Screen01 đã thu, kiểm, không gửi lại. Xem SELF_REVIEW_SCREEN01 và R3_SOURCE_AUDIT. Không dùng crop hoặc điểm này làm xác nhận.

8. Screen02 đã thu và rà soát. Dừng khảo sát bộ lọc trên các crop. Không gửi lại. Chỉ sau kết luận R12 mới quyết định có mở hướng mới theo learn/v38_16_crossfit_filter.md hoặc chuẩn bị R3.

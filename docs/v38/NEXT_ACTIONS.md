# V38 · Đã kiểm R17, tiếp tục R18 và R20

1. Chỉ tác vụ chính làm toàn bộ. Không subagent, không Antigravity. Kiểm STOP, đĩa, WAKE_READS, STATE, PLAN_V38, DECISIONS, LEASE, OWNERSHIP, BLOCKED_FOR_BAO. Kiểm status và origin cả hai nhánh, cửa sổ 60 phút và API. Không tạo lịch hoặc goal thứ hai. R06–R11 đã hoàn thành, mọi quyền tạm đóng. Không lặp phiên.
2. R12 giữ kỹ thuật, không FAD. R13 hoàn tất, 19 phiên đã thu, 6 quyền đóng 403. R14 hoàn tất, chẩn đoán chưa phân định. Không đo lại bất kỳ phần nào. Đọc SELF_REVIEW_R13, SELF_REVIEW_R14, DECISIONS, LEASE. Không nâng đối chứng thành ứng viên.
3. Bài qua R17 và chẩn đoán R19, đã khai báo AI. Xem SELF_REVIEW_C_DRAFT.md. Hai lượt cross-05 và cross-06 hoàn tất. Mỗi bản có nội dung mới cần hai bản dựng riêng, kiểm nguồn và phản biện.
4. K=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v38, P=~/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python. Một điều phối dưới caffeinate -i, kiểm origin và LEASE trước gửi.
5. Chưa có ứng viên R3. Không mở cohort hoặc tái dùng MAESTRO r05, C5 hay các nhóm đã xem. Không mở Official Test hoặc Locked Confirm. Xem SELF_REVIEW_FMA_DIRECTORY trước mọi kế hoạch xác nhận mới. Không nộp bài.

6. R16 đã kiểm đủ 17 phiên và một phiên lỗi riêng. Xem influence_correction.json thay một ô minh họa M0 trong influence.json. Tất cả kết quả gộp gốc đã dùng đúng panel0.
7. R18 học xong theo d783d81, cả hai quyền đóng. Không gửi lại mạng. Không dùng điểm riêng. Xem SELF_REVIEW_R18_TRAINING.
8. R15 và R16 đều chưa đạt. Giữ cả các hệ trượt điểm trong nhóm đối chứng. Không cấp lại quyền cũ.

9. screen01–05 đã kiểm. Sổ 145 dòng qua R17, R19, screen07–10. Đã kiểm run_index --through r19 --check.
10. R17 đã thu đủ năm hệ và tám phần FAD. Đã xác minh 403 sau thu hồi cả bốn quyền. Không mở lại. Không gửi lại phần đã có biên nhận.
11. R17 đã gộp, thu, kiểm audit17, report17, eligibility và interpret17. Đọc SELF_REVIEW_R17. Không đề cử. Không đo lại.
12. Đã thu đủ năm kết xuất R18, tám phần FAD và đóng bốn quyền 403, kho 14430422 không còn cộng tác viên. Không cấp lại quyền hoặc gửi lại phần nào. Tiếp tục từ stage-intent, stage-verified, pins, jobs, submitted và collected/summary. Thu, audit18, report18, kiểm eligibility và phản biện riêng. Chỉ f100k5 được xem xét trên đủ 173 đối chứng.
13. R19 xong. Không gửi lại r1 hoặc r2. Đã cập nhật và kiểm run_index --through r19, cả hai phiên R19. Các vòng còn chạy không được coi là hoàn tất.
14. Đang ưu tiên kết quả mới và cơ chế có thể kiểm được trên nhiều nguồn. Kiểm lại phiếu ICME và lớp mẫu từ nguồn chính thức trước khi tự chấm cuối. Chưa có xác nhận R3.
15. R20 đã học xong. Cả hai quyền đóng, xem SELF_REVIEW_R20_TRAINING. Đã kiểm và tạo đủ năm gói CPU. Không build hoặc train lại. Tận dụng chỗ sau khi R18 có đủ việc và đảm bảo chỗ gộp của mỗi vòng.
16. Đã gửi time20, free20, input20 và teacher20. R20 chỉ còn mean20, không gửi trước khi thu summary R18. Tối đa bốn CPU R20 trước khi R18 gộp xong. Kiểm R18 đã đóng quyền trước khi cấp quyền embedding. Không gộp trước khi R18 có bằng chứng Git.
17. screen06 kiểm các đầu vào còn thiếu của 133 luật, chỉ trên Val. Xem SELF_REVIEW_SCREEN06_DESIGN và screen06/protocol.json. Gói đã build sau b8f942a, chưa gửi. Không build lại. Kiểm origin, $K/screen06 và LEASE trước khi gửi. Chỉ dùng CPU chủ gốc khi đủ hạn mức và không ảnh hưởng lượt gộp. Không dùng chỗ cho summary R17 hoặc R18.
18. R17 trong bài, đủ hai lần dựng và tự phản biện. Số chỉ dùng từ Git. Chưa có số R18 hoặc R20. Đã chuẩn bị các đoạn LaTeX của H, T và P trong $K/paper/next-methods-01. Mỗi vòng chỉ đưa vào khi có số gốc trong Git, kiểm nguồn và rà trích dẫn trước khi dựng.

19. screen07 r1 ERROR, r2 đã qua kiểm và phản biện SELF_REVIEW_SCREEN07. Không gửi lại. Chỉ dữ liệu dựng, không phải xác nhận.

20. Đọc SELF_REVIEW_R21_DESIGN. R21 đăng ký tại 3d841ad, kiểm control_roster --verify-cache và test_r21_contract. Đã build đủ năm gói CPU và kiểm pins, không build lại. Không gửi trước khi thu summary R18 và đủ năm biên nhận gửi kết xuất R20. Giữ chỗ gộp R20. Không cấp quyền trước bốn lần đóng quyền R20. Chỉ gộp sau kết quả R20 có Git.

21. [screen08](SELF_REVIEW_SCREEN08.md) qua hai lô và chín ca ma trận. Phiên đã thu và audit. Không gửi lại.

22. [screen09](SELF_REVIEW_SCREEN09.md) kiểm xong lỗi thuộc tính, không gửi lại. Đã thêm screen08 và 09 vào sổ. Đọc SELF_REVIEW_FMA_JOINT.md trước khi cân nhắc R3.

23. [screen10](SELF_REVIEW_SCREEN10.md) đã thu, kiểm và đóng gói ở $K/paper/cross-reviewer-01.zip và cross-reviewer-02.zip. Không gửi lại. Đã thêm vào sổ và kiểm bằng run_index --through r19 --check. Không phát hành.

24. Khi chạy report18, report20, report21, kiểm bảng điều kiện diễn giải của component_claims và đối chiếu lại các khoảng trực tiếp trong lượt R6. Không dùng các khoảng phụ để đổi quyết định. [Lịch sử EXT](SELF_REVIEW_MUSDB_HISTORY.md) đã loại 40 bản MedleyDB, không dùng lại ở R3.

25. R22 hậu kiểm R17, đọc SELF_REVIEW_R22_DESIGN. Chỉ sau khi Git xác nhận đăng ký, dùng round22 build, submit một lần, collect, audit22, tự phản biện riêng. Không thay ứng viên. Không dùng thời gian hoặc tài khoản gộp H. Khi bằng chứng R22 đã vào Git dùng run_index --through r22 và --check, giữ mọi dòng cũ.

# V38 · chẩn đoán giới hạn tại cùng PQ

1. Đọc WAKE_READS, STATE, PLAN_V38, DECISIONS, BLOCKED_FOR_BAO, LEASE, OWNERSHIP. Kiểm STOP, đĩa, Git hai nhánh trong 60 phút và API. Một heartbeat 15 phút, goal dài hạn trong cùng thread. Không gửi lại r06, r07, r08. Các phiên này và quyền đọc đã đóng.
2. R09 không có ứng viên. Đăng ký SHA 75b4622e94f1ae6d048c4bc9736687b38606c5664adc97c1b9b1a77183a2f5bc cùng bản giấy nâng tới r08. Xác minh `scripts.v38.round09.protocol(True)` trước khi đo. Kiểm pins, intent, ack, collected trong $K/r09 và API. Gói CPU duy nhất ở maitvng, không quyền tạm mới. Dùng `caffeinate -i "$P" -B -m scripts.v38.round09` lần lượt build, submit nếu chưa có, collect khi hoàn tất. Không gửi lại khi chưa xác minh.
3. Kiểm riêng tệp r09 về SHA, trọng số, drift, 4 điểm đối chiếu LP, FAD gộp, sensitivity, luật điều hướng. Phản biện riêng. Cấm mọi sử dụng PQ trong loss và mọi sử dụng oracle cho suy luận, chọn hay train. Cập nhật REPORT, DECISIONS và EVIDENCE_MAP trước hướng mới.
4. [Bản U+D+M](paper/main.pdf) còn thiếu xác nhận, đánh giá cuối và xác minh class SPS trực tiếp. Đối chiếu nguồn dữ liệu ngoài và giấy phép, không sinh trước giao thức xác nhận. Không mở hai tập khóa.
5. B=~/Documents/ChatGPT/sc203-hybrid-v36, P=$B/.git/v36-runtime/bin/python, K=$B/.git/v38. Xem REPRODUCE. Kiểm metadata các phiên V51 cùng tài khoản, không can thiệp hoặc mở kết quả.

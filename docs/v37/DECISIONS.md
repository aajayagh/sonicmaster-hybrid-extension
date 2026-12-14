# Quyết định V37
- 14/12/2026. Clone sc203-hybrid-v36 ở bao/v5-blindprompt-ext-valgen aac5149. Worktree `/Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension` đang ở codex/v5-plan cbc3f56, trùng remote. Chỉ liên kết docs/v37 cục bộ từ clone cũ để giữ đường resume. main.pushRemote qua branch.main.pushRemote = no_push.
- git fetch origin tới 4e46d77. Merge --no-ff 15dcbfc. Xung đột duy nhất scripts/extension/v5_kaggle_train_blind_route.py, lấy nguyên origin/main, xác minh git diff. Giữ nguyên scripts/v36, docs/v36, docs/v5_plan theo nhánh. Mở rộng sparse checkout có chọn lọc cho C3, post_c3b và docs.
- 4 SHA khớp file phát hành và receipt. Hai SHA khác prompt, tạm chặn hai checkpoint theo §0. Không dùng checkpoint để suy luận, train hay đọc metadata trước khi giải quyết.
- Không tìm thấy automation a20bbb3e-… trên đĩa. Các automation SC203 cũ liệt kê trên máy đều PAUSED.
- Bảo xác nhận qua chat 14/12 “Dùng SHA trong public_release.json cho cả hai checkpoint”. Gỡ chặn learned và radar, giữ bản phát hành 4e46d77. Automation V37 a5b3f9cd-51ed-4035-8bd7-e233f6488e7b.
- API maitvng, 130 kernel sau khi lọc placeholder và trùng. Hai control v2 COMPLETE. Lệnh status dùng module gốc và client của pool do SDK khởi tạo lại mất profile. B6 uniform, ctf_local và score-r2 COMPLETE. Không train trùng.
- Các phiên mới nhất sc203-v5-c3-references-r2, sc203-v36-scorer-assets-r1 và sc203-v5-c3-learned-r1 đều ERROR, 0 file. Log có NotJSONError. Phục hồi trên CPU riêng tư từ manifest Val đã đăng ký, mã Git và checkpoint phát hành 4e46d77. Không sửa hoặc gửi lại kernel cũ. Kiểm lại từng SHA khi mount.
- M2 dùng u_eff_mean trung bình các chunk ≥ 0,5 để trả về A0. Nội suy M1 chỉ trong miền Pareto. Đăng ký trước khi xem Val A1. Không mở C4 bằng phép thử chẩn đoán.
- Công cụ web tìm kiếm trả HTTP 404. Đọc trực tiếp bài báo, repo chính chủ, tài liệu và trang giấy phép qua HTTP. Tự đối chiếu T8, chưa có bàn giao từ A. Các điểm B6 và C3b lấy từ Kaggle, tính lại CI trên CPU Kaggle.

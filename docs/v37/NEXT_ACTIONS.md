1. Kiểm STOP, đĩa, remote, các biên nhận trong .git/v37 của clone. Dùng Python .git/v36-runtime/bin/python trong worktree codex/v5-plan, python -m scripts.v37.check_jobs. Một dispatcher, mỗi submit dùng caffeinate -i python -m scripts.v37.remote submit SLUG.
2. T2 kiểm ref/asset, chạy PCM16 parity A1 trước khi xuất PCM24, chấm và chọn theo protocol_A1.json. Không train lại B6. T0, T1, T7 và ghi chép T8 đã làm.
3. T3–T6 thực hiện protocol_envA0.json, protocol_diagnostics.json, confirm_protocol.json. T9 đóng cho tới bốn điều kiện. T10 theo prompt. Xem BLOCKED_FOR_BAO cho thiếu sót lịch sử.

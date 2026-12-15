# Phiên Kaggle V38

Đọc metadata để đối soát không mở dữ liệu. Chưa gửi job V38. Mỗi lượt gửi phải ghi tài khoản, tên phiên, quota API, số phiên GPU và CPU kể cả hàng đợi, SHA-256, thời gian và chi phí sau hoàn thành.

## R0 · 2026-12-15T10:32:44+07:00 đến 2026-12-15T10:37:44+07:00

[Chụp metadata của 17 tài khoản](pool_r0.csv). Đọc danh sách đang sở hữu qua API, truy vấn trạng thái và quota. Với bản kết thúc đã lưu trước 14/12, chỉ dùng lại trạng thái khi định danh, phiên bản và mốc chạy vẫn giống danh sách mới. Không phát sinh tính toán nghiên cứu hoặc cấp quyền. Không thấy phiên hoạt động trong phần đọc được. Bốn tài khoản đối soát đủ gồm maitvng, hoangan269, doanemily và nthkhanh. Phần còn lại có yêu cầu trả 404 hoặc 429, cột unknown giữ nguyên, không tính là đang trống. Các bản ghi không rõ đều trả trường phiên bản 0. Không suy diễn phiên đã hoàn tất từ trường này. Tài khoản aajayagh chỉ được đọc.

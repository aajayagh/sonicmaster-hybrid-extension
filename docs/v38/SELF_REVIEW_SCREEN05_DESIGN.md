# Thử nghiệm kỹ thuật cho phép so hệ số cố định

**Không có hệ phục hồi hay người nghe trong kiểm tra này.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen05/protocol.json) kiểm [lập luận về biên](FIXED_SLOPE_CHECK.md) bằng [mảng toán học tự dựng](../../scripts/v38/screen05_worker.py) trên CPU Kaggle. Không dùng điểm Val hay trọng số mạng. Không chọn hệ số thực và chưa có tập xác nhận.

1. Kiểm cả cỡ chia hết và không chia hết cho 20, dùng chung quy tắc tạo trọng số của bộ chấm đã khóa. Mỗi nhóm có bảy dòng. Đối chiếu bất đẳng thức đối ngẫu với từng cặp có miền ở điểm chính, từng lần lấy lại mẫu và phép bỏ nguồn. Có ca một mốc khác trở thành tối ưu nhưng hệ số cố định vẫn cho kết luận đúng.
2. Cần chưa phân định ở ca âm, ca ngoài miền và ca suy biến. Kiểm riêng hai trường hợp nằm tại đầu mút, không gán một hệ số bằng phép chia không xác định. Sáu thay đổi trái phép về danh mục, hạt giống, thứ tự cột, nguồn, hồ sơ trước hoặc trọng số đều phải bị từ chối.
3. Cả hai nhánh tham chiếu và cần kiểm đều dùng cùng bộ sinh trọng số. Thử nghiệm không phát hiện mọi lỗi chung và không chứng minh độ phủ hữu hạn mẫu. Tính đúng trên các trường hợp này không thay đổi bất kỳ ngưỡng hoặc quyết định R2, R3 nào.

Kiểm [gói không gắn dữ liệu](../../scripts/v38/screen05_inputs.py), [lệnh điều phối](../../scripts/v38/screen05_dispatch.py) và [đối chiếu sau thu](../../scripts/v38/screen05_audit.py). Không cấp quyền, không tải tệp ngoài khi chạy.

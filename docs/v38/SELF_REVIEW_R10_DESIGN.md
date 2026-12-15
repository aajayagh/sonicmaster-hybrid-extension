# R10 · Phản biện thiết kế trước đo

M3 trước đây ước lượng lỗi trung bình trên crop và hụt khi so ở cùng tỷ lệ giữ. Dùng phân vị trên hai xác suất và một giá trị utility có động cơ giảm đuôi rủi ro, nhưng rủi ro MR-STFT không phải PQ. Không dùng PQ, nhãn suy hao hay lựa chọn oracle để khắc phục lệch mục tiêu.

Kiểm 420 nguồn train và 80 nguồn Val không giao. Xác suất dùng để học tầng sau phải ngoài fold ở cấp bản thu. Đầu vào Val do M3 đã đóng cung cấp, không fit theo phân phối Val. Phải giữ mốc dùng lỗi trung bình, chỉ xác suất R1, bỏ điều kiện utility, bỏ hiệu chỉnh và cả quy tắc M3 có trước. Tất cả phép so ở cùng PQ. Không dùng chỉ số trên train làm bằng chứng hiệu quả.

Vẫn chỉ một Val đã chạm nhiều lần. Chỉ chuyển sang chuẩn bị đăng ký xác nhận nếu qua cả cổng và so khớp đã khóa, sau phản biện riêng. Khi trượt, dừng hướng xếp tầng trên ba đại lượng này. Không điều chỉnh theo clip riêng hay bổ sung phân vị sau khi xem kết quả.

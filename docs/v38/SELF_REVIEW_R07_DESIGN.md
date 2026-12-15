# Phản biện thiết kế trước R07

Chưa có kết quả. Câu hỏi khó nhất là liệu SSIM với bản nhiễu có đơn giản ưu ái đầu ra gần input hay không. D có thiên lệch về giữ nguyên cả lỗi. Vì thế phải giữ A0 gốc, M0, toàn bộ r06, cổng utility dày hơn, biến thể chỉ D và bỏ κ trong tập đối chứng. Không tuyên bố điểm nghe hay tính bất biến với prompt. Mọi clip đều được chấm.

Miền chung có thể nhỏ khi điểm PQ quá tốt hoặc quá kém. Cả hai đều không đủ cho tuyên bố tại cùng PQ nếu không có giao. Không vứt điểm cực trị, không biến một kết quả dương trước điều chỉnh thành quyết định. Không chỉ báo seed tốt nhất. Không sinh tập xác nhận trước khi đóng quy tắc mới.

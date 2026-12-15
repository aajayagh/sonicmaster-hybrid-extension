# Chuyển biến động âm lượng từ teacher theo từng dải

Câu hỏi đặt ra sau R10 là có nên điều chỉnh mức năng lượng cục bộ của bản hybrid trước khi quyết định giữ hay trả về A0. Teacher có thể làm mất chi tiết. Mục tiêu thử nghiệm là giới hạn ảnh hưởng của nó vào các vùng có mức tương đối thấp hơn bản hybrid.

- [Steinmetz, Bryan và Reiss, 2022, §3.1 và §3.3](https://arxiv.org/abs/2207.08759) xét phong cách hiệu ứng bằng EQ và máy nén có thể vi phân. Không coi việc khớp âm sắc hay cường độ động với bản tham chiếu là mới.
- [Koo và cộng sự, 2023, §2.2 và §3.4](https://arxiv.org/abs/2211.02247) phân biệt nội dung với hiệu ứng phối. Các phép kiểm nghe của nghiên cứu đó không thể thay đánh giá cho SC203. Ở đây S là phiên bản từ cùng đoạn với X. Cả hai có thể sai.
- [Steinmetz và cộng sự, 2021, §2.1–2.3](https://arxiv.org/abs/2010.10291) mô hình hóa xử lý nhiều kênh, có mục tiêu stereo riêng. Trong thử nghiệm này, dùng cùng hệ số dương cho cả hai kênh trong từng ô để giữ tỷ lệ phức tại bước biến đổi, kiểm lại kết quả sau nghịch biến đổi, khớp RMS và lượng tử hóa.
- [Phép chấm gốc trong kho, hàm evaluate_sample và spectral_flatness, kiểm năm 2026](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py) dùng độ phẳng phổ cho nhóm clip. Đây không phải bộ đếm đỉnh bão hòa. Chỉ hạ peak không phải cơ sở kết luận sẽ đạt tiêu chí.

Giả thuyết một chiều có đối chứng đối xứng cùng biên độ, đối chứng chung mọi dải, mốc tĩnh EnvA0 và cùng ngưỡng utility. Cần tách thay đổi diễn ra trước khớp RMS khỏi mức cuối. Điều chỉnh nhỏ trước chuẩn hóa có thể vẫn làm tăng mức ở một số vùng của file xuất. Tất cả mẫu, gồm trường hợp bất lợi, đi vào điểm tổng hợp.

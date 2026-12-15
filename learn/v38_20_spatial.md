# Trung bình các dự đoán có thể làm mất phần nào của tín hiệu?

[R15](../docs/v38/SELF_REVIEW_R15.md) cho thấy tỷ số sai số stereo lớn ở các cặp có đổi kênh, trong khi chỉ đổi dấu không có hiện tượng tương tự. Dấu của sai lệch độ rộng chưa biết. [Mã tạo dự đoán](../scripts/v38/views15.py) thao tác trên chiều 1 của tensor có dạng (1, 2, N), hoàn nguyên cùng phép trước khi lưu. Có kiểm tính nghịch đảo và thứ tự hai phép. [Bộ giải mã](../scripts/extension/v5_core.py) cho phép lọc chéo và phần dư trên hai kênh tổng và hiệu. Chưa đủ căn cứ để quy lỗi cho một lớp cụ thể.

## Những gì đã có

- [Steinmetz và cộng sự, 2020, §2.3](https://arxiv.org/abs/2010.10291v1) dùng phổ biên độ của tổng và hiệu để đánh giá phối nhạc mà không ép hướng trái hoặc phải. [Mã auraloss, SumAndDifferenceSTFTLoss](https://github.com/csteinmetz1/auraloss/blob/0853e9e732cd32a7b23f11ef4f0d2975d259e653/auraloss/freq.py#L559-L627) cho hai hạng trọng số riêng. Trong phục hồi, hướng gốc lại có ý nghĩa.
- [Koo và cộng sự, 2023, §2.3](https://arxiv.org/abs/2211.02247v3) dùng đồng thời dạng trái phải và tổng hiệu trong huấn luyện chuyển phong cách. [Evans và cộng sự, 2024, §4.1](https://arxiv.org/abs/2407.14358v2) bổ sung mất mát trái phải để giảm mơ hồ về vị trí. Cả hai đều khác bài toán kết hợp các đầu ra của một mạng đóng băng.
- [Duong, Vincent và Gribonval, 2010](https://doi.org/10.1109/TASL.2010.2050716) nghiên cứu mô hình hiệp phương sai không gian trong tách nguồn. [Torchaudio 2.8, năm 2025, functional.psd](https://docs.pytorch.org/audio/2.8.0/generated/torchaudio.functional.psd.html) mô tả ma trận mật độ phổ chéo phức theo tần số. Khoảng cách mô tả bên dưới do nghiên cứu này quy định. Chưa có hiệu chuẩn với thính giả.

## Kiểm được bằng tín hiệu chưa qua khâu chấm

Gọi P là trung bình hai dự đoán gốc và đảo dấu, Q là trung bình hai dự đoán đã đổi kênh. Tất cả đã hoàn nguyên. Với hai vectơ thành phần tương ứng a và b, phần năng lượng giảm khi chuyển từ trung bình năng lượng sang năng lượng của trung bình là một phần tư bình phương chuẩn của a trừ b. Chia cho trung bình năng lượng cho chỉ số trong [0, 1], quy ước bằng 0 nếu cả hai cùng im lặng. Nếu a và b gần đối dấu, năng lượng trung bình dạng sóng có thể thấp dù hai dự đoán đều có mức cao. Cần đo riêng kênh tổng, kênh hiệu, hiệu ghép cặp giữa hai mức mất, sai lệch tỷ số RMS có dấu so với bản sạch và độ nhạy bỏ từng bản thu.

Bộ chấm [SonicMaster](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py#L98-L110) dùng RMS hiệu chia cho RMS tổng. Đổi trái phải làm đảo dấu kênh hiệu nhưng giữ nguyên tỷ số này. [Mel-SSIM](../scripts/extension/v4_runtime.py) còn bỏ hẳn kênh hiệu. Để kiểm thêm, tính tổng tích ngoài phức của hai kênh theo từng dải rồi chia cho vết. Tính khoảng cách Frobenius tới bản sạch với trọng số theo năng lượng sạch. Đổi hướng sẽ làm đổi ma trận khi hai kênh không đối xứng. Khoảng cách này có thể bỏ qua biến động nhanh hoặc sai khác triệt tiêu khi gộp. Chỉ dùng mô tả.

## Phép can thiệp đề xuất

Giữ nguyên P cho kênh hiệu khi lấy cả bốn dự đoán cho kênh tổng. Đối chứng nghịch đảo giữ kênh tổng của P và lấy kênh hiệu từ trung bình bốn dự đoán. Hai đầu còn lại đã có ở R15. Thử thêm một cách gộp cho riêng kênh tổng, dùng căn trung bình bình phương biên độ STFT của P và Q với pha của tổng. Giao thức phải có cùng cách gộp này cho đối chứng không thay kênh hiệu, thêm đối chứng lấy hiệu trực tiếp từ teacher đã căn chỉnh. Giữ nguyên mọi hệ lịch sử dù vi phạm stereo. Không chỉnh trọng số, không dùng nhãn hoặc tỷ số của bộ chấm để điều khiển âm thanh.

Thử nghiệm cần năm phép kết xuất CPU mới. Lấy lại dự đoán thô theo SHA trên tài khoản gốc. Không chạy lại lõi, không mở quyền với dạng sóng, không chấm lại hệ cũ. Nếu cả hai ứng viên không qua ngưỡng và biên cùng PQ, đóng hướng này. Nếu sửa được stereo nhưng thiếu lợi thế ở cùng PQ, không gọi đó là ứng viên đủ điều kiện.

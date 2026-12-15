# Sự giống với đầu vào có thể đánh lừa

- [Wang và cộng sự, 2004, mục III](https://www.cns.nyu.edu/pub/lcv/wang03-reprint.pdf) xây dựng SSIM cho cấu trúc ảnh. Dùng với log-Mel là quy ước đánh giá của dự án. Bản nhạc bị lỗi không phải clean.
- [librosa 0.11.0, melspectrogram, tham số và định nghĩa, truy cập 2026](https://librosa.org/doc/0.11.0/generated/librosa.feature.melspectrogram.html) phân biệt công suất và biên độ. Tần số lấy mẫu, FFT và hop thay đổi phép so.
- [scikit-image, structural_similarity, Notes và Parameters, truy cập 2026](https://scikit-image.org/docs/stable/api/skimage.metrics.html#skimage.metrics.structural_similarity) yêu cầu giữ đúng data_range cho số thực. Dùng đúng phép chuẩn hóa cũ trong eval_dev.py và data_range=1.
- [Blau và Michaeli, 2018](https://arxiv.org/abs/1711.06077) là lý do không quy cải thiện trên thước đo cấu trúc thành cải thiện chất lượng nghe.

R07 có thể thất bại khi bảo toàn lỗi cùng với chi tiết gốc. Phải thử D riêng, chỉ utility, kết hợp cả hai và khả năng không cần hiệu chỉnh phổ. Không dùng clean trong quyết định.

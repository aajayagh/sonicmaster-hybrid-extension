# Phục hồi bản phối và tách nguồn

SonicMaster giải quyết nhiều suy hao theo yêu cầu trên bản phối. Không lấy điểm khôi phục stem hay nén MP3 làm bằng chứng thắng cùng benchmark.

- [Melechovsky và cộng sự, 2025, sửa 2026, §3.1 và Bảng 1–3, 6](https://arxiv.org/abs/2508.03448) dùng dữ liệu Jamendo, nhiều biến thể chung một nguồn và tín hiệu điều kiện bằng lời. Cần nhóm các biến thể theo bài khi lấy mẫu.
- [Mã phát hành, mục Dataset và quy trình, 2025](https://github.com/AMAAI-Lab/SonicMaster/tree/ab32b2d456e461b6bbc188d666caf2eabefa2f31) và [thẻ dữ liệu, trường meta, 2025](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset) cho biết prompt, source_id và nhãn đi cùng tệp. Hai tài liệu thuộc cùng dự án, không tính là hai kiểm chứng độc lập.
- [Ni và cộng sự, Interspeech 2026, tóm tắt và bài gốc](https://www.isca-archive.org/interspeech_2026/ni26b_interspeech.html) kết hợp sinh và hồi quy cho khôi phục nguồn. Đích của họ là thành phần trong hỗn hợp, không phải đầu ra stereo của SC203.
- [Zhu và cộng sự, 2026, abstract](https://arxiv.org/abs/2610.15464) mô tả chuỗi thiết bị phát, phòng và máy ghi trong CCF-AATC. Đây là miền lỗi ghép khác pipeline tổng hợp SonicMaster.

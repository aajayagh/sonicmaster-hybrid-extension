# V5 B trên 280 đoạn Dev

Sáu cấu hình chạy độc lập trên cùng đầu ra [V5 B gốc](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/10f165adc8fb9a5f92091efa1c71b83d2d7027d1/docs/v5_b). Mỗi cấu hình có 40 bài, mỗi bài có bảy đoạn suy hao. Mỗi đoạn stereo dài 1.320.960 khung ở 44.100 Hz. Giữ bước căn chỉnh, xử lý bao biên và giới hạn biên độ bên trong V5 B. Sau khi ghép, không căn chỉnh, chuẩn hóa hay giới hạn biên độ thêm. Chỉ dùng tham chiếu sạch khi chấm điểm.

| Mã sau tiền tố `v5_b_` | Phép xử lý |
|---|---|
| `eq32_db25`, `eq32_db50`, `eq32` | Nhân mức chỉnh dB trên 32 dải với 0,25, 0,50 và 1,00 trước khi đổi sang hệ số biên độ. |
| `eq_m2_half` | Lấy một nửa thay đổi từ trung bình hai đầu ra EQ32 và EQ_TF32, rồi áp dụng bảy điều khiển M2 ở nửa mức dự đoán trên tín hiệu vừa trộn. |
| `d032_c_noeq_reflect`, `d032_b_noeq_reflect` | Áp dụng riêng từng bộ trọng số C hoặc B theo [quy trình D032](../d032/README.md). Dùng V5 B cho cả hai đầu vào, bỏ EQ/M2 và phản chiếu ngoài lưới 30 giây. |

## Dữ liệu và đối chiếu

- [original.csv](original.csv) có 280 kết quả V5 B gốc. [combinations.csv](combinations.csv) có 1.680 kết quả ghép. Khóa của mỗi dòng là `sample_id` và `method`. Cột `pcm_sha256` lưu mã kiểm tra đầu ra float32. Các lượt chạy lại đã khớp 3.360 mã PCM của 1.680 tín hiệu ở hai định dạng float32 và PCM24.
- [means.csv](means.csv) gồm chín hệ. Hai mốc V3 và V4 lấy từ [dữ liệu đã công bố](../four/paired.csv). Mel-SSIM càng cao càng tốt. Mel-KL lấy bản sạch trước rồi nhân 1.000. Mel-KL và sai số RMS tuyệt đối (dB) càng thấp càng tốt. Cột `peak_clips` đếm đoạn có mẫu vượt ±1, còn `above_full_scale` đếm mẫu vượt ngưỡng trong một đoạn. Vượt ngưỡng ở float chưa chứng minh tín hiệu đã bị cắt.
- [paired.csv](paired.csv) lấy bản ghép trừ V5 B gốc trước khi làm tròn. Khoảng 95% lấy hai phân vị 2,5% và 97,5% qua 10.000 lần lấy mẫu lại 40 bài có hoàn lại, giữ chung bảy đoạn và hai vế so sánh, dùng NumPy `default_rng(203)` với mã bài xếp theo chuỗi. Các khoảng chưa hiệu chỉnh cho nhiều phép so sánh.
- [pcm24_ssim.csv](pcm24_ssim.csv) chỉ chứa điểm Mel-SSIM của V5 B và V5 B + D032 B sau khi ghi và đọc lại FLAC PCM24 trong bộ nhớ. Dữ liệu này dùng để kiểm tra ảnh hưởng của định dạng xuất. Mọi điểm chính trong bảng báo cáo dùng float32.

Ghép nối theo thứ tự [9.240 dòng](../four/paired.csv), [560 dòng WRP](../wrp/scores.csv), [1.680 dòng D032 cũ](../d032/eq_repeat.csv), [1.680 dòng D032 mới](../d032/noeq_reflect.csv), 280 dòng V5 B và 1.680 dòng ghép. Giữ một dòng tiêu đề duy nhất. Bảng đủ 15.120 dòng thuộc 54 điều kiện có SHA-256 `1afd7a53ba97f8bca9b386abcce0006a59db024da465b14bec4227c6762c7523` khi dùng CRLF và kết thúc bằng CRLF.

## Phạm vi kết luận

D032 B cho Mel-SSIM cao nhất và Mel-KL thấp nhất trong sáu bản ghép. Khoảng 95% cho cả ba chỉ số của D032 B và C so với V5 B gốc đều chứa 0. Chưa đủ bằng chứng để thay V5 B gốc. Không có PQ hoặc FAD cho sáu bản ghép này. Trong [bảy hệ Final Test](../final_test/Four-Metrics.csv), chỉ có V5 B gốc thuộc dòng V5. Cả hai hệ D032 ở đó dùng V4.

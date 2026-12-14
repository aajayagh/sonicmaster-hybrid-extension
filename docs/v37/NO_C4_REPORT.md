# Không chạy C4 · V37

**Ứng viên nghiên cứu M0-PCM24 không qua điều kiện thứ nhất của T9.** Trên Val phát triển, cả clip lẫn bright đều vượt 0,05. Giữ nguyên 80 nguồn, 560 clip và tất cả ngưỡng. Không tạo khóa, không mở Official Test hoặc Locked Confirm.

| Kiểm tra | Ước lượng V5 | Hiệu với A0 hoặc guard [CI95] | Kết luận |
|---|---:|---|---|
| PQ | 7,60109 | −0,04576 [−0,08143, −0,01634] | Đạt biên −0,05 theo điểm. CI còn chứa mức giảm lớn hơn 0,05. |
| SSIM | 0,78908 | +0,19097 [0,17747, 0,20438] | Đạt mức tăng 0,12 |
| KL×1000 | 0,75479 | −0,08889 [−0,11585, −0,06218] | Đạt mức tối đa 1,05 lần A0 |
| Clip, 63 nguồn / 96 clip | +0,08409 | [−0,04607, 0,09920] | Trượt |
| Bright, 28 nguồn / 30 clip | +0,06282 | [−0,01358, 0,18331] | Trượt |

Nguồn số liệu là [kết quả A1](../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) và [bảng guard](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv). CI ghép cặp theo nguồn, 10.000 lượt, seed 42. Luật dùng ước lượng điểm. Khả năng CI chứa 0 không thay đổi quyết định.

## Độ nhạy với từng nguồn

Khi bỏ riêng 1458848, clip về −0,03189. Đây là một lần đảo kết luận trong 63 nguồn. Khi bỏ 1466090, 1806770 hoặc 751372 riêng rẽ, bright lần lượt về +0,02410, +0,04967 và +0,04805. Tỷ số theo median lần lượt là −0,00183 cho clip và +0,01183 cho bright. Các phép bỏ nguồn chỉ dùng để giải thích độ nhạy. Mọi nguồn vẫn có mặt trong điểm chính.

## Lựa chọn và bước tiếp theo

[EnvA0](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) đưa bright về dưới ngưỡng, song clip còn +0,08203 ở κ=0,5 và +0,07988 ở κ=1. Cả hai điểm PQ nằm ngoài miền nội suy M1. M2 đạt clip nhưng trượt bright và làm tăng loss trung bình. Giữ κ=0 theo quy tắc dự phòng. Không kết hợp hoặc chỉnh lại tham số theo Val.

Tiếp tục đánh giá đúng [ứng viên](CONFIG_CANDIDATE.md) qua các phép thử độ ổn định và xác nhận độc lập đã đăng ký. Điều kiện Val đã trượt nên một kết quả tốt ở tập độc lập cũng không tự mở C4. Chưa chạy parity C4 hoặc dry run. Nếu nhóm muốn nghiên cứu tiếp, đăng ký một vòng phát triển mới trước khi thử giải pháp cho đoạn gần im lặng và độ sáng phổ. Không điều chỉnh theo điểm tập độc lập hoặc loại nguồn gây ảnh hưởng mạnh.

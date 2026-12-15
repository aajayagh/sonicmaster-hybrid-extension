# Không chạy C4 · V37

**Không chạy C4. M0-PCM24 trượt hai điều kiện đầu của T9.** Trên Val phát triển, clip và bright vượt ngưỡng. Trên tập xác nhận độc lập, PQ thấp hơn biên cho phép và punch vượt ngưỡng. [Bằng chứng quyết định](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) ghi đúng một lần xác nhận, không có cấu hình triển khai. Không tạo tệp khóa. Official Test 7.000 và Locked Confirm 1.960 vẫn đóng.

## Điều kiện 1 · Val phát triển, 80 nguồn và 560 clip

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

## Điều kiện 2 · MAESTRO độc lập, 60 nguồn và 420 clip

| Phép kiểm | M0 | Hiệu với A0 hoặc guard [CI95] | Kết luận |
|---|---:|---|---|
| PQ | 7,33562 | −0,19290 [−0,23107, −0,15984] | Trượt biên −0,05 |
| SSIM | 0,86605 | +0,12864 [+0,12002, +0,13781] | Đạt mức tăng 0,12 và cận dưới CI dương |
| KL×1000 | 0,99614 | −0,05126 [−0,10762, +0,01650] | Đạt theo tỷ số tối đa 1,05 |
| Punch, 24 nguồn / 27 clip | +0,19929 | [+0,09183, +0,33930] | Trượt ngưỡng +0,05 |

[Hệ và nhóm](../../artifacts/10_extension/v5/post_c3b/r05/independent_systems.csv) · [Hiệu và CI95](../../artifacts/10_extension/v5/post_c3b/r05/independent_contrasts.csv) · [Guard và độ nhạy](../../artifacts/10_extension/v5/post_c3b/r05/independent_guards.csv). Hiệu PQ với A0 có cả khoảng nằm dưới −0,05. Cận trên cũng dưới biên ở cả nhóm có và không có reverb. M0 giảm FAD so A0 0,12018 theo điểm. FAD không thay thế điều kiện PQ.

Bỏ từng nguồn một, punch vẫn trong khoảng +0,16734 đến +0,21599, tỷ số theo median +0,10110. Mic đạt theo điểm +0,04815 nhưng 8/30 lần bỏ nguồn đổi kết luận. Clip và bright đạt ở tập này. Vocal không có quan sát. Đã giữ nguyên toàn bộ nguồn. Chỉ có nhạc piano, dùng đáp ứng phòng Detmold và có khác biệt phân bố so với Val. [Chi tiết](REPORT_V37.md).

## Điều kiện 3 và 4

Chưa chạy kiểm tra tương đương notebook C4 trên tập độc lập hoặc dry run 0 clip chính thức. Hai bước này không thể khắc phục hai điều kiện đầu đã trượt.

## Lựa chọn và bước tiếp theo

[EnvA0](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) đưa bright về dưới ngưỡng, song clip còn +0,08203 ở κ=0,5 và +0,07988 ở κ=1. Cả hai điểm PQ nằm ngoài miền nội suy M1. M2 đạt clip nhưng trượt bright và làm tăng loss trung bình. Giữ κ=0 theo quy tắc dự phòng. Không kết hợp hoặc chỉnh lại tham số theo Val.

Cả [ba seed](../../artifacts/10_extension/v5/post_c3b/r05/seeds_guards.csv) đều trượt clip và bright trên Val. Bỏ riêng 1458848 đổi kết luận về clip ở cả ba lượt. Bỏ riêng từng nguồn ở MAESTRO không làm punch đạt ngưỡng. Không loại bất kỳ nguồn nào. Giữ [cấu hình nghiên cứu](CONFIG_CANDIDATE.md) cố định cho C5 và bài dài. Không chọn lại seed, thay ngưỡng hoặc loại nguồn. Nếu nhóm mở vòng phát triển mới, cần đăng ký trước giả thuyết và tiêu chí trên dữ liệu phát triển, đồng thời dành tập xác nhận mới. Không dùng điểm MAESTRO đã xem để tinh chỉnh hoặc chạy lại phép xác nhận này.

# R35 · Phản biện kết quả học tỷ lệ công suất mid/side

**Không đề cử share35.** Dự báo giảm sai số cân bằng theo tiêu chí mô tả. Hai thuộc tính vẫn vượt ngưỡng và cận dưới ở cùng PQ âm. Không đổi hệ số phạt, không thay ứng viên bằng đối chứng và không bỏ bản.

[Thiết kế](SELF_REVIEW_R35_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r35/protocol.json) · [Kiểm phép học](SELF_REVIEW_R35_FIT.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r35/receipts.json) · [Điểm gốc](../../artifacts/10_extension/v5/post_c3b/r35/result.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r35/review_tables.md)

## Đích học có dự báo đúng điều cần sửa?

Sau xuất PCM24, hiệu sai số cân bằng của share35 trừ linear35 là −0,010992 dB [−0,013761, −0,008873]. Đúng tiêu chí cận trên âm. Sai số độ rộng cũng giảm 0,001031 [0,000664, 0,001561] so với linear35. Tuy nhiên khi so với free29 trước phân bổ, sai số cân bằng giảm 0,055342 dB [0,031853, 0,080218] còn sai số độ rộng tăng 0,004404 [0,002308, 0,006996]. Điểm so với hệ trước phân bổ cho thấy cái giá của cả phép xử lý. Phép so với hồi quy tuyến tính chỉ đánh giá đóng góp thêm của các tích chéo, đồng thời thay số hệ số. Không suy ra cải thiện stereo.

Cả hai hồi quy học trên cùng 420 bản, bảy cặp mỗi bản. Teacher có prompt. Các khung lân cận không độc lập. 17.487.164 trong 92.503.040 lệnh của share35 **vượt** giới hạn trước bước chặn theo [mã dựng](../../scripts/v38/render35.py). Sai lệch công suất cực đại trong phép phân bổ ở ô biến đổi dưới 1,70 × 10⁻¹⁵. Phép tổng hợp, đặt mức và chặn đỉnh có thể làm thay đổi công suất. Có 942.340 mẫu vượt biên trước xuất, khác với số đoạn mang nhãn clip.

## Vì sao so trực tiếp với linear35 chưa đủ?

So với linear35, SSIM tăng 0,000038 [0,000014, 0,000056] nhưng PQ giảm 0,000419 [0,000100, 0,000728]. Đã đối chiếu hai tọa độ từ từng cặp đối chứng trong kết quả. Chênh PQ bằng 0, sai khác giữa hiệu SSIM dựng lại và trường đã lưu dưới 10⁻⁹.

| Tập so | Cặp tại điểm | ΔSSIM tại cùng PQ | KTC95 |
|---|---|---:|---:|
| 208 hệ trước R35 | median23, energy34 | +0,000407 | [−0,000292, +0,001188] |
| Thêm mean35, linear35 | median23, linear35 | −0,000033 | [−0,000292, +0,000027] |

Trọng số linear35 bằng 0,97673518. Hai danh sách đều hỗ trợ 10.000 lượt. Biên đối chứng tăng trên 10⁻⁹ ở 8.958 lượt, 7.314 lượt đổi từ dương sang âm ngoài vùng ±10⁻⁹ và một lượt sát 0. Ở đây thay đổi do chất lượng đối chứng trên miền chung. Cận quyết định đã âm ngay từ danh sách cũ. So riêng với M1 có cận +0,014987 và 9.816 lượt ghép được, không thỏa yêu cầu so đầy đủ. Hỗn hợp là phép so ở trung bình, không chứng minh từng đoạn ghép được hay bản thân hỗn hợp qua mọi ngưỡng.

## Kết luận có phụ thuộc vào một nguồn?

80 bản, 560 đoạn Val. Xem [thay đổi cờ](../../artifacts/10_extension/v5/post_c3b/r35/guard_changes.json) và [80 lần bỏ bản](../../artifacts/10_extension/v5/post_c3b/r35/omissions.csv).

- Clip +0,160777 [−0,038026, +0,185005] trên 96 đoạn từ 63 bản. Chỉ khi bỏ 1458848 thì tỷ số giảm qua ngưỡng, còn −0,024878. Sai số độ phẳng của 1458848_deg7 là 0,00501524 ở đầu vào, 0,00046733 ở A0 và 0,00141438 ở share35. Độ lớn tuyệt đối không cho biết hướng sai.
- Stereo +0,095228 [+0,064720, +0,118853] trên 81 đoạn từ 47 bản. Mọi lần bỏ bản đều trượt ngưỡng 0,05, kể cả khi bỏ 1458848. Hiệu SSIM đã ghép từ −0,0000461 đến −0,0000229 qua các lần bỏ bản. Vì vậy không thể giải thích cả kết quả bằng một đoạn clip. Giữ tất cả nguồn.

## Các số còn dễ bị diễn giải quá mức

Đối chiếu 19 phép so ghép và 15 thuộc tính. Seed 42, 10.000 lượt ghép theo bản. So với A0, ΔPQ −0,032609 [−0,066200, −0,002911], ΔSSIM +0,203893 [+0,190789, +0,216905], ΔKL × 1.000 −0,124411 [−0,161755, −0,084141]. PQ đạt ở điểm nhưng khoảng BCa còn chứa mức giảm lớn hơn 0,05. Riêng nhóm có vang gồm 214 đoạn từ 79 bản có ΔPQ −0,110381 [−0,150211, −0,075509], chỉ mô tả. So với M0, ΔPQ +0,013154 và ΔSSIM +0,012927.

FAD gộp so với A0 giảm 0,054738. Khoảng phân vị hiệu ghép [−0,075396, −0,053133] khác khoảng t của jackknife 20 nhóm [−0,052181, −0,027203] quanh tâm hiệu chỉnh −0,039692. Không dùng FAD chọn hệ. Sai lệch PQ và SSIM của điểm mốc bằng 0. Đăng ký cfd2162, năm phiên CPU riêng tư dùng tổng cộng 21.896,090274 giây theo đồng hồ chương trình, dưới giới hạn 24 giờ, không dùng GPU.

Các khoảng trên chỉ mô tả dữ liệu phát triển đã dùng nhiều lần. Chưa có đối chiếu trên nguồn mới, kiểm người nghe hay bằng chứng nhân quả về ý đồ phối. Dưới góc độ phản biện ICME, kết quả hữu ích để phân biệt sai số đích học với lỗi thuộc tính và hiệu ứng thay đối chứng. Chưa đủ cho tuyên bố phục hồi tốt hơn.

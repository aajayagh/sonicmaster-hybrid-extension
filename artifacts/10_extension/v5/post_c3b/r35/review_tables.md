# R35 · Dự đoán tỷ lệ công suất mid/side

Không có đề cử. share35 trượt clip, stereo, adjusted_lower.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Bỏ từng bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép theo bản, seed 42. Tất cả nguồn có mặt ở điểm chính. Chỉ share35 được xét.

## Điểm phát triển

| Hệ | PQ | SSIM | KL × 1.000 | FAD | Trạng thái |
|---|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| b100k5 | 7,623453 | 0,792348 | 0,710782 | 0,074879 | đạt |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | clip |
| free29 | 7,614956 | 0,800952 | 0,719879 | 0,077458 | clip |
| mean35 | 7,611149 | 0,801515 | 0,720715 | 0,078508 | clip, stereo |
| linear35 | 7,614662 | 0,801968 | 0,719652 | 0,077984 | clip, stereo |
| share35 | 7,614243 | 0,802006 | 0,719271 | 0,078020 | clip, stereo |

## So tại cùng PQ

Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.

| Nhóm | Hệ | ΔSSIM | KTC95 | Số lượt có hỗ trợ | Cận |
|---|---:|---:|---:|---:|---:|
| M1 | mean35 | 0,024519 | [0,014412 … 0,093881] | 9698 | -2,000000 |
| M1 | linear35 | 0,029191 | [0,017447 … 0,118208] | 9821 | 0,015187 |
| M1 | share35 | 0,028726 | [0,017135 … 0,115541] | 9816 | 0,014987 |
| 208 hệ cũ | mean35 | -0,000684 | [-0,001389 … -0,000066] | 10000 | -0,001389 |
| 208 hệ cũ | linear35 | 0,000451 | [-0,000245 … 0,001345] | 10000 | -0,000245 |
| 208 hệ cũ | share35 | 0,000407 | [-0,000292 … 0,001188] | 10000 | -0,000292 |
| 210 đối chứng | share35 | -0,000033 | [-0,000292 … 0,000027] | 10000 | -0,000292 |

## Từng thuộc tính

| Thuộc tính | Đoạn | Bản | Tỷ số | KTC95 | Đổi phía khi bỏ bản | Lượt không xác định |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,017988 | [-0,020090 … 0,051491] | 0 | 0 |
| boom | 12 | 12 | 0,014106 | [-0,008819 … 0,042551] | 0 | 0 |
| bright | 30 | 28 | 0,011994 | [-0,060460 … 0,078364] | 0 | 0 |
| clarity | 26 | 25 | -0,075637 | [-0,110996 … -0,029442] | 0 | 0 |
| clip | 96 | 63 | 0,160777 | [-0,038026 … 0,185005] | 1 | 0 |
| comp | 89 | 58 | -0,040345 | [-0,067724 … -0,015072] | 0 | 0 |
| dark | 29 | 21 | -0,006049 | [-0,021444 … 0,008254] | 0 | 0 |
| mic | 43 | 36 | 0,002026 | [-0,011534 … 0,034127] | 0 | 0 |
| mud | 28 | 22 | 0,003845 | [-0,008041 … 0,016947] | 0 | 0 |
| punch | 40 | 36 | -0,194330 | [-0,389406 … -0,037885] | 0 | 0 |
| stereo | 81 | 47 | 0,095228 | [0,064720 … 0,118853] | 0 | 0 |
| vocal | 39 | 30 | -0,023692 | [-0,059694 … 0,012922] | 0 | 0 |
| volume | 25 | 24 | -0,002568 | [-0,006675 … 0,001314] | 0 | 0 |
| warm | 35 | 30 | -0,006422 | [-0,018311 … 0,006595] | 0 | 0 |
| xband | 66 | 49 | 0,006179 | [-0,007434 … 0,022978] | 0 | 0 |

## Phép so ghép

FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.

| Hiệu | Chỉ số | Điểm | Phân vị FAD | Tâm jackknife | KTC95 | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| mean35 − A0 | pq | -0,035703 | — | — | [-0,069443 … -0,005929] | paired source BCa |
| mean35 − A0 | ssim | 0,203401 | — | — | [0,190332 … 0,216392] | paired source BCa |
| mean35 − A0 | kl1000 | -0,122967 | — | — | [-0,161239 … -0,082158] | paired source BCa |
| mean35 − A0 | fad_clap | -0,054249 | [-0,074862 … -0,052833] | -0,039136 | [-0,051522 … -0,026749] | paired delete-group jackknife t |
| mean35 − M0 | pq | 0,010060 | — | — | [0,000303 … 0,019827] | paired source BCa |
| mean35 − M0 | ssim | 0,012436 | — | — | [0,011198 … 0,013679] | paired source BCa |
| mean35 − M0 | kl1000 | -0,034073 | — | — | [-0,062822 … -0,006732] | paired source BCa |
| mean35 − M0 | fad_clap | -0,000359 | [-0,002767 … 0,001764] | — | [-0,002146 … 0,002835] | paired source BCa |
| mean35 − b100k5 | pq | -0,012304 | — | — | [-0,020312 … -0,005589] | paired source BCa |
| mean35 − b100k5 | ssim | 0,009167 | — | — | [0,008064 … 0,010237] | paired source BCa |
| mean35 − b100k5 | kl1000 | 0,009933 | — | — | [-0,010880 … 0,033668] | paired source BCa |
| mean35 − b100k5 | fad_clap | 0,003629 | [0,001997 … 0,005911] | — | [0,001851 … 0,005674] | paired source BCa |
| mean35 − h100k5 | pq | -0,001372 | — | — | [-0,003485 … 0,000435] | paired source BCa |
| mean35 − h100k5 | ssim | 0,001256 | — | — | [0,001028 … 0,001629] | paired source BCa |
| mean35 − h100k5 | kl1000 | -0,000423 | — | — | [-0,007586 … 0,005822] | paired source BCa |
| mean35 − h100k5 | fad_clap | 0,000593 | [-0,000110 … 0,001290] | — | [-0,000027 … 0,001412] | paired source BCa |
| mean35 − free29 | pq | -0,003806 | — | — | [-0,005689 … -0,002144] | paired source BCa |
| mean35 − free29 | ssim | 0,000562 | — | — | [0,000363 … 0,000768] | paired source BCa |
| mean35 − free29 | kl1000 | 0,000836 | — | — | [-0,005483 … 0,006966] | paired source BCa |
| mean35 − free29 | fad_clap | 0,001051 | [0,000480 … 0,001821] | — | [0,000420 … 0,001708] | paired source BCa |
| mean35 − linear35 | pq | -0,003513 | — | — | [-0,004977 … -0,002146] | paired source BCa |
| mean35 − linear35 | ssim | -0,000454 | — | — | [-0,000556 … -0,000361] | paired source BCa |
| mean35 − linear35 | kl1000 | 0,001064 | — | — | [-0,002544 … 0,004657] | paired source BCa |
| mean35 − linear35 | fad_clap | 0,000525 | [0,000051 … 0,000909] | — | [0,000116 … 0,000961] | paired source BCa |
| linear35 − A0 | pq | -0,032190 | — | — | [-0,065848 … -0,002431] | paired source BCa |
| linear35 − A0 | ssim | 0,203855 | — | — | [0,190770 … 0,216858] | paired source BCa |
| linear35 − A0 | kl1000 | -0,124030 | — | — | [-0,161386 … -0,083819] | paired source BCa |
| linear35 − A0 | fad_clap | -0,054774 | [-0,075461 … -0,053128] | -0,039735 | [-0,052226 … -0,027245] | paired delete-group jackknife t |
| linear35 − M0 | pq | 0,013573 | — | — | [0,003994 … 0,023116] | paired source BCa |
| linear35 − M0 | ssim | 0,012890 | — | — | [0,011637 … 0,014139] | paired source BCa |
| linear35 − M0 | kl1000 | -0,035137 | — | — | [-0,062751 … -0,008967] | paired source BCa |
| linear35 − M0 | fad_clap | -0,000884 | [-0,003251 … 0,001263] | — | [-0,002677 … 0,002144] | paired source BCa |
| linear35 − b100k5 | pq | -0,008791 | — | — | [-0,016594 … -0,002301] | paired source BCa |
| linear35 − b100k5 | ssim | 0,009620 | — | — | [0,008516 … 0,010682] | paired source BCa |
| linear35 − b100k5 | kl1000 | 0,008869 | — | — | [-0,010790 … 0,030719] | paired source BCa |
| linear35 − b100k5 | fad_clap | 0,003105 | [0,001507 … 0,005414] | — | [0,001279 … 0,005063] | paired source BCa |
| linear35 − h100k5 | pq | 0,002141 | — | — | [0,000076 … 0,003917] | paired source BCa |
| linear35 − h100k5 | ssim | 0,001709 | — | — | [0,001441 … 0,002142] | paired source BCa |
| linear35 − h100k5 | kl1000 | -0,001487 | — | — | [-0,006259 … 0,002513] | paired source BCa |
| linear35 − h100k5 | fad_clap | 0,000068 | [-0,000663 … 0,000821] | — | [-0,000674 … 0,000812] | paired source BCa |
| linear35 − free29 | pq | -0,000294 | — | — | [-0,002214 … 0,001502] | paired source BCa |
| linear35 − free29 | ssim | 0,001016 | — | — | [0,000795 … 0,001268] | paired source BCa |
| linear35 − free29 | kl1000 | -0,000227 | — | — | [-0,003959 … 0,003520] | paired source BCa |
| linear35 − free29 | fad_clap | 0,000526 | [-0,000044 … 0,001350] | — | [-0,000219 … 0,001144] | paired source BCa |
| linear35 − mean35 | pq | 0,003513 | — | — | [0,002146 … 0,004977] | paired source BCa |
| linear35 − mean35 | ssim | 0,000454 | — | — | [0,000361 … 0,000556] | paired source BCa |
| linear35 − mean35 | kl1000 | -0,001064 | — | — | [-0,004657 … 0,002544] | paired source BCa |
| linear35 − mean35 | fad_clap | -0,000525 | [-0,000909 … -0,000051] | — | [-0,000961 … -0,000116] | paired source BCa |
| share35 − A0 | pq | -0,032609 | — | — | [-0,066200 … -0,002911] | paired source BCa |
| share35 − A0 | ssim | 0,203893 | — | — | [0,190789 … 0,216905] | paired source BCa |
| share35 − A0 | kl1000 | -0,124411 | — | — | [-0,161755 … -0,084141] | paired source BCa |
| share35 − A0 | fad_clap | -0,054738 | [-0,075396 … -0,053133] | -0,039692 | [-0,052181 … -0,027203] | paired delete-group jackknife t |
| share35 − M0 | pq | 0,013154 | — | — | [0,003543 … 0,022784] | paired source BCa |
| share35 − M0 | ssim | 0,012927 | — | — | [0,011669 … 0,014172] | paired source BCa |
| share35 − M0 | kl1000 | -0,035518 | — | — | [-0,063305 … -0,009282] | paired source BCa |
| share35 − M0 | fad_clap | -0,000848 | [-0,003227 … 0,001307] | — | [-0,002637 … 0,002228] | paired source BCa |
| share35 − b100k5 | pq | -0,009210 | — | — | [-0,017036 … -0,002676] | paired source BCa |
| share35 − b100k5 | ssim | 0,009658 | — | — | [0,008554 … 0,010722] | paired source BCa |
| share35 − b100k5 | kl1000 | 0,008488 | — | — | [-0,011214 … 0,030490] | paired source BCa |
| share35 − b100k5 | fad_clap | 0,003141 | [0,001548 … 0,005463] | — | [0,001309 … 0,005106] | paired source BCa |
| share35 − h100k5 | pq | 0,001722 | — | — | [-0,000402 … 0,003460] | paired source BCa |
| share35 − h100k5 | ssim | 0,001747 | — | — | [0,001476 … 0,002182] | paired source BCa |
| share35 − h100k5 | kl1000 | -0,001868 | — | — | [-0,006896 … 0,002263] | paired source BCa |
| share35 − h100k5 | fad_clap | 0,000104 | [-0,000594 … 0,000824] | — | [-0,000588 … 0,000831] | paired source BCa |
| share35 − free29 | pq | -0,000712 | — | — | [-0,002614 … 0,001008] | paired source BCa |
| share35 − free29 | ssim | 0,001054 | — | — | [0,000832 … 0,001310] | paired source BCa |
| share35 − free29 | kl1000 | -0,000608 | — | — | [-0,004607 … 0,003120] | paired source BCa |
| share35 − free29 | fad_clap | 0,000562 | [-0,000017 … 0,001376] | — | [-0,000194 … 0,001183] | paired source BCa |
| share35 − mean35 | pq | 0,003094 | — | — | [0,001768 … 0,004468] | paired source BCa |
| share35 − mean35 | ssim | 0,000491 | — | — | [0,000400 … 0,000599] | paired source BCa |
| share35 − mean35 | kl1000 | -0,001445 | — | — | [-0,004982 … 0,001972] | paired source BCa |
| share35 − mean35 | fad_clap | -0,000489 | [-0,000853 … -0,000048] | — | [-0,000900 … -0,000100] | paired source BCa |
| share35 − linear35 | pq | -0,000419 | — | — | [-0,000728 … -0,000100] | paired source BCa |
| share35 − linear35 | ssim | 0,000038 | — | — | [0,000014 … 0,000056] | paired source BCa |
| share35 − linear35 | kl1000 | -0,000381 | — | — | [-0,001176 … 0,000129] | paired source BCa |
| share35 − linear35 | fad_clap | 0,000036 | [-0,000120 … 0,000173] | — | [-0,000107 … 0,000182] | paired source BCa |

## Phạm vi ghép khi thêm hai đối chứng

Đối chiếu cùng lượt lấy mẫu. Trong các lượt ghép được ở cả hai tập đối chứng, ghi riêng mức tăng SSIM của đường biên trên 10⁻⁹ và lần đổi dấu từ trên 10⁻⁹ xuống dưới −10⁻⁹. Cột sát 0 đếm lượt có ít nhất một hiệu trong khoảng ±10⁻⁹.

| Cả hai | Mới có nghiệm | Cả hai thiếu | Biên tăng | Đổi dấu | Sát 0 |
|---|---:|---:|---:|---:|---:|
| 10000 | 0 | 0 | 8958 | 7314 | 1 |

## Kiểm cân bằng và độ rộng

Hai sai số đo với tệp sạch sau xuất PCM24. Mức dịch đỉnh là giá trị tuyệt đối lớn nhất của thay đổi từng mẫu so với free29 trước xuất, lấy trung bình theo đoạn. Số mẫu vượt biên khi ghi khác tỷ số thuộc tính clip. Lệnh bão hòa đếm theo dải và khung trước làm trơn.

| Hệ | Sai số cân bằng dB | Sai số độ rộng | Dịch đỉnh | Vượt biên | Bão hòa | Số lệnh |
|---|---:|---:|---:|---:|---:|---:|
| free29 | 3,015755 | 0,038512 | 0,000000 | 951773 | — | — |
| mean35 | 3,086513 | 0,050100 | 0,080264 | 930425 | 20305710 | 92503040 |
| linear35 | 2,971405 | 0,043947 | 0,078750 | 941916 | 17587893 | 92503040 |
| share35 | 2,960413 | 0,042916 | 0,078405 | 942340 | 17487164 | 92503040 |

| share35 trừ | Chỉ số | Điểm | KTC95 | Bỏ bản nhỏ nhất | Bỏ bản lớn nhất |
|---|---:|---:|---:|---:|---:|
| free29 | balance_mae | -0,055342 | [-0,080218 … -0,031853] | -0,058273 | -0,052451 |
| free29 | width | 0,004404 | [0,002308 … 0,006996] | 0,003790 | 0,004741 |
| free29 | peak_change | 0,078405 | [0,070651 … 0,085801] | 0,077498 | 0,079384 |
| mean35 | balance_mae | -0,126100 | [-0,168707 … -0,093577] | -0,129057 | -0,115490 |
| mean35 | width | -0,007184 | [-0,009201 … -0,005399] | -0,007407 | -0,006760 |
| mean35 | peak_change | -0,001859 | [-0,003686 … -0,000276] | -0,002109 | -0,001445 |
| linear35 | balance_mae | -0,010992 | [-0,013761 … -0,008873] | -0,011323 | -0,010428 |
| linear35 | width | -0,001031 | [-0,001561 … -0,000664] | -0,001080 | -0,000928 |
| linear35 | peak_change | -0,000345 | [-0,000714 … 0,000025] | -0,000406 | -0,000295 |

Cận trên với linear35 âm, đạt điều kiện mô tả giảm sai số cân bằng.
Chỉ số phụ này không quyết định đề cử hoặc cho biết sở thích người nghe.

## Nhóm có tiếng vang

Chỉ mô tả trên 214 đoạn từ 79 bản.

| Hệ trừ A0 | Chỉ số | Điểm | KTC95 |
|---|---:|---:|---:|
| M0 | pq | -0,112628 | [-0,153745 … -0,079970] |
| M0 | ssim | 0,045357 | [0,038067 … 0,053298] |
| b100k5 | pq | -0,073900 | [-0,111070 … -0,044984] |
| b100k5 | ssim | 0,049230 | [0,041712 … 0,057575] |
| h100k5 | pq | -0,107668 | [-0,146967 … -0,072728] |
| h100k5 | ssim | 0,063978 | [0,056740 … 0,072000] |
| free29 | pq | -0,107060 | [-0,145984 … -0,072485] |
| free29 | ssim | 0,064117 | [0,056852 … 0,072147] |
| mean35 | pq | -0,109405 | [-0,149365 … -0,074313] |
| mean35 | ssim | 0,066528 | [0,059219 … 0,074639] |
| linear35 | pq | -0,109582 | [-0,149389 … -0,074886] |
| linear35 | ssim | 0,066897 | [0,059580 … 0,075036] |
| share35 | pq | -0,110381 | [-0,150211 … -0,075509] |
| share35 | ssim | 0,066907 | [0,059587 … 0,075058] |

## Thời lượng

Năm phiên riêng tư, 21896,090274 giây CPU theo đồng hồ chương trình, 0 giây GPU. Không tính thời gian xếp hàng.

SHA-256 bộ hệ số e2f2e1de7387d342c37fc9380bce7ad3d7c66c454fec4f4d776dc97ec10a230b. 420 bản học, 2940 đoạn. Mỗi dải có 1267140 khung học. Hệ số phạt 0.001. Nghiệm giải tích, không khởi tạo ngẫu nhiên.

Thời gian lọc là phần xử lý bổ sung của 552 đoạn ngoài kiểm đồng nhất. Thời gian chấm không gồm chẩn đoán sau xuất. Các phần nằm trong tổng thời gian phiên.

| Phiên | Tổng giây | Lọc bổ sung | Chấm |
|---|---:|---:|---:|
| fit | 669,835896 | — | — |
| mean | 6913,769674 | 1356,642997 | 3714,302499 |
| linear | 7656,435622 | 1254,199095 | 4505,208660 |
| share | 6498,482917 | 1195,360164 | 3635,185980 |
| summary | 157,566165 | — | — |

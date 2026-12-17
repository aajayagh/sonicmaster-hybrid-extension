# R32 · Tác động của một bước chỉnh pha chung

Không có đề cử. common32 trượt clip, adjusted_lower.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Bỏ từng bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép theo bản, seed 42. Tất cả nguồn có mặt ở điểm chính. Chỉ common32 được xét.

## Điểm phát triển

| Hệ | PQ | SSIM | KL × 1.000 | FAD | Trạng thái |
|---|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| b100k5 | 7,623453 | 0,792348 | 0,710782 | 0,074879 | đạt |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | clip |
| free29 | 7,614956 | 0,800952 | 0,719879 | 0,077458 | clip |
| mirror32 | 7,616213 | 0,800620 | 0,718538 | 0,077009 | clip |
| separate32 | 7,613184 | 0,801332 | 0,721071 | 0,077868 | clip |
| common32 | 7,613473 | 0,801268 | 0,721104 | 0,077794 | clip |

## So tại cùng PQ

Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.

| Nhóm | Hệ | ΔSSIM | KTC95 | Số lượt có hỗ trợ | Cận |
|---|---:|---:|---:|---:|---:|
| M1 | mirror32 | 0,034012 | [0,017881 … 0,126913] | 9787 | 0,014864 |
| M1 | separate32 | 0,026779 | [0,015548 … 0,108995] | 9811 | 0,013686 |
| M1 | common32 | 0,027063 | [0,015686 … 0,111089] | 9821 | 0,013842 |
| 202 hệ cũ | mirror32 | 0,000126 | [-0,000533 … 0,000512] | 10000 | -0,000533 |
| 202 hệ cũ | separate32 | -0,000013 | [-0,000527 … 0,000089] | 10000 | -0,000527 |
| 202 hệ cũ | common32 | -0,000014 | [-0,000523 … 0,000076] | 10000 | -0,000523 |
| 204 đối chứng | common32 | -0,000014 | [-0,000523 … 0,000014] | 10000 | -0,000523 |

## Từng thuộc tính

| Thuộc tính | Đoạn | Bản | Tỷ số | KTC95 | Đổi phía khi bỏ bản | Lượt không xác định |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,030093 | [-0,008738 … 0,071276] | 0 | 0 |
| boom | 12 | 12 | 0,014063 | [-0,008196 … 0,042766] | 0 | 0 |
| bright | 30 | 28 | 0,017308 | [-0,057278 … 0,089144] | 0 | 0 |
| clarity | 26 | 25 | -0,074099 | [-0,111605 … -0,029480] | 0 | 0 |
| clip | 96 | 63 | 0,323812 | [-0,039357 … 0,369435] | 1 | 0 |
| comp | 89 | 58 | -0,040173 | [-0,066766 … -0,015614] | 0 | 0 |
| dark | 29 | 21 | -0,006067 | [-0,021440 … 0,008138] | 0 | 0 |
| mic | 43 | 36 | 0,001150 | [-0,012370 … 0,034860] | 0 | 0 |
| mud | 28 | 22 | 0,003387 | [-0,008022 … 0,015507] | 0 | 0 |
| punch | 40 | 36 | -0,190238 | [-0,384763 … -0,035313] | 0 | 0 |
| stereo | 81 | 47 | 0,014403 | [-0,003688 … 0,030247] | 0 | 0 |
| vocal | 39 | 30 | -0,023784 | [-0,058132 … 0,010375] | 0 | 0 |
| volume | 25 | 24 | -0,000001 | [-0,002319 … 0,005753] | 0 | 0 |
| warm | 35 | 30 | -0,006426 | [-0,017772 … 0,005692] | 0 | 0 |
| xband | 66 | 49 | 0,006293 | [-0,006992 … 0,023362] | 0 | 0 |

## Phép so ghép

FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.

| Hiệu | Chỉ số | Điểm | Phân vị FAD | Tâm jackknife | KTC95 | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| mirror32 − A0 | pq | -0,030639 | — | — | [-0,064403 … -0,001163] | paired source BCa |
| mirror32 − A0 | ssim | 0,202507 | — | — | [0,189359 … 0,215590] | paired source BCa |
| mirror32 − A0 | kl1000 | -0,125144 | — | — | [-0,161212 … -0,086169] | paired source BCa |
| mirror32 − A0 | fad_clap | -0,055749 | [-0,076378 … -0,054497] | -0,040506 | [-0,052617 … -0,028396] | paired delete-group jackknife t |
| mirror32 − M0 | pq | 0,015124 | — | — | [0,006221 … 0,024716] | paired source BCa |
| mirror32 − M0 | ssim | 0,011541 | — | — | [0,010438 … 0,012669] | paired source BCa |
| mirror32 − M0 | kl1000 | -0,036251 | — | — | [-0,062993 … -0,011059] | paired source BCa |
| mirror32 − M0 | fad_clap | -0,001859 | [-0,004026 … -0,000212] | — | [-0,003298 … 0,000908] | paired source BCa |
| mirror32 − b100k5 | pq | -0,007240 | — | — | [-0,013950 … -0,001210] | paired source BCa |
| mirror32 − b100k5 | ssim | 0,008272 | — | — | [0,007307 … 0,009205] | paired source BCa |
| mirror32 − b100k5 | kl1000 | 0,007755 | — | — | [-0,010532 … 0,027838] | paired source BCa |
| mirror32 − b100k5 | fad_clap | 0,002130 | [0,000813 … 0,003878] | — | [0,000758 … 0,003801] | paired source BCa |
| mirror32 − h100k5 | pq | 0,003692 | — | — | [0,002781 … 0,004906] | paired source BCa |
| mirror32 − h100k5 | ssim | 0,000361 | — | — | [0,000219 … 0,000620] | paired source BCa |
| mirror32 − h100k5 | kl1000 | -0,002601 | — | — | [-0,004805 … -0,000902] | paired source BCa |
| mirror32 − h100k5 | fad_clap | -0,000907 | [-0,001404 … -0,000648] | — | [-0,001178 … -0,000489] | paired source BCa |
| mirror32 − free29 | pq | 0,001258 | — | — | [0,000908 … 0,001801] | paired source BCa |
| mirror32 − free29 | ssim | -0,000332 | — | — | [-0,000372 … -0,000296] | paired source BCa |
| mirror32 − free29 | kl1000 | -0,001341 | — | — | [-0,002275 … -0,000646] | paired source BCa |
| mirror32 − free29 | fad_clap | -0,000449 | [-0,000640 … -0,000291] | — | [-0,000629 … -0,000284] | paired source BCa |
| mirror32 − separate32 | pq | 0,003030 | — | — | [0,002285 … 0,004162] | paired source BCa |
| mirror32 − separate32 | ssim | -0,000712 | — | — | [-0,000792 … -0,000638] | paired source BCa |
| mirror32 − separate32 | kl1000 | -0,002533 | — | — | [-0,004318 … -0,001202] | paired source BCa |
| mirror32 − separate32 | fad_clap | -0,000859 | [-0,001158 … -0,000645] | — | [-0,001100 … -0,000597] | paired source BCa |
| separate32 − A0 | pq | -0,033669 | — | — | [-0,067598 … -0,003876] | paired source BCa |
| separate32 − A0 | ssim | 0,203219 | — | — | [0,190106 … 0,216274] | paired source BCa |
| separate32 − A0 | kl1000 | -0,122611 | — | — | [-0,159270 … -0,082599] | paired source BCa |
| separate32 − A0 | fad_clap | -0,054890 | [-0,075593 … -0,053510] | -0,039702 | [-0,051995 … -0,027408] | paired delete-group jackknife t |
| separate32 − M0 | pq | 0,012095 | — | — | [0,002694 … 0,022094] | paired source BCa |
| separate32 − M0 | ssim | 0,012253 | — | — | [0,011091 … 0,013412] | paired source BCa |
| separate32 − M0 | kl1000 | -0,033718 | — | — | [-0,061127 … -0,007711] | paired source BCa |
| separate32 − M0 | fad_clap | -0,001000 | [-0,003235 … 0,000809] | — | [-0,002568 … 0,001838] | paired source BCa |
| separate32 − b100k5 | pq | -0,010270 | — | — | [-0,017665 … -0,003759] | paired source BCa |
| separate32 − b100k5 | ssim | 0,008984 | — | — | [0,007965 … 0,009982] | paired source BCa |
| separate32 − b100k5 | kl1000 | 0,010288 | — | — | [-0,008786 … 0,031538] | paired source BCa |
| separate32 − b100k5 | fad_clap | 0,002989 | [0,001549 … 0,004940] | — | [0,001443 … 0,004774] | paired source BCa |
| separate32 − h100k5 | pq | 0,000663 | — | — | [-0,000432 … 0,002017] | paired source BCa |
| separate32 − h100k5 | ssim | 0,001073 | — | — | [0,000949 … 0,001316] | paired source BCa |
| separate32 − h100k5 | kl1000 | -0,000068 | — | — | [-0,002373 … 0,001802] | paired source BCa |
| separate32 − h100k5 | fad_clap | -0,000048 | [-0,000502 … 0,000227] | — | [-0,000358 … 0,000324] | paired source BCa |
| separate32 − free29 | pq | -0,001772 | — | — | [-0,002365 … -0,001371] | paired source BCa |
| separate32 − free29 | ssim | 0,000380 | — | — | [0,000341 … 0,000420] | paired source BCa |
| separate32 − free29 | kl1000 | 0,001192 | — | — | [0,000566 … 0,002081] | paired source BCa |
| separate32 − free29 | fad_clap | 0,000410 | [0,000272 … 0,000607] | — | [0,000224 … 0,000556] | paired source BCa |
| separate32 − mirror32 | pq | -0,003030 | — | — | [-0,004162 … -0,002285] | paired source BCa |
| separate32 − mirror32 | ssim | 0,000712 | — | — | [0,000638 … 0,000792] | paired source BCa |
| separate32 − mirror32 | kl1000 | 0,002533 | — | — | [0,001202 … 0,004318] | paired source BCa |
| separate32 − mirror32 | fad_clap | 0,000859 | [0,000645 … 0,001158] | — | [0,000597 … 0,001100] | paired source BCa |
| common32 − A0 | pq | -0,033379 | — | — | [-0,067372 … -0,003691] | paired source BCa |
| common32 − A0 | ssim | 0,203154 | — | — | [0,190042 … 0,216190] | paired source BCa |
| common32 − A0 | kl1000 | -0,122578 | — | — | [-0,159191 … -0,082560] | paired source BCa |
| common32 − A0 | fad_clap | -0,054964 | [-0,075655 … -0,053614] | -0,039765 | [-0,052008 … -0,027522] | paired delete-group jackknife t |
| common32 − M0 | pq | 0,012384 | — | — | [0,002977 … 0,022405] | paired source BCa |
| common32 − M0 | ssim | 0,012189 | — | — | [0,011034 … 0,013349] | paired source BCa |
| common32 − M0 | kl1000 | -0,033684 | — | — | [-0,061085 … -0,007678] | paired source BCa |
| common32 − M0 | fad_clap | -0,001074 | [-0,003320 … 0,000725] | — | [-0,002638 … 0,001796] | paired source BCa |
| common32 − b100k5 | pq | -0,009980 | — | — | [-0,017378 … -0,003480] | paired source BCa |
| common32 − b100k5 | ssim | 0,008919 | — | — | [0,007904 … 0,009914] | paired source BCa |
| common32 − b100k5 | kl1000 | 0,010322 | — | — | [-0,008760 … 0,031589] | paired source BCa |
| common32 − b100k5 | fad_clap | 0,002915 | [0,001480 … 0,004849] | — | [0,001381 … 0,004720] | paired source BCa |
| common32 − h100k5 | pq | 0,000952 | — | — | [-0,000129 … 0,002289] | paired source BCa |
| common32 − h100k5 | ssim | 0,001009 | — | — | [0,000888 … 0,001247] | paired source BCa |
| common32 − h100k5 | kl1000 | -0,000034 | — | — | [-0,002353 … 0,001829] | paired source BCa |
| common32 − h100k5 | fad_clap | -0,000122 | [-0,000582 … 0,000136] | — | [-0,000420 … 0,000233] | paired source BCa |
| common32 − free29 | pq | -0,001482 | — | — | [-0,002076 … -0,001123] | paired source BCa |
| common32 − free29 | ssim | 0,000315 | — | — | [0,000280 … 0,000353] | paired source BCa |
| common32 − free29 | kl1000 | 0,001225 | — | — | [0,000609 … 0,002120] | paired source BCa |
| common32 − free29 | fad_clap | 0,000336 | [0,000220 … 0,000493] | — | [0,000187 … 0,000460] | paired source BCa |
| common32 − mirror32 | pq | -0,002740 | — | — | [-0,003874 … -0,002032] | paired source BCa |
| common32 − mirror32 | ssim | 0,000648 | — | — | [0,000576 … 0,000724] | paired source BCa |
| common32 − mirror32 | kl1000 | 0,002567 | — | — | [0,001251 … 0,004346] | paired source BCa |
| common32 − mirror32 | fad_clap | 0,000785 | [0,000555 … 0,001082] | — | [0,000520 … 0,001038] | paired source BCa |
| common32 − separate32 | pq | 0,000290 | — | — | [0,000214 … 0,000377] | paired source BCa |
| common32 − separate32 | ssim | -0,000064 | — | — | [-0,000073 … -0,000056] | paired source BCa |
| common32 − separate32 | kl1000 | 0,000034 | — | — | [-0,000012 … 0,000079] | paired source BCa |
| common32 − separate32 | fad_clap | -0,000074 | [-0,000186 … 0,000005] | — | [-0,000186 … 0,000005] | paired source BCa |

## Kiểm sau khi xuất PCM24

Chênh pha được đo với bản sạch. Chi phí thấp hơn ứng với chênh pha nhỏ hơn theo trọng số. Ghi riêng số đoạn có trọng số bằng không. Đếm mẫu vượt biên trước khi chặn. Các phép kiểm này chỉ để diễn giải.

| Hệ | Chi phí pha | Ma trận | Độ rộng | Đổi đỉnh | Phần dư | Vượt biên | Trọng số 0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| common32 | 0,125998 | 0,050504 | 0,038517 | 0,013991 | 0,000284 | 956406 | 0 |
| free29 | 0,126197 | 0,050503 | 0,038512 | 0,000000 | 0,000389 | 951773 | 0 |
| mirror32 | 0,126387 | 0,050504 | 0,038507 | 0,014103 | 0,000702 | 948411 | 0 |
| separate32 | 0,126296 | 0,050493 | 0,038466 | 0,014591 | 0,000271 | 956315 | 0 |

| common32 trừ | Chỉ số | Điểm | KTC95 | Bỏ bản nhỏ nhất | Bỏ bản lớn nhất |
|---|---:|---:|---:|---:|---:|
| free29 | ipd | -0,000199 | [-0,000232 … -0,000171] | -0,000202 | -0,000193 |
| free29 | covariance | 0,000000 | [-0,000001 … 0,000001] | -0,000000 | 0,000000 |
| free29 | width | 0,000006 | [0,000001 … 0,000011] | 0,000005 | 0,000007 |
| free29 | peak_change | 0,013991 | [0,012980 … 0,015023] | 0,013857 | 0,014100 |
| free29 | residual | -0,000105 | [-0,000117 … -0,000094] | -0,000106 | -0,000103 |
| mirror32 | ipd | -0,000389 | [-0,000454 … -0,000334] | -0,000394 | -0,000376 |
| mirror32 | covariance | -0,000000 | [-0,000003 … 0,000002] | -0,000001 | 0,000000 |
| mirror32 | width | 0,000010 | [-0,000002 … 0,000023] | 0,000008 | 0,000012 |
| mirror32 | peak_change | -0,000112 | [-0,000220 … -0,000052] | -0,000119 | -0,000085 |
| mirror32 | residual | -0,000418 | [-0,000465 … -0,000376] | -0,000422 | -0,000410 |
| separate32 | ipd | -0,000298 | [-0,000350 … -0,000253] | -0,000302 | -0,000289 |
| separate32 | covariance | 0,000011 | [0,000003 … 0,000019] | 0,000009 | 0,000012 |
| separate32 | width | 0,000052 | [0,000018 … 0,000087] | 0,000044 | 0,000058 |
| separate32 | peak_change | -0,000600 | [-0,000774 … -0,000471] | -0,000612 | -0,000565 |
| separate32 | residual | 0,000013 | [0,000011 … 0,000015] | 0,000013 | 0,000013 |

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
| mirror32 | pq | -0,103565 | [-0,142390 … -0,069264] |
| mirror32 | ssim | 0,063583 | [0,056297 … 0,071648] |
| separate32 | pq | -0,111718 | [-0,150932 … -0,076801] |
| separate32 | ssim | 0,064717 | [0,057461 … 0,072746] |
| common32 | pq | -0,111016 | [-0,150228 … -0,076151] |
| common32 | ssim | 0,064620 | [0,057368 … 0,072648] |

## Thời lượng

Ba phiên riêng tư, 21585,611505 giây CPU theo đồng hồ chương trình, 0 giây GPU. Không tính thời gian xếp hàng.

# R34 · Tác động của giữ mômen stereo trên dạng sóng

Không có đề cử. lapped34 trượt clip, adjusted_lower.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Bỏ từng bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép theo bản, seed 42. Tất cả nguồn có mặt ở điểm chính. Chỉ lapped34 được xét.

## Điểm phát triển

| Hệ | PQ | SSIM | KL × 1.000 | FAD | Trạng thái |
|---|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| b100k5 | 7,623453 | 0,792348 | 0,710782 | 0,074879 | đạt |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | clip |
| free29 | 7,614956 | 0,800952 | 0,719879 | 0,077458 | clip |
| energy34 | 7,616276 | 0,801204 | 0,701451 | 0,077335 | clip |
| direct34 | 7,614158 | 0,800969 | 0,700947 | 0,078665 | clip |
| lapped34 | 7,615053 | 0,801186 | 0,701219 | 0,077354 | clip |

## So tại cùng PQ

Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.

| Nhóm | Hệ | ΔSSIM | KTC95 | Số lượt có hỗ trợ | Cận |
|---|---:|---:|---:|---:|---:|
| M1 | energy34 | 0,034871 | [0,018964 … 0,130687] | 9786 | 0,016340 |
| M1 | direct34 | 0,027587 | [0,016943 … 0,115304] | 9844 | 0,015618 |
| M1 | lapped34 | 0,029471 | [0,017883 … 0,120662] | 9809 | 0,015872 |
| 205 hệ cũ | energy34 | 0,000610 | [-0,000114 … 0,001414] | 10000 | -0,000114 |
| 205 hệ cũ | direct34 | -0,000160 | [-0,000915 … 0,000331] | 10000 | -0,000915 |
| 205 hệ cũ | lapped34 | 0,000259 | [-0,000470 … 0,000834] | 10000 | -0,000470 |
| 207 đối chứng | lapped34 | -0,000255 | [-0,000483 … -0,000152] | 10000 | -0,000483 |

## Từng thuộc tính

| Thuộc tính | Đoạn | Bản | Tỷ số | KTC95 | Đổi phía khi bỏ bản | Lượt không xác định |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,034728 | [-0,003348 … 0,069433] | 0 | 0 |
| boom | 12 | 12 | 0,012954 | [-0,003742 … 0,028187] | 0 | 0 |
| bright | 30 | 28 | 0,019642 | [-0,045281 … 0,077763] | 0 | 0 |
| clarity | 26 | 25 | -0,073153 | [-0,110134 … -0,030961] | 0 | 0 |
| clip | 96 | 63 | 0,108033 | [-0,039311 … 0,125513] | 1 | 0 |
| comp | 89 | 58 | -0,037308 | [-0,058805 … -0,018431] | 0 | 0 |
| dark | 29 | 21 | -0,007443 | [-0,020913 … 0,005891] | 0 | 0 |
| mic | 43 | 36 | 0,003429 | [-0,008127 … 0,040685] | 0 | 0 |
| mud | 28 | 22 | 0,002101 | [-0,007360 … 0,013338] | 0 | 0 |
| punch | 40 | 36 | -0,195668 | [-0,386591 … -0,042185] | 0 | 0 |
| stereo | 81 | 47 | 0,014589 | [-0,003128 … 0,030943] | 0 | 0 |
| vocal | 39 | 30 | -0,017855 | [-0,048259 … 0,012113] | 0 | 0 |
| volume | 25 | 24 | -0,000156 | [-0,001502 … 0,002624] | 0 | 0 |
| warm | 35 | 30 | -0,005751 | [-0,015122 … 0,005179] | 0 | 0 |
| xband | 66 | 49 | 0,007693 | [-0,004844 … 0,025248] | 0 | 0 |

## Phép so ghép

FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.

| Hiệu | Chỉ số | Điểm | Phân vị FAD | Tâm jackknife | KTC95 | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| energy34 − A0 | pq | -0,030577 | — | — | [-0,064889 … -0,000621] | paired source BCa |
| energy34 − A0 | ssim | 0,203091 | — | — | [0,189996 … 0,216131] | paired source BCa |
| energy34 − A0 | kl1000 | -0,142231 | — | — | [-0,171047 … -0,113332] | paired source BCa |
| energy34 − A0 | fad_clap | -0,055423 | [-0,075907 … -0,054005] | -0,040419 | [-0,052602 … -0,028236] | paired delete-group jackknife t |
| energy34 − M0 | pq | 0,015187 | — | — | [0,007051 … 0,024085] | paired source BCa |
| energy34 − M0 | ssim | 0,012126 | — | — | [0,011099 … 0,013175] | paired source BCa |
| energy34 − M0 | kl1000 | -0,053338 | — | — | [-0,072517 … -0,034393] | paired source BCa |
| energy34 − M0 | fad_clap | -0,001533 | [-0,003691 … 0,000467] | — | [-0,003258 … 0,001229] | paired source BCa |
| energy34 − b100k5 | pq | -0,007178 | — | — | [-0,013105 … -0,001584] | paired source BCa |
| energy34 − b100k5 | ssim | 0,008856 | — | — | [0,007984 … 0,009782] | paired source BCa |
| energy34 − b100k5 | kl1000 | -0,009332 | — | — | [-0,017935 … 0,000301] | paired source BCa |
| energy34 − b100k5 | fad_clap | 0,002456 | [0,001139 … 0,004617] | — | [0,000834 … 0,004108] | paired source BCa |
| energy34 − h100k5 | pq | 0,003755 | — | — | [0,001423 … 0,006335] | paired source BCa |
| energy34 − h100k5 | ssim | 0,000945 | — | — | [0,000662 … 0,001412] | paired source BCa |
| energy34 − h100k5 | kl1000 | -0,019688 | — | — | [-0,034146 … -0,007639] | paired source BCa |
| energy34 − h100k5 | fad_clap | -0,000581 | [-0,001193 … 0,000207] | — | [-0,001305 … 0,000055] | paired source BCa |
| energy34 − free29 | pq | 0,001320 | — | — | [-0,001012 … 0,003908] | paired source BCa |
| energy34 − free29 | ssim | 0,000252 | — | — | [-0,000007 … 0,000739] | paired source BCa |
| energy34 − free29 | kl1000 | -0,018428 | — | — | [-0,032773 … -0,005980] | paired source BCa |
| energy34 − free29 | fad_clap | -0,000123 | [-0,000536 … 0,000678] | — | [-0,000806 … 0,000330] | paired source BCa |
| energy34 − direct34 | pq | 0,002118 | — | — | [0,001366 … 0,003086] | paired source BCa |
| energy34 − direct34 | ssim | 0,000235 | — | — | [0,000173 … 0,000380] | paired source BCa |
| energy34 − direct34 | kl1000 | 0,000503 | — | — | [-0,000397 … 0,001496] | paired source BCa |
| energy34 − direct34 | fad_clap | -0,001331 | [-0,003451 … -0,000244] | — | [-0,003436 … -0,000242] | paired source BCa |
| direct34 − A0 | pq | -0,032694 | — | — | [-0,066977 … -0,002732] | paired source BCa |
| direct34 − A0 | ssim | 0,202856 | — | — | [0,189776 … 0,215935] | paired source BCa |
| direct34 − A0 | kl1000 | -0,142735 | — | — | [-0,171710 … -0,113801] | paired source BCa |
| direct34 − A0 | fad_clap | -0,054092 | [-0,074612 … -0,052169] | -0,039486 | [-0,052283 … -0,026688] | paired delete-group jackknife t |
| direct34 − M0 | pq | 0,013069 | — | — | [0,005118 … 0,021814] | paired source BCa |
| direct34 − M0 | ssim | 0,011890 | — | — | [0,010844 … 0,012938] | paired source BCa |
| direct34 − M0 | kl1000 | -0,053841 | — | — | [-0,072789 … -0,035242] | paired source BCa |
| direct34 − M0 | fad_clap | -0,000202 | [-0,002697 … 0,002739] | — | [-0,002573 … 0,002974] | paired source BCa |
| direct34 − b100k5 | pq | -0,009295 | — | — | [-0,015232 … -0,003943] | paired source BCa |
| direct34 − b100k5 | ssim | 0,008621 | — | — | [0,007739 … 0,009559] | paired source BCa |
| direct34 − b100k5 | kl1000 | -0,009835 | — | — | [-0,018372 … -0,000570] | paired source BCa |
| direct34 − b100k5 | fad_clap | 0,003786 | [0,002065 … 0,006949] | — | [0,001564 … 0,005926] | paired source BCa |
| direct34 − h100k5 | pq | 0,001637 | — | — | [-0,001058 … 0,004312] | paired source BCa |
| direct34 − h100k5 | ssim | 0,000710 | — | — | [0,000405 … 0,001158] | paired source BCa |
| direct34 − h100k5 | kl1000 | -0,020191 | — | — | [-0,034840 … -0,007744] | paired source BCa |
| direct34 − h100k5 | fad_clap | 0,000750 | [-0,000521 … 0,003068] | — | [-0,000664 … 0,002651] | paired source BCa |
| direct34 − free29 | pq | -0,000797 | — | — | [-0,003509 … 0,001883] | paired source BCa |
| direct34 − free29 | ssim | 0,000017 | — | — | [-0,000272 … 0,000476] | paired source BCa |
| direct34 − free29 | kl1000 | -0,018932 | — | — | [-0,033544 … -0,006177] | paired source BCa |
| direct34 − free29 | fad_clap | 0,001208 | [0,000103 … 0,003607] | — | [-0,000168 … 0,002971] | paired source BCa |
| direct34 − energy34 | pq | -0,002118 | — | — | [-0,003086 … -0,001366] | paired source BCa |
| direct34 − energy34 | ssim | -0,000235 | — | — | [-0,000380 … -0,000173] | paired source BCa |
| direct34 − energy34 | kl1000 | -0,000503 | — | — | [-0,001496 … 0,000397] | paired source BCa |
| direct34 − energy34 | fad_clap | 0,001331 | [0,000244 … 0,003451] | — | [0,000242 … 0,003436] | paired source BCa |
| lapped34 − A0 | pq | -0,031799 | — | — | [-0,066137 … -0,001728] | paired source BCa |
| lapped34 − A0 | ssim | 0,203073 | — | — | [0,189991 … 0,216123] | paired source BCa |
| lapped34 − A0 | kl1000 | -0,142463 | — | — | [-0,171461 … -0,113760] | paired source BCa |
| lapped34 − A0 | fad_clap | -0,055403 | [-0,075867 … -0,053978] | -0,040403 | [-0,052577 … -0,028228] | paired delete-group jackknife t |
| lapped34 − M0 | pq | 0,013964 | — | — | [0,005890 … 0,022819] | paired source BCa |
| lapped34 − M0 | ssim | 0,012107 | — | — | [0,011080 … 0,013148] | paired source BCa |
| lapped34 − M0 | kl1000 | -0,053569 | — | — | [-0,072556 … -0,034790] | paired source BCa |
| lapped34 − M0 | fad_clap | -0,001514 | [-0,003659 … 0,000504] | — | [-0,003251 … 0,001230] | paired source BCa |
| lapped34 − b100k5 | pq | -0,008400 | — | — | [-0,014377 … -0,002935] | paired source BCa |
| lapped34 − b100k5 | ssim | 0,008838 | — | — | [0,007969 … 0,009759] | paired source BCa |
| lapped34 − b100k5 | kl1000 | -0,009563 | — | — | [-0,018048 … -0,000011] | paired source BCa |
| lapped34 − b100k5 | fad_clap | 0,002475 | [0,001158 … 0,004648] | — | [0,000826 … 0,004113] | paired source BCa |
| lapped34 − h100k5 | pq | 0,002532 | — | — | [-0,000138 … 0,005187] | paired source BCa |
| lapped34 − h100k5 | ssim | 0,000927 | — | — | [0,000640 … 0,001392] | paired source BCa |
| lapped34 − h100k5 | kl1000 | -0,019919 | — | — | [-0,034563 … -0,007674] | paired source BCa |
| lapped34 − h100k5 | fad_clap | -0,000562 | [-0,001192 … 0,000248] | — | [-0,001324 … 0,000083] | paired source BCa |
| lapped34 − free29 | pq | 0,000098 | — | — | [-0,002579 … 0,002784] | paired source BCa |
| lapped34 − free29 | ssim | 0,000234 | — | — | [-0,000029 … 0,000721] | paired source BCa |
| lapped34 − free29 | kl1000 | -0,018660 | — | — | [-0,033172 … -0,006059] | paired source BCa |
| lapped34 − free29 | fad_clap | -0,000103 | [-0,000532 … 0,000725] | — | [-0,000821 … 0,000358] | paired source BCa |
| lapped34 − energy34 | pq | -0,001222 | — | — | [-0,001867 … -0,000846] | paired source BCa |
| lapped34 − energy34 | ssim | -0,000018 | — | — | [-0,000031 … -0,000004] | paired source BCa |
| lapped34 − energy34 | kl1000 | -0,000231 | — | — | [-0,000709 … 0,000113] | paired source BCa |
| lapped34 − energy34 | fad_clap | 0,000020 | [-0,000076 … 0,000120] | — | [-0,000095 … 0,000104] | paired source BCa |
| lapped34 − direct34 | pq | 0,000895 | — | — | [0,000212 … 0,001745] | paired source BCa |
| lapped34 − direct34 | ssim | 0,000217 | — | — | [0,000156 … 0,000364] | paired source BCa |
| lapped34 − direct34 | kl1000 | 0,000272 | — | — | [-0,000549 … 0,001119] | paired source BCa |
| lapped34 − direct34 | fad_clap | -0,001311 | [-0,003463 … -0,000193] | — | [-0,003523 … -0,000208] | paired source BCa |

## Kiểm sau khi xuất PCM24

Khoảng cách ma trận trên cửa sổ Hann được đo riêng với bản sạch và nền b100k5. Số mẫu vượt biên lúc ghi khác tỷ số thuộc tính clip. Giữ cả đoạn tham chiếu im lặng.

| Hệ | Với bản sạch | Với nền | Độ rộng | Đổi đỉnh | Vượt biên | Sạch im | Nền im |
|---|---:|---:|---:|---:|---:|---:|---:|
| energy34 | 0,571467 | 0,008468 | 0,039262 | 0,136083 | 981782 | 0 | 0 |
| free29 | 0,570852 | 0,055893 | 0,038512 | 0,000000 | 951773 | 0 | 0 |
| direct34 | 0,572513 | 0,002393 | 0,040616 | 0,138820 | 973070 | 0 | 0 |
| lapped34 | 0,572501 | 0,003802 | 0,040616 | 0,138130 | 972329 | 0 | 0 |

| lapped34 trừ | Chỉ số | Điểm | KTC95 | Bỏ bản nhỏ nhất | Bỏ bản lớn nhất |
|---|---:|---:|---:|---:|---:|
| free29 | clean | 0,001649 | [0,000242 … 0,003255] | 0,001319 | 0,001882 |
| free29 | base | -0,052091 | [-0,056714 … -0,047660] | -0,052547 | -0,051501 |
| free29 | width | 0,002105 | [0,001270 … 0,003040] | 0,001933 | 0,002234 |
| free29 | peak_change | 0,138130 | [0,128903 … 0,149408] | 0,135780 | 0,139094 |
| energy34 | clean | 0,001034 | [0,000689 … 0,001506] | 0,000948 | 0,001069 |
| energy34 | base | -0,004666 | [-0,005475 … -0,004032] | -0,004725 | -0,004512 |
| energy34 | width | 0,001355 | [0,000869 … 0,001866] | 0,001285 | 0,001444 |
| energy34 | peak_change | 0,002047 | [0,001193 … 0,003018] | 0,001868 | 0,002146 |
| direct34 | clean | -0,000012 | [-0,000020 … -0,000004] | -0,000013 | -0,000010 |
| direct34 | base | 0,001409 | [0,001294 … 0,001527] | 0,001392 | 0,001420 |
| direct34 | width | 0,000000 | [-0,000000 … 0,000000] | -0,000000 | 0,000000 |
| direct34 | peak_change | -0,000690 | [-0,001580 … 0,000172] | -0,000791 | -0,000543 |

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
| energy34 | pq | -0,098245 | [-0,137088 … -0,063311] |
| energy34 | ssim | 0,064484 | [0,057303 … 0,072466] |
| direct34 | pq | -0,102193 | [-0,140440 … -0,067734] |
| direct34 | ssim | 0,064068 | [0,056853 … 0,072093] |
| lapped34 | pq | -0,100715 | [-0,139656 … -0,066112] |
| lapped34 | ssim | 0,064462 | [0,057277 … 0,072451] |

## Thời lượng

Bốn phiên riêng tư, 22112,410545 giây CPU theo đồng hồ chương trình, 0 giây GPU. Không tính thời gian xếp hàng.

# R29 · Phân bổ công suất theo ma trận phổ stereo

Không có đề cử. project29 trượt clip.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Bỏ từng bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép theo bản, seed 42. Tất cả nguồn có mặt ở điểm chính. Chỉ project29 được xét.

## Điểm phát triển

| Hệ | PQ | SSIM | KL × 1.000 | FAD | Trạng thái |
|---|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| b100k5 | 7,623453 | 0,792348 | 0,710782 | 0,074879 | đạt |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | clip |
| free29 | 7,614956 | 0,800952 | 0,719879 | 0,077458 | clip |
| flat29 | 7,626500 | 0,792449 | 0,706736 | 0,074418 | đạt |
| project29 | 7,619358 | 0,799349 | 0,699687 | 0,076020 | clip |

## So tại cùng PQ

Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.

| Nhóm | Hệ | ΔSSIM | KTC95 | Số lượt có hỗ trợ | Cận |
|---|---:|---:|---:|---:|---:|
| M1 | free29 | 0,028807 | [0,016814 … 0,120347] | 9823 | 0,014654 |
| M1 | flat29 | 0,071132 | [0,022184 … 0,157992] | 9155 | -2,000000 |
| M1 | project29 | 0,046585 | [0,020445 … 0,143581] | 9677 | -2,000000 |
| 190 hệ cũ | free29 | 0,002445 | [0,001507 … 0,004190] | 10000 | 0,001507 |
| 190 hệ cũ | flat29 | 0,003064 | [0,000336 … 0,007457] | 9996 | 0,000325 |
| 190 hệ cũ | project29 | 0,004008 | [0,002519 … 0,006458] | 10000 | 0,002519 |
| 192 đối chứng | project29 | 0,001639 | [0,000311 … 0,002902] | 10000 | 0,000311 |

## Từng thuộc tính

| Thuộc tính | Đoạn | Bản | Tỷ số | KTC95 | Đổi phía khi bỏ bản | Lượt không xác định |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,030949 | [-0,007580 … 0,071309] | 0 | 0 |
| boom | 12 | 12 | 0,014749 | [-0,007361 … 0,043186] | 0 | 0 |
| bright | 30 | 28 | 0,018746 | [-0,055425 … 0,090334] | 1 | 0 |
| clarity | 26 | 25 | -0,073766 | [-0,110722 … -0,029593] | 0 | 0 |
| clip | 96 | 63 | 0,189428 | [-0,038500 … 0,217440] | 1 | 0 |
| comp | 89 | 58 | -0,041132 | [-0,065195 … -0,019079] | 0 | 0 |
| dark | 29 | 21 | -0,006272 | [-0,021265 … 0,007603] | 0 | 0 |
| mic | 43 | 36 | 0,000501 | [-0,012843 … 0,034569] | 0 | 0 |
| mud | 28 | 22 | 0,003392 | [-0,007880 … 0,015549] | 0 | 0 |
| punch | 40 | 36 | -0,201132 | [-0,393014 … -0,047618] | 0 | 0 |
| stereo | 81 | 47 | 0,012987 | [-0,004541 … 0,028655] | 0 | 0 |
| vocal | 39 | 30 | -0,024373 | [-0,058705 … 0,009423] | 0 | 0 |
| volume | 25 | 24 | 0,000066 | [-0,001719 … 0,004605] | 0 | 0 |
| warm | 35 | 30 | -0,006783 | [-0,018106 … 0,005382] | 0 | 0 |
| xband | 66 | 49 | 0,005770 | [-0,007291 … 0,022969] | 0 | 0 |

## Phép so ghép

FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.

| Hiệu | Chỉ số | Điểm | Phân vị FAD | Tâm jackknife | KTC95 | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| free29 − A0 | pq | -0,031897 | — | — | [-0,065767 … -0,002321] | paired source BCa |
| free29 − A0 | ssim | 0,202839 | — | — | [0,189709 … 0,215910] | paired source BCa |
| free29 − A0 | kl1000 | -0,123803 | — | — | [-0,160199 … -0,084323] | paired source BCa |
| free29 − A0 | fad_clap | -0,055300 | [-0,075955 … -0,054019] | -0,040069 | [-0,052237 … -0,027901] | paired delete-group jackknife t |
| free29 − M0 | pq | 0,013866 | — | — | [0,004732 … 0,023668] | paired source BCa |
| free29 − M0 | ssim | 0,011874 | — | — | [0,010741 … 0,013015] | paired source BCa |
| free29 − M0 | kl1000 | -0,034910 | — | — | [-0,061945 … -0,009325] | paired source BCa |
| free29 − M0 | fad_clap | -0,001410 | [-0,003612 … 0,000303] | — | [-0,002911 … 0,001445] | paired source BCa |
| free29 − b100k5 | pq | -0,008498 | — | — | [-0,015514 … -0,002238] | paired source BCa |
| free29 − b100k5 | ssim | 0,008604 | — | — | [0,007617 … 0,009569] | paired source BCa |
| free29 − b100k5 | kl1000 | 0,009097 | — | — | [-0,009646 … 0,029770] | paired source BCa |
| free29 − b100k5 | fad_clap | 0,002579 | [0,001198 … 0,004415] | — | [0,001131 … 0,004319] | paired source BCa |
| free29 − h100k5 | pq | 0,002435 | — | — | [0,001550 … 0,003642] | paired source BCa |
| free29 − h100k5 | ssim | 0,000693 | — | — | [0,000566 … 0,000945] | paired source BCa |
| free29 − h100k5 | kl1000 | -0,001260 | — | — | [-0,003412 … 0,000306] | paired source BCa |
| free29 − h100k5 | fad_clap | -0,000458 | [-0,000925 … -0,000231] | — | [-0,000712 … -0,000095] | paired source BCa |
| free29 − flat29 | pq | -0,011544 | — | — | [-0,018322 … -0,005769] | paired source BCa |
| free29 − flat29 | ssim | 0,008503 | — | — | [0,007650 … 0,009396] | paired source BCa |
| free29 − flat29 | kl1000 | 0,013143 | — | — | [-0,002967 … 0,032546] | paired source BCa |
| free29 − flat29 | fad_clap | 0,003040 | [0,001714 … 0,004884] | — | [0,001584 … 0,004682] | paired source BCa |
| flat29 − A0 | pq | -0,020353 | — | — | [-0,053878 … 0,008287] | paired source BCa |
| flat29 − A0 | ssim | 0,194336 | — | — | [0,180829 … 0,207815] | paired source BCa |
| flat29 − A0 | kl1000 | -0,136946 | — | — | [-0,164042 … -0,110206] | paired source BCa |
| flat29 − A0 | fad_clap | -0,058340 | [-0,078496 … -0,057752] | -0,042950 | [-0,054254 … -0,031646] | paired delete-group jackknife t |
| flat29 − M0 | pq | 0,025411 | — | — | [0,020492 … 0,031685] | paired source BCa |
| flat29 − M0 | ssim | 0,003370 | — | — | [0,002755 … 0,004054] | paired source BCa |
| flat29 − M0 | kl1000 | -0,048053 | — | — | [-0,067038 … -0,029791] | paired source BCa |
| flat29 − M0 | fad_clap | -0,004450 | [-0,005931 … -0,003971] | -0,003588 | [-0,004431 … -0,002745] | paired delete-group jackknife t |
| flat29 − b100k5 | pq | 0,003046 | — | — | [0,001475 … 0,004875] | paired source BCa |
| flat29 − b100k5 | ssim | 0,000101 | — | — | [-0,000285 … 0,000313] | paired source BCa |
| flat29 − b100k5 | kl1000 | -0,004047 | — | — | [-0,013401 … 0,004987] | paired source BCa |
| flat29 − b100k5 | fad_clap | -0,000461 | [-0,000799 … -0,000183] | — | [-0,000727 … -0,000112] | paired source BCa |
| flat29 − h100k5 | pq | 0,013979 | — | — | [0,008327 … 0,020612] | paired source BCa |
| flat29 − h100k5 | ssim | -0,007810 | — | — | [-0,008744 … -0,006907] | paired source BCa |
| flat29 − h100k5 | kl1000 | -0,014403 | — | — | [-0,033739 … 0,001617] | paired source BCa |
| flat29 − h100k5 | fad_clap | -0,003498 | [-0,005506 … -0,002229] | — | [-0,005020 … -0,001921] | paired source BCa |
| flat29 − free29 | pq | 0,011544 | — | — | [0,005769 … 0,018322] | paired source BCa |
| flat29 − free29 | ssim | -0,008503 | — | — | [-0,009396 … -0,007650] | paired source BCa |
| flat29 − free29 | kl1000 | -0,013143 | — | — | [-0,032546 … 0,002967] | paired source BCa |
| flat29 − free29 | fad_clap | -0,003040 | [-0,004884 … -0,001714] | — | [-0,004682 … -0,001584] | paired source BCa |
| project29 − A0 | pq | -0,027495 | — | — | [-0,061295 … 0,002006] | paired source BCa |
| project29 − A0 | ssim | 0,201236 | — | — | [0,187914 … 0,214440] | paired source BCa |
| project29 − A0 | kl1000 | -0,143995 | — | — | [-0,174278 … -0,112724] | paired source BCa |
| project29 − A0 | fad_clap | -0,056738 | [-0,077233 … -0,055876] | -0,041313 | [-0,053090 … -0,029536] | paired delete-group jackknife t |
| project29 − M0 | pq | 0,018268 | — | — | [0,010977 … 0,026572] | paired source BCa |
| project29 − M0 | ssim | 0,010270 | — | — | [0,009214 … 0,011291] | paired source BCa |
| project29 − M0 | kl1000 | -0,055102 | — | — | [-0,077670 … -0,033641] | paired source BCa |
| project29 − M0 | fad_clap | -0,002848 | [-0,004855 … -0,001700] | — | [-0,003911 … -0,000546] | paired source BCa |
| project29 − b100k5 | pq | -0,004096 | — | — | [-0,008724 … 0,000692] | paired source BCa |
| project29 − b100k5 | ssim | 0,007001 | — | — | [0,006136 … 0,007825] | paired source BCa |
| project29 − b100k5 | kl1000 | -0,011095 | — | — | [-0,024884 … 0,003022] | paired source BCa |
| project29 − b100k5 | fad_clap | 0,001141 | [0,000009 … 0,002346] | — | [0,000147 … 0,002561] | paired source BCa |
| project29 − h100k5 | pq | 0,006837 | — | — | [0,004575 … 0,010114] | paired source BCa |
| project29 − h100k5 | ssim | -0,000910 | — | — | [-0,001414 … -0,000508] | paired source BCa |
| project29 − h100k5 | kl1000 | -0,021452 | — | — | [-0,035092 … -0,011341] | paired source BCa |
| project29 − h100k5 | fad_clap | -0,001896 | [-0,002910 … -0,001423] | — | [-0,002429 … -0,001115] | paired source BCa |
| project29 − free29 | pq | 0,004402 | — | — | [0,002060 … 0,007664] | paired source BCa |
| project29 − free29 | ssim | -0,001603 | — | — | [-0,002067 … -0,001309] | paired source BCa |
| project29 − free29 | kl1000 | -0,020192 | — | — | [-0,033747 … -0,010059] | paired source BCa |
| project29 − free29 | fad_clap | -0,001438 | [-0,002272 … -0,000996] | — | [-0,002001 … -0,000849] | paired source BCa |
| project29 − flat29 | pq | -0,007142 | — | — | [-0,011518 … -0,003082] | paired source BCa |
| project29 − flat29 | ssim | 0,006900 | — | — | [0,006166 … 0,007656] | paired source BCa |
| project29 − flat29 | kl1000 | -0,007049 | — | — | [-0,015269 … 0,002371] | paired source BCa |
| project29 − flat29 | fad_clap | 0,001602 | [0,000534 … 0,002788] | — | [0,000617 … 0,002904] | paired source BCa |

## Quan hệ giữa hai kênh

Khoảng cách so với nền đo thay đổi sau xuất. Sai số so với bản sạch trả lời câu hỏi riêng. Chỉ số trước tổng hợp và số mẫu vượt biên không tham gia cổng chọn.

| Hệ | Lệch trước | Lệch công suất | Đỉnh dB | Mẫu vượt biên | Đoạn bị ảnh hưởng | Cách nền sau xuất |
|---|---:|---:|---:|---:|---:|---:|
| free29 | 0,163187 | 0,000000 | 4,000000 | 951773 | 393 | 0,003293 |
| flat29 | 0,000000 | 0,000000 | 3,998920 | 949133 | 399 | 0,000185 |
| project29 | 0,000000 | 0,000000 | 4,000000 | 931616 | 394 | 0,000237 |

| project29 trừ | Chỉ số | Điểm | KTC95 | Min bỏ bản | Max bỏ bản |
|---|---:|---:|---:|---:|---:|
| b100k5 | covariance | -0,000013 | [-0,000023 … -0,000001] | -0,000016 | -0,000011 |
| b100k5 | width | -0,000803 | [-0,001332 … -0,000382] | -0,000872 | -0,000697 |
| free29 | covariance | 0,000300 | [0,000129 … 0,000463] | 0,000275 | 0,000330 |
| free29 | width | 0,001304 | [0,000705 … 0,001927] | 0,001205 | 0,001411 |
| free29 | drift | -0,003056 | [-0,003562 … -0,002638] | -0,003095 | -0,002962 |
| flat29 | covariance | -0,000011 | [-0,000021 … -0,000003] | -0,000013 | -0,000010 |
| flat29 | width | 0,000014 | [0,000006 … 0,000022] | 0,000012 | 0,000016 |
| flat29 | drift | 0,000052 | [0,000040 … 0,000067] | 0,000050 | 0,000055 |

7821 trên 13440 dải phải co phần biến thiên để giữ giới hạn. Cực tiểu, ba tứ phân vị và cực đại của hệ số co lần lượt là 0,000186, 0,789818, 0,974620, 1,000000, 1,000000.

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
| flat29 | pq | -0,069832 | [-0,106864 … -0,040255] |
| flat29 | ssim | 0,049760 | [0,042259 … 0,058134] |
| project29 | pq | -0,094581 | [-0,133524 … -0,061558] |
| project29 | ssim | 0,061016 | [0,053657 … 0,069262] |

## Thời lượng

Hai phiên riêng tư, 17635,643086 giây CPU theo đồng hồ chương trình, 0 giây GPU. Không tính thời gian xếp hàng.

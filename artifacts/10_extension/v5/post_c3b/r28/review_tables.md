# R28 · Chọn giữa hiệu chỉnh trung vị và khoảng theo thay đổi điều biến

Không có đề cử từ R28.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Từng lần bỏ bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép, seed 42. Cả hai chính sách dùng lại toàn bộ đoạn từ một trong hai đầu ra cố định. Chỉ rise28 được xét. Giữ đủ các bản ở điểm gốc.

## Mức điểm và các điều kiện

| Tên | PQ | SSIM | KL × 1000 | FAD | Trung vị | Khoảng | Bản dùng cả hai | Kiểm điểm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | — | — | — | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | — | — | — | bright, clip |
| X | 6,898225 | 0,771100 | 5,618356 | — | — | — | — | pq, kl, airy, boom, bright, clarity, clip, comp, dark, mic, mud, punch, stereo, vocal, volume, warm, xband |
| n100k5 | 7,592670 | 0,802954 | 0,791504 | 0,081633 | — | — | — | pq, airy, boom |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | — | — | — | clip |
| rise28 | 7,609811 | 0,800949 | 0,732562 | 0,077976 | 98 | 462 | 48 | clip |
| reverse28 | 7,595380 | 0,802263 | 0,780082 | 0,081436 | 462 | 98 | 48 | pq, airy, boom |

X có giá trị FAD đã kiểm ở [R25](../r25/result.json). Không chấm lại X.

## Chênh SSIM ở cùng mức PQ

| Nhóm | Tên | Chênh | Khoảng có điều kiện | Lượt khớp | Cận | Trái | Phải | Xác suất phải |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hai đầu ra R16 | rise28 | 0,000323 | [-0,000004 … 0,000635] | 9995 | -0,000007 | n100k5 | h100k5 | 0,863481 |
| Hai đầu ra R16 | reverse28 | -0,000323 | [-0,000635 … 0,000004] | 9995 | -0,000635 | n100k5 | h100k5 | 0,136519 |
| M1 | rise28 | 0,022346 | [0,013297 … 0,084663] | 9516 | -2,000000 | M0 | r0.25 | 0,632966 |
| M1 | reverse28 | — | [0,012760 … 0,043473] | 2151 | -2,000000 | — | — | — |
| Qua T cùng X | rise28 | 0,000261 | [-0,000262 … 0,000583] | 10000 | -0,000262 | h100k5 | time20 | 0,233382 |
| Qua T cùng X | reverse28 | -0,000457 | [-0,001548 … -0,000048] | 10000 | -0,001548 | f100k5 | time20 | 0,956583 |
| Quyết định | rise28 | 0,000261 | [-0,000267 … 0,000583] | 10000 | -0,000267 | h100k5 | time20 | 0,233382 |

Quyết định dùng 181 đối chứng gồm cả reverse28. Lượt không có điểm khớp nhận −2 trước khi lấy phân vị dưới cho quyết định. Thiếu đối chứng cùng PQ tại điểm thì không thể đề cử.

Phép chiếu theo R27 chỉ kiểm độ nhạy trên bảng này.

| Tọa độ | Mức cực đại | Có thể khớp | Luôn khớp | Cận dưới | Cận trên |
|---|---:|---:|---:|---:|---:|
| 362 | 3,335289 | True | True | -0,002471 | 0,001898 |

## So sánh ghép

FAD dùng embedding đã ghép theo từng quyết định. Hiệu hai khoảng cách gộp được tính trong từng lượt lấy mẫu. Trung tâm jackknife, nếu có, tách khỏi hiệu ở điểm gốc.

| Hiệu | Đại lượng | Điểm | Phân vị FAD | Tâm jackknife | Khoảng 95% | Cách tính |
|---|---:|---:|---:|---:|---:|---:|
| rise28 − A0 | pq | -0,037041 | — | — | [-0,071567 … -0,006765] | paired source BCa |
| rise28 − A0 | ssim | 0,202836 | — | — | [0,189719 … 0,215945] | paired source BCa |
| rise28 − A0 | kl1000 | -0,111120 | — | — | [-0,151077 … -0,068916] | paired source BCa |
| rise28 − A0 | fad_clap | -0,054782 | [-0,075470 … -0,053356] | -0,039631 | [-0,052163 … -0,027099] | paired delete-group jackknife t |
| rise28 − M0 | pq | 0,008722 | — | — | [-0,001075 … 0,018634] | paired source BCa |
| rise28 − M0 | ssim | 0,011871 | — | — | [0,010585 … 0,013138] | paired source BCa |
| rise28 − M0 | kl1000 | -0,022227 | — | — | [-0,053049 … 0,008608] | paired source BCa |
| rise28 − M0 | fad_clap | -0,000892 | [-0,003313 … 0,001110] | — | [-0,002608 … 0,002134] | paired source BCa |
| rise28 − n100k5 | pq | 0,017141 | — | — | [0,011224 … 0,024164] | paired source BCa |
| rise28 − n100k5 | ssim | -0,002004 | — | — | [-0,002667 … -0,001332] | paired source BCa |
| rise28 − n100k5 | kl1000 | -0,058943 | — | — | [-0,080689 … -0,041496] | paired source BCa |
| rise28 − n100k5 | fad_clap | -0,003657 | [-0,005870 … -0,003014] | -0,002514 | [-0,003719 … -0,001308] | paired delete-group jackknife t |
| rise28 − h100k5 | pq | -0,002710 | — | — | [-0,004638 … -0,001197] | paired source BCa |
| rise28 − h100k5 | ssim | 0,000690 | — | — | [0,000408 … 0,001040] | paired source BCa |
| rise28 − h100k5 | kl1000 | 0,011423 | — | — | [0,003342 … 0,022234] | paired source BCa |
| rise28 − h100k5 | fad_clap | 0,000060 | [-0,000401 … 0,000409] | — | [-0,000269 … 0,000536] | paired source BCa |
| rise28 − reverse28 | pq | 0,014431 | — | — | [0,008480 … 0,021379] | paired source BCa |
| rise28 − reverse28 | ssim | -0,001314 | — | — | [-0,002039 … -0,000606] | paired source BCa |
| rise28 − reverse28 | kl1000 | -0,047520 | — | — | [-0,070800 … -0,026929] | paired source BCa |
| rise28 − reverse28 | fad_clap | -0,003460 | [-0,005645 … -0,002986] | -0,002193 | [-0,003274 … -0,001113] | paired delete-group jackknife t |
| reverse28 − A0 | pq | -0,051472 | — | — | [-0,085393 … -0,021260] | paired source BCa |
| reverse28 − A0 | ssim | 0,204150 | — | — | [0,190809 … 0,217207] | paired source BCa |
| reverse28 − A0 | kl1000 | -0,063600 | — | — | [-0,111456 … -0,008976] | paired source BCa |
| reverse28 − A0 | fad_clap | -0,051322 | [-0,071650 … -0,048541] | -0,037438 | [-0,050530 … -0,024346] | paired delete-group jackknife t |
| reverse28 − M0 | pq | -0,005709 | — | — | [-0,020207 … 0,008020] | paired source BCa |
| reverse28 − M0 | ssim | 0,013184 | — | — | [0,011496 … 0,014797] | paired source BCa |
| reverse28 − M0 | kl1000 | 0,025293 | — | — | [-0,014622 … 0,066506] | paired source BCa |
| reverse28 − M0 | fad_clap | 0,002568 | [0,000215 … 0,006285] | — | [-0,000381 … 0,005328] | paired source BCa |
| reverse28 − n100k5 | pq | 0,002710 | — | — | [0,001197 … 0,004638] | paired source BCa |
| reverse28 − n100k5 | ssim | -0,000690 | — | — | [-0,001040 … -0,000408] | paired source BCa |
| reverse28 − n100k5 | kl1000 | -0,011423 | — | — | [-0,022234 … -0,003342] | paired source BCa |
| reverse28 − n100k5 | fad_clap | -0,000197 | [-0,000542 … 0,000285] | — | [-0,000700 … 0,000124] | paired source BCa |
| reverse28 − h100k5 | pq | -0,017141 | — | — | [-0,024164 … -0,011224] | paired source BCa |
| reverse28 − h100k5 | ssim | 0,002004 | — | — | [0,001332 … 0,002667] | paired source BCa |
| reverse28 − h100k5 | kl1000 | 0,058943 | — | — | [0,041496 … 0,080689] | paired source BCa |
| reverse28 − h100k5 | fad_clap | 0,003520 | [0,002910 … 0,005740] | 0,002346 | [0,001175 … 0,003517] | paired delete-group jackknife t |

## Thuộc tính của rise28

| Tên | Đoạn | Bản | Tỷ số | Khoảng 95% | Lượt thiếu | Đảo khi bỏ bản |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,025892 | [-0,020087 … 0,072166] | 0 | 0 |
| boom | 12 | 12 | 0,022863 | [-0,004521 … 0,054117] | 0 | 0 |
| bright | 30 | 28 | 0,019338 | [-0,072380 … 0,190522] | 0 | 1 |
| clarity | 26 | 25 | -0,079788 | [-0,114087 … -0,043649] | 0 | 0 |
| clip | 96 | 63 | 0,106087 | [-0,034576 … 0,122873] | 0 | 1 |
| comp | 89 | 58 | -0,043230 | [-0,070341 … -0,017827] | 0 | 0 |
| dark | 29 | 21 | -0,004570 | [-0,022859 … 0,015483] | 0 | 0 |
| mic | 43 | 36 | 0,000899 | [-0,012537 … 0,033277] | 0 | 0 |
| mud | 28 | 22 | 0,005523 | [-0,006906 … 0,017951] | 0 | 0 |
| punch | 40 | 36 | -0,188760 | [-0,382293 … -0,033623] | 0 | 0 |
| stereo | 81 | 47 | 0,012727 | [-0,005482 … 0,028675] | 0 | 0 |
| vocal | 39 | 30 | -0,026082 | [-0,058084 … 0,007989] | 0 | 0 |
| volume | 25 | 24 | 0,000186 | [-0,002260 … 0,006969] | 0 | 0 |
| warm | 35 | 30 | -0,009270 | [-0,021990 … 0,003674] | 0 | 0 |
| xband | 66 | 49 | 0,011000 | [-0,003689 … 0,029354] | 0 | 0 |

## Thuộc tính của reverse28

| Tên | Đoạn | Bản | Tỷ số | Khoảng 95% | Lượt thiếu | Đảo khi bỏ bản |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,202715 | [0,070711 … 0,368805] | 0 | 0 |
| boom | 12 | 12 | 0,059643 | [0,020053 … 0,100232] | 0 | 1 |
| bright | 30 | 28 | 0,042943 | [-0,051307 … 0,157395] | 0 | 4 |
| clarity | 26 | 25 | -0,034506 | [-0,091686 … 0,032851] | 0 | 0 |
| clip | 96 | 63 | -0,021892 | [-0,088912 … -0,005438] | 0 | 0 |
| comp | 89 | 58 | -0,044482 | [-0,081197 … -0,007987] | 0 | 0 |
| dark | 29 | 21 | -0,005385 | [-0,028898 … 0,015944] | 0 | 0 |
| mic | 43 | 36 | 0,009037 | [-0,006056 … 0,043503] | 0 | 0 |
| mud | 28 | 22 | 0,000017 | [-0,014924 … 0,014273] | 0 | 0 |
| punch | 40 | 36 | -0,169734 | [-0,363487 … -0,012609] | 0 | 0 |
| stereo | 81 | 47 | 0,009889 | [-0,008314 … 0,026262] | 0 | 0 |
| vocal | 39 | 30 | -0,030329 | [-0,069090 … 0,007564] | 0 | 0 |
| volume | 25 | 24 | -0,000169 | [-0,003182 … 0,004575] | 0 | 0 |
| warm | 35 | 30 | -0,000750 | [-0,015876 … 0,014558] | 0 | 0 |
| xband | 66 | 49 | 0,007407 | [-0,006795 … 0,023170] | 0 | 0 |

Chương trình CPU dùng 65,044301 giây. Giờ này không bao gồm chi phí dựng hai đầu ra cũ.

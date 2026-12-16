# R31 · Dự báo mức và chênh lệch có dấu trên lưới phổ

Không có đề cử. joint31 trượt clip, adjusted_lower.

[Giao thức](protocol.json) · [Kết quả](result.json) · [Biên nhận](receipts.json) · [Bỏ từng bản](omissions.csv)

80 bản, 560 đoạn, 10000 lượt ghép theo bản, seed 42. Tất cả nguồn có mặt ở điểm chính. Chỉ joint31 được xét.

## Điểm phát triển

| Hệ | PQ | SSIM | KL × 1.000 | FAD | Trạng thái |
|---|---:|---:|---:|---:|---:|
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| b100k5 | 7,623453 | 0,792348 | 0,710782 | 0,074879 | đạt |
| h100k5 | 7,612521 | 0,800259 | 0,721139 | 0,077916 | clip |
| local31 | 7,611784 | 0,799536 | 0,709219 | 0,077306 | clip |
| damp31 | 7,621949 | 0,794993 | 0,707585 | 0,075724 | clip |
| edge31 | 7,603107 | 0,800508 | 0,707496 | 0,078857 | clip |
| joint31 | 7,600244 | 0,802398 | 0,715050 | 0,079275 | clip |

## So tại cùng PQ

Khoảng chỉ dùng lượt có hỗ trợ. Cận quyết định thay lượt ngoài miền hỗ trợ bằng −2.

| Nhóm | Hệ | ΔSSIM | KTC95 | Số lượt có hỗ trợ | Cận |
|---|---:|---:|---:|---:|---:|
| M1 | local31 | 0,023302 | [0,013745 … 0,091783] | 9867 | 0,012543 |
| M1 | damp31 | 0,053638 | [0,019053 … 0,148298] | 9516 | -2,000000 |
| M1 | edge31 | 0,013853 | [0,011361 … 0,031002] | 7138 | -2,000000 |
| M1 | joint31 | — | [0,013107 … 0,036809] | 4329 | -2,000000 |
| 198 hệ cũ | local31 | -0,002120 | [-0,002884 … -0,001644] | 10000 | -0,002884 |
| 198 hệ cũ | damp31 | -0,001853 | [-0,004491 … 0,000100] | 10000 | -0,004491 |
| 198 hệ cũ | edge31 | -0,003073 | [-0,004385 … -0,002198] | 10000 | -0,004385 |
| 198 hệ cũ | joint31 | -0,001817 | [-0,002783 … -0,001111] | 10000 | -0,002783 |
| 201 đối chứng | joint31 | -0,001817 | [-0,002783 … -0,001111] | 10000 | -0,002783 |

## Từng thuộc tính

| Thuộc tính | Đoạn | Bản | Tỷ số | KTC95 | Đổi phía khi bỏ bản | Lượt không xác định |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,019116 | [-0,021194 … 0,053487] | 0 | 0 |
| boom | 12 | 12 | 0,011775 | [-0,009104 … 0,035060] | 0 | 0 |
| bright | 30 | 28 | 0,026393 | [-0,043045 … 0,092235] | 1 | 0 |
| clarity | 26 | 25 | -0,073364 | [-0,106219 … -0,039636] | 0 | 0 |
| clip | 96 | 63 | 0,376946 | [-0,038918 … 0,429507] | 1 | 0 |
| comp | 89 | 58 | -0,039372 | [-0,062325 … -0,018959] | 0 | 0 |
| dark | 29 | 21 | -0,007949 | [-0,019828 … 0,003304] | 0 | 0 |
| mic | 43 | 36 | 0,002175 | [-0,008648 … 0,035843] | 0 | 0 |
| mud | 28 | 22 | 0,007174 | [-0,002930 … 0,023102] | 0 | 0 |
| punch | 40 | 36 | -0,192525 | [-0,387786 … -0,036463] | 0 | 0 |
| stereo | 81 | 47 | 0,016076 | [-0,002304 … 0,032377] | 0 | 0 |
| vocal | 39 | 30 | -0,020307 | [-0,051694 … 0,011410] | 0 | 0 |
| volume | 25 | 24 | -0,000117 | [-0,002204 … 0,004113] | 0 | 0 |
| warm | 35 | 30 | -0,008353 | [-0,019268 … 0,002537] | 0 | 0 |
| xband | 66 | 49 | 0,008861 | [-0,004083 … 0,025210] | 0 | 0 |

## Phép so ghép

FAD được tính từ embedding gộp. Khoảng phân vị dùng hiệu trên từng lượt lấy mẫu.

| Hiệu | Chỉ số | Điểm | Phân vị FAD | Tâm jackknife | KTC95 | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| local31 − A0 | pq | -0,035069 | — | — | [-0,069008 … -0,005377] | paired source BCa |
| local31 − A0 | ssim | 0,201423 | — | — | [0,188264 … 0,214471] | paired source BCa |
| local31 − A0 | kl1000 | -0,134463 | — | — | [-0,166452 … -0,100537] | paired source BCa |
| local31 − A0 | fad_clap | -0,055451 | [-0,075959 … -0,054379] | -0,040209 | [-0,052405 … -0,028013] | paired delete-group jackknife t |
| local31 − M0 | pq | 0,010695 | — | — | [0,003123 … 0,019420] | paired source BCa |
| local31 − M0 | ssim | 0,010457 | — | — | [0,009443 … 0,011475] | paired source BCa |
| local31 − M0 | kl1000 | -0,045569 | — | — | [-0,067439 … -0,024003] | paired source BCa |
| local31 − M0 | fad_clap | -0,001561 | [-0,003556 … -0,000183] | — | [-0,002808 … 0,000801] | paired source BCa |
| local31 − b100k5 | pq | -0,011670 | — | — | [-0,017621 … -0,006328] | paired source BCa |
| local31 − b100k5 | ssim | 0,007188 | — | — | [0,006279 … 0,008089] | paired source BCa |
| local31 − b100k5 | kl1000 | -0,001563 | — | — | [-0,014987 … 0,013329] | paired source BCa |
| local31 − b100k5 | fad_clap | 0,002427 | [0,001238 … 0,003965] | — | [0,001161 … 0,003871] | paired source BCa |
| local31 − h100k5 | pq | -0,000737 | — | — | [-0,002461 … 0,001259] | paired source BCa |
| local31 − h100k5 | ssim | -0,000723 | — | — | [-0,000968 … -0,000422] | paired source BCa |
| local31 − h100k5 | kl1000 | -0,011919 | — | — | [-0,021124 … -0,004155] | paired source BCa |
| local31 − h100k5 | fad_clap | -0,000609 | [-0,001214 … -0,000301] | — | [-0,000954 … -0,000099] | paired source BCa |
| local31 − damp31 | pq | -0,010165 | — | — | [-0,014191 … -0,007410] | paired source BCa |
| local31 − damp31 | ssim | 0,004544 | — | — | [0,004085 … 0,005031] | paired source BCa |
| local31 − damp31 | kl1000 | 0,001635 | — | — | [-0,004539 … 0,009269] | paired source BCa |
| local31 − damp31 | fad_clap | 0,001582 | [0,000883 … 0,002233] | — | [0,000978 … 0,002368] | paired source BCa |
| local31 − edge31 | pq | 0,008677 | — | — | [0,006368 … 0,011570] | paired source BCa |
| local31 − edge31 | ssim | -0,000972 | — | — | [-0,001234 … -0,000739] | paired source BCa |
| local31 − edge31 | kl1000 | 0,001724 | — | — | [-0,006466 … 0,009822] | paired source BCa |
| local31 − edge31 | fad_clap | -0,001550 | [-0,002196 … -0,001095] | — | [-0,002020 … -0,000940] | paired source BCa |
| damp31 − A0 | pq | -0,024904 | — | — | [-0,058937 … 0,004384] | paired source BCa |
| damp31 − A0 | ssim | 0,196879 | — | — | [0,183535 … 0,210074] | paired source BCa |
| damp31 − A0 | kl1000 | -0,136097 | — | — | [-0,164820 … -0,106025] | paired source BCa |
| damp31 − A0 | fad_clap | -0,057033 | [-0,077219 … -0,056035] | -0,041905 | [-0,053615 … -0,030195] | paired delete-group jackknife t |
| damp31 − M0 | pq | 0,020860 | — | — | [0,015109 … 0,027921] | paired source BCa |
| damp31 − M0 | ssim | 0,005914 | — | — | [0,005247 … 0,006586] | paired source BCa |
| damp31 − M0 | kl1000 | -0,047204 | — | — | [-0,064805 … -0,028932] | paired source BCa |
| damp31 − M0 | fad_clap | -0,003144 | [-0,004723 … -0,002192] | — | [-0,004041 … -0,001430] | paired source BCa |
| damp31 − b100k5 | pq | -0,001505 | — | — | [-0,004456 … 0,001723] | paired source BCa |
| damp31 − b100k5 | ssim | 0,002644 | — | — | [0,002148 … 0,003099] | paired source BCa |
| damp31 − b100k5 | kl1000 | -0,003198 | — | — | [-0,011929 … 0,006085] | paired source BCa |
| damp31 − b100k5 | fad_clap | 0,000845 | [0,000185 … 0,001845] | — | [0,000026 … 0,001609] | paired source BCa |
| damp31 − h100k5 | pq | 0,009428 | — | — | [0,005703 … 0,014268] | paired source BCa |
| damp31 − h100k5 | ssim | -0,005266 | — | — | [-0,005857 … -0,004647] | paired source BCa |
| damp31 − h100k5 | kl1000 | -0,013554 | — | — | [-0,027661 … -0,000908] | paired source BCa |
| damp31 − h100k5 | fad_clap | -0,002191 | [-0,003334 … -0,001331] | — | [-0,003169 … -0,001218] | paired source BCa |
| damp31 − local31 | pq | 0,010165 | — | — | [0,007410 … 0,014191] | paired source BCa |
| damp31 − local31 | ssim | -0,004544 | — | — | [-0,005031 … -0,004085] | paired source BCa |
| damp31 − local31 | kl1000 | -0,001635 | — | — | [-0,009269 … 0,004539] | paired source BCa |
| damp31 − local31 | fad_clap | -0,001582 | [-0,002233 … -0,000883] | — | [-0,002368 … -0,000978] | paired source BCa |
| damp31 − edge31 | pq | 0,018842 | — | — | [0,015260 … 0,023792] | paired source BCa |
| damp31 − edge31 | ssim | -0,005515 | — | — | [-0,006058 … -0,004997] | paired source BCa |
| damp31 − edge31 | kl1000 | 0,000089 | — | — | [-0,007546 … 0,007777] | paired source BCa |
| damp31 − edge31 | fad_clap | -0,003132 | [-0,004053 … -0,002338] | — | [-0,003961 … -0,002257] | paired source BCa |
| edge31 − A0 | pq | -0,043745 | — | — | [-0,078155 … -0,014557] | paired source BCa |
| edge31 − A0 | ssim | 0,202395 | — | — | [0,189297 … 0,215443] | paired source BCa |
| edge31 − A0 | kl1000 | -0,136186 | — | — | [-0,165139 … -0,105728] | paired source BCa |
| edge31 − A0 | fad_clap | -0,053901 | [-0,074381 … -0,052626] | -0,038795 | [-0,050978 … -0,026612] | paired delete-group jackknife t |
| edge31 − M0 | pq | 0,002018 | — | — | [-0,004768 … 0,009591] | paired source BCa |
| edge31 − M0 | ssim | 0,011429 | — | — | [0,010417 … 0,012448] | paired source BCa |
| edge31 − M0 | kl1000 | -0,047293 | — | — | [-0,066544 … -0,029516] | paired source BCa |
| edge31 − M0 | fad_clap | -0,000011 | [-0,001818 … 0,001348] | — | [-0,001248 … 0,002107] | paired source BCa |
| edge31 − b100k5 | pq | -0,020346 | — | — | [-0,026179 … -0,015371] | paired source BCa |
| edge31 − b100k5 | ssim | 0,008160 | — | — | [0,007277 … 0,009060] | paired source BCa |
| edge31 − b100k5 | kl1000 | -0,003287 | — | — | [-0,013129 … 0,007080] | paired source BCa |
| edge31 − b100k5 | fad_clap | 0,003978 | [0,002860 … 0,005563] | — | [0,002654 … 0,005265] | paired source BCa |
| edge31 − h100k5 | pq | -0,009414 | — | — | [-0,012854 … -0,006212] | paired source BCa |
| edge31 − h100k5 | ssim | 0,000249 | — | — | [-0,000067 … 0,000720] | paired source BCa |
| edge31 − h100k5 | kl1000 | -0,013643 | — | — | [-0,026446 … -0,002295] | paired source BCa |
| edge31 − h100k5 | fad_clap | 0,000941 | [0,000188 … 0,001605] | — | [0,000248 … 0,001651] | paired source BCa |
| edge31 − local31 | pq | -0,008677 | — | — | [-0,011570 … -0,006368] | paired source BCa |
| edge31 − local31 | ssim | 0,000972 | — | — | [0,000739 … 0,001234] | paired source BCa |
| edge31 − local31 | kl1000 | -0,001724 | — | — | [-0,009822 … 0,006466] | paired source BCa |
| edge31 − local31 | fad_clap | 0,001550 | [0,001095 … 0,002196] | — | [0,000940 … 0,002020] | paired source BCa |
| edge31 − damp31 | pq | -0,018842 | — | — | [-0,023792 … -0,015260] | paired source BCa |
| edge31 − damp31 | ssim | 0,005515 | — | — | [0,004997 … 0,006058] | paired source BCa |
| edge31 − damp31 | kl1000 | -0,000089 | — | — | [-0,007777 … 0,007546] | paired source BCa |
| edge31 − damp31 | fad_clap | 0,003132 | [0,002338 … 0,004053] | — | [0,002257 … 0,003961] | paired source BCa |
| joint31 − A0 | pq | -0,046608 | — | — | [-0,080845 … -0,016464] | paired source BCa |
| joint31 − A0 | ssim | 0,204285 | — | — | [0,191138 … 0,217268] | paired source BCa |
| joint31 − A0 | kl1000 | -0,128632 | — | — | [-0,162802 … -0,091246] | paired source BCa |
| joint31 − A0 | fad_clap | -0,053483 | [-0,074079 … -0,051881] | -0,038460 | [-0,050982 … -0,025938] | paired delete-group jackknife t |
| joint31 − M0 | pq | -0,000845 | — | — | [-0,010108 … 0,009000] | paired source BCa |
| joint31 − M0 | ssim | 0,013320 | — | — | [0,012109 … 0,014537] | paired source BCa |
| joint31 − M0 | kl1000 | -0,039738 | — | — | [-0,064454 … -0,015378] | paired source BCa |
| joint31 − M0 | fad_clap | 0,000407 | [-0,001736 … 0,002398] | — | [-0,001249 … 0,003250] | paired source BCa |
| joint31 − b100k5 | pq | -0,023209 | — | — | [-0,031473 … -0,016168] | paired source BCa |
| joint31 − b100k5 | ssim | 0,010050 | — | — | [0,008950 … 0,011154] | paired source BCa |
| joint31 − b100k5 | kl1000 | 0,004268 | — | — | [-0,012060 … 0,023064] | paired source BCa |
| joint31 − b100k5 | fad_clap | 0,004396 | [0,002910 … 0,006638] | — | [0,002658 … 0,006201] | paired source BCa |
| joint31 − h100k5 | pq | -0,012277 | — | — | [-0,015190 … -0,010202] | paired source BCa |
| joint31 − h100k5 | ssim | 0,002139 | — | — | [0,001833 … 0,002510] | paired source BCa |
| joint31 − h100k5 | kl1000 | -0,006088 | — | — | [-0,012936 … -0,000137] | paired source BCa |
| joint31 − h100k5 | fad_clap | 0,001359 | [0,000933 … 0,001887] | — | [0,000906 … 0,001851] | paired source BCa |
| joint31 − local31 | pq | -0,011540 | — | — | [-0,014412 … -0,009147] | paired source BCa |
| joint31 − local31 | ssim | 0,002862 | — | — | [0,002603 … 0,003129] | paired source BCa |
| joint31 − local31 | kl1000 | 0,005831 | — | — | [0,000993 … 0,011253] | paired source BCa |
| joint31 − local31 | fad_clap | 0,001968 | [0,001499 … 0,002826] | — | [0,001272 … 0,002508] | paired source BCa |
| joint31 − damp31 | pq | -0,021705 | — | — | [-0,028260 … -0,016893] | paired source BCa |
| joint31 − damp31 | ssim | 0,007406 | — | — | [0,006718 … 0,008102] | paired source BCa |
| joint31 − damp31 | kl1000 | 0,007466 | — | — | [-0,002671 … 0,019824] | paired source BCa |
| joint31 − damp31 | fad_clap | 0,003550 | [0,002517 … 0,004938] | — | [0,002399 … 0,004769] | paired source BCa |
| joint31 − edge31 | pq | -0,002863 | — | — | [-0,005740 … -0,000144] | paired source BCa |
| joint31 − edge31 | ssim | 0,001891 | — | — | [0,001604 … 0,002146] | paired source BCa |
| joint31 − edge31 | kl1000 | 0,007554 | — | — | [-0,001232 … 0,018074] | paired source BCa |
| joint31 − edge31 | fad_clap | 0,000418 | [-0,000154 … 0,001211] | — | [-0,000209 … 0,001137] | paired source BCa |

## Kiểm phép tích hợp mức và sai phân

Trị cực đại và số ô vượt giới hạn tính trên lệnh trước khi giới hạn, làm trơn và chuẩn hóa. Hệ chỉ dùng mức trực tiếp không giải hệ phương trình. Các con số này chỉ giúp kiểm cơ chế.

| Hệ | Phần dư lớn nhất | Đỉnh dB | RMS trung bình | Số ô vượt 4 dB | Số ô |
|---|---:|---:|---:|---:|---:|
| damp31 | 1.465e-14 | 3,999019 | 0,519963 | 0 | 92503040 |
| edge31 | 2.309e-14 | 9,401910 | 0,780259 | 366457 | 92503040 |
| joint31 | 3.02e-14 | 12,213014 | 1,122829 | 2283774 | 92503040 |
| local31 | 0 | 4,000000 | 0,906895 | 0 | 92503040 |

RMS trung bình của chênh lệch giữa hai đường đi quanh một ô trước khi giải là 0,538697 dB. Độ lệch RMS lớn nhất giữa hai phiên dựng trên cùng đoạn là 0 dB. Đây là phép kiểm trên yêu cầu đầu vào chung. Chỉ hai hệ có sử dụng sai phân khi tổng hợp.

## Học trên tập train

Một khởi tạo, 26457 tham số, 10 epoch, 2100 bước. Kiểm đủ 2940 đoạn của 420 bản thu. [Biên nhận học](training.json).

| Epoch | Mức | Sai phân dải | Sai phân thời gian |
|---|---:|---:|---:|
| 1 | 1,278067 | 1,072227 | 0,415445 |
| 2 | 1,163797 | 0,886272 | 0,396460 |
| 3 | 1,128870 | 0,856136 | 0,394114 |
| 4 | 1,096548 | 0,844915 | 0,389841 |
| 5 | 1,071489 | 0,836709 | 0,375775 |
| 6 | 1,058792 | 0,830816 | 0,359307 |
| 7 | 1,048542 | 0,825401 | 0,351218 |
| 8 | 1,043052 | 0,821784 | 0,347372 |
| 9 | 1,039274 | 0,819507 | 0,345095 |
| 10 | 1,036851 | 0,817810 | 0,343690 |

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
| local31 | pq | -0,104512 | [-0,143402 … -0,070500] |
| local31 | ssim | 0,062777 | [0,055612 … 0,070808] |
| damp31 | pq | -0,076537 | [-0,114716 … -0,046041] |
| damp31 | ssim | 0,054863 | [0,047523 … 0,063073] |
| edge31 | pq | -0,121473 | [-0,160464 … -0,087902] |
| edge31 | ssim | 0,064007 | [0,056822 … 0,071940] |
| joint31 | pq | -0,132651 | [-0,173352 … -0,095582] |
| joint31 | ssim | 0,066779 | [0,059528 … 0,074797] |

## Thời lượng

Bốn phiên riêng tư, 20591,809720 giây CPU theo đồng hồ chương trình, 514.361638011 giây GPU. Không tính thời gian xếp hàng.

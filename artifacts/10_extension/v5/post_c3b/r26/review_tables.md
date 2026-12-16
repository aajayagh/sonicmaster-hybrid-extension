# R26 · Trực tiếp từ dạng sóng và hai cách phối

Không có đề cử từ R26.

[Đăng ký](protocol.json) · [Học](training.json) · [Biên nhận](receipts.json) · [Số gốc](result.json) · [Từng lần bỏ bản thu](omissions.csv)

560 đoạn, 80 bản thu, 10000 lượt ghép theo bản, seed 42. Dữ liệu phát triển đã xem. Giữ mọi bản thu. Không thay đổi thứ tự ưu tiên P và R23.

## Điểm trực tiếp

| Hệ | PQ | SSIM | KL × 1000 | FAD | Kiểm tuyệt đối |
|---|---:|---:|---:|---:|---:|
| X | 6,898225 | 0,771100 | 5,618356 | — | pq, kl, airy, boom, bright, clarity, clip, comp, dark, mic, mud, punch, stereo, vocal, volume, warm, xband |
| A0 | 7,646852 | 0,598113 | 0,843682 | 0,132758 | ssim |
| M0 | 7,601089 | 0,789079 | 0,754789 | 0,078868 | bright, clip |
| direct26 | 6,882989 | 0,760606 | 5,601495 | 0,226710 | pq, kl, airy, boom, bright, clarity, clip, comp, dark, mic, mud, punch, stereo, vocal, volume, warm, xband |
| linear26 | 7,366577 | 0,710300 | 1,740299 | 0,135706 | pq, ssim, kl, airy, boom, bright, clarity, clip, dark, mic, mud, stereo, vocal, warm, xband |
| blend26 | 7,353156 | 0,716541 | 1,771591 | 0,142394 | pq, ssim, kl, airy, boom, bright, clarity, clip, dark, mic, mud, stereo, vocal, warm, xband |

X là đầu vào suy hao. X có FAD trong [R25](../r25/result.json), không tính lại ở R26. direct26 dùng X, linear26 phối X với teacher. blend26 thay X bằng dự đoán direct26 trong cùng quy tắc phối.

## Cùng PQ

M1 dùng các mức cố định. T và X dùng tập đối chứng qua R20 cộng X. Chỉ hàng quyết định dùng đủ 182 đối chứng, gồm cả direct26 và linear26. Khoảng có điều kiện chỉ gồm lượt được hỗ trợ. Cận dùng giá trị phạt cho cả lượt thiếu. Dấu — biểu thị không xác định hoặc không áp dụng.

| Tập · hệ | Cặp | Xác suất phải | Hiệu SSIM | Khoảng 95% | Số lượt | Cận |
|---|---:|---:|---:|---:|---:|---:|
| M1 · direct26 | — | — | — | — | 0 | -2,000000 |
| M1 · linear26 | — | — | — | — | 0 | -2,000000 |
| M1 · blend26 | — | — | — | — | 0 | -2,000000 |
| T và X · direct26 | — | — | — | [-0,012645 … -0,005316] | 58 | -2,000000 |
| T và X · linear26 | direct18 / f100k5 | 0,412646 | -0,110502 | [-0,118246 … -0,102961] | 10000 | -0,118246 |
| T và X · blend26 | direct18 / f100k5 | 0,338966 | -0,104811 | [-0,112040 … -0,097870] | 10000 | -0,112040 |
| Quyết định · blend26 | direct18 / f100k5 | 0,338966 | -0,104811 | [-0,112040 … -0,097870] | 10000 | -0,112040 |

## So trực tiếp từng cặp

Chỉ cột FAD có thêm khoảng phân vị của hiệu gộp. Khi dùng phương án dự phòng jackknife, khoảng cuối gắn với tâm jackknife. Các khoảng còn lại là BCa. Không gán bằng chứng nghe từ chỉ số.

| Cặp | Chỉ số | Hiệu | Phân vị 95% | Tâm jackknife | Khoảng 95% | Phương pháp |
|---|---:|---:|---:|---:|---:|---:|
| direct26 − A0 | pq | -0,763863 | — | — | [-0,854669 … -0,677846] | paired source BCa |
| direct26 − A0 | ssim | 0,162493 | — | — | [0,145033 … 0,179274] | paired source BCa |
| direct26 − A0 | kl1000 | 4,757813 | — | — | [4,296586 … 5,281653] | paired source BCa |
| direct26 − A0 | fad_clap | 0,093952 | [0,077275 … 0,133199] | — | [0,059764 … 0,110648] | paired source BCa |
| direct26 − M0 | pq | -0,718100 | — | — | [-0,798127 … -0,647784] | paired source BCa |
| direct26 − M0 | ssim | -0,028472 | — | — | [-0,035834 … -0,021896] | paired source BCa |
| direct26 − M0 | kl1000 | 4,846707 | — | — | [4,391997 … 5,364147] | paired source BCa |
| direct26 − M0 | fad_clap | 0,147842 | [0,145980 … 0,190623] | 0,114006 | [0,089690 … 0,138322] | paired delete-group jackknife t |
| direct26 − linear26 | pq | -0,483587 | — | — | [-0,549537 … -0,424414] | paired source BCa |
| direct26 − linear26 | ssim | 0,050306 | — | — | [0,038664 … 0,061065] | paired source BCa |
| direct26 − linear26 | kl1000 | 3,861197 | — | — | [3,489139 … 4,287985] | paired source BCa |
| direct26 − linear26 | fad_clap | 0,091004 | [0,082534 … 0,122879] | 0,072274 | [0,051169 … 0,093379] | paired delete-group jackknife t |
| linear26 − A0 | pq | -0,280276 | — | — | [-0,325062 … -0,240649] | paired source BCa |
| linear26 − A0 | ssim | 0,112187 | — | — | [0,104501 … 0,120398] | paired source BCa |
| linear26 − A0 | kl1000 | 0,896617 | — | — | [0,784201 … 1,026985] | paired source BCa |
| linear26 − A0 | fad_clap | 0,002949 | [-0,008874 … 0,014943] | — | [-0,008993 … 0,014897] | paired source BCa |
| linear26 − M0 | pq | -0,234513 | — | — | [-0,270917 … -0,200304] | paired source BCa |
| linear26 − M0 | ssim | -0,078778 | — | — | [-0,087434 … -0,070423] | paired source BCa |
| linear26 − M0 | kl1000 | 0,985510 | — | — | [0,876337 … 1,113827] | paired source BCa |
| linear26 − M0 | fad_clap | 0,056838 | [0,058119 … 0,073875] | 0,041732 | [0,033704 … 0,049761] | paired delete-group jackknife t |
| linear26 − direct26 | pq | 0,483587 | — | — | [0,424414 … 0,549537] | paired source BCa |
| linear26 − direct26 | ssim | -0,050306 | — | — | [-0,061065 … -0,038664] | paired source BCa |
| linear26 − direct26 | kl1000 | -3,861197 | — | — | [-4,287985 … -3,489139] | paired source BCa |
| linear26 − direct26 | fad_clap | -0,091004 | [-0,122879 … -0,082534] | -0,072274 | [-0,093379 … -0,051169] | paired delete-group jackknife t |
| blend26 − A0 | pq | -0,293697 | — | — | [-0,338407 … -0,251945] | paired source BCa |
| blend26 − A0 | ssim | 0,118428 | — | — | [0,109151 … 0,127932] | paired source BCa |
| blend26 − A0 | kl1000 | 0,927909 | — | — | [0,806441 … 1,065327] | paired source BCa |
| blend26 − A0 | fad_clap | 0,009637 | [-0,003683 … 0,026228] | — | [-0,005360 … 0,023901] | paired source BCa |
| blend26 − M0 | pq | -0,247933 | — | — | [-0,286539 … -0,211953] | paired source BCa |
| blend26 − M0 | ssim | -0,072538 | — | — | [-0,080552 … -0,065067] | paired source BCa |
| blend26 − M0 | kl1000 | 1,016802 | — | — | [0,901225 … 1,150585] | paired source BCa |
| blend26 − M0 | fad_clap | 0,063527 | [0,062371 … 0,086760] | 0,046421 | [0,034186 … 0,058656] | paired delete-group jackknife t |
| blend26 − direct26 | pq | 0,470167 | — | — | [0,415023 … 0,532995] | paired source BCa |
| blend26 − direct26 | ssim | -0,044065 | — | — | [-0,053814 … -0,034466] | paired source BCa |
| blend26 − direct26 | kl1000 | -3,829905 | — | — | [-4,250684 … -3,462382] | paired source BCa |
| blend26 − direct26 | fad_clap | -0,084315 | [-0,112271 … -0,076684] | -0,067585 | [-0,087511 … -0,047659] | paired delete-group jackknife t |
| blend26 − linear26 | pq | -0,013421 | — | — | [-0,022249 … -0,005328] | paired source BCa |
| blend26 − linear26 | ssim | 0,006241 | — | — | [0,003412 … 0,008566] | paired source BCa |
| blend26 − linear26 | kl1000 | 0,031292 | — | — | [0,000900 … 0,060726] | paired source BCa |
| blend26 − linear26 | fad_clap | 0,006688 | [0,000320 … 0,017913] | — | [0,000241 … 0,017590] | paired source BCa |

## Thuộc tính của direct26

| Tên | Đoạn | Bản | Tỷ số | Khoảng 95% | Lượt thiếu | Đảo khi bỏ nguồn |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,341943 | [-0,259680 … 0,571701] | 0 | 0 |
| boom | 12 | 12 | 0,794046 | [0,707357 … 0,856701] | 0 | 0 |
| bright | 30 | 28 | 0,366094 | [0,275881 … 0,466758] | 0 | 0 |
| clarity | 26 | 25 | 0,504738 | [0,405297 … 0,598496] | 0 | 0 |
| clip | 96 | 63 | 1,044260 | [0,936356 … 1,912762] | 0 | 0 |
| comp | 89 | 58 | 0,620004 | [0,481175 … 0,723384] | 0 | 0 |
| dark | 29 | 21 | 1,442618 | [1,273803 … 1,593559] | 0 | 0 |
| mic | 43 | 36 | 1,237810 | [1,125698 … 1,375635] | 0 | 0 |
| mud | 28 | 22 | 0,811988 | [0,780148 … 0,851824] | 0 | 0 |
| punch | 40 | 36 | 0,332972 | [0,143660 … 0,514973] | 0 | 0 |
| stereo | 81 | 47 | 0,720686 | [0,656031 … 0,770253] | 0 | 0 |
| vocal | 39 | 30 | 0,746813 | [0,670248 … 0,806849] | 0 | 0 |
| volume | 25 | 24 | 0,791171 | [0,724373 … 0,838574] | 0 | 0 |
| warm | 35 | 30 | 0,931816 | [0,873742 … 0,982109] | 0 | 0 |
| xband | 66 | 49 | 0,948197 | [0,868356 … 1,012819] | 0 | 0 |

## Thuộc tính của linear26

| Tên | Đoạn | Bản | Tỷ số | Khoảng 95% | Lượt thiếu | Đảo khi bỏ nguồn |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,335656 | [0,021994 … 0,484024] | 0 | 0 |
| boom | 12 | 12 | 0,404633 | [0,352794 … 0,446845] | 0 | 0 |
| bright | 30 | 28 | 0,412396 | [0,321264 … 0,527997] | 0 | 0 |
| clarity | 26 | 25 | 0,374731 | [0,251299 … 0,474844] | 0 | 0 |
| clip | 96 | 63 | 0,382248 | [0,327217 … 0,468771] | 0 | 0 |
| comp | 89 | 58 | -0,063373 | [-0,116691 … -0,001562] | 0 | 0 |
| dark | 29 | 21 | 0,120757 | [0,064051 … 0,150659] | 0 | 0 |
| mic | 43 | 36 | 0,254705 | [0,179902 … 0,316865] | 0 | 0 |
| mud | 28 | 22 | 0,466997 | [0,398558 … 0,496912] | 0 | 0 |
| punch | 40 | 36 | -0,091152 | [-0,272179 … 0,087862] | 0 | 0 |
| stereo | 81 | 47 | 0,297199 | [0,251496 … 0,328946] | 0 | 0 |
| vocal | 39 | 30 | 0,400846 | [0,310502 … 0,472374] | 0 | 0 |
| volume | 25 | 24 | 0,000996 | [-0,001104 … 0,004001] | 0 | 0 |
| warm | 35 | 30 | 0,332010 | [0,258290 … 0,382983] | 0 | 0 |
| xband | 66 | 49 | 0,265854 | [0,194863 … 0,323426] | 0 | 0 |

## Thuộc tính của blend26

| Tên | Đoạn | Bản | Tỷ số | Khoảng 95% | Lượt thiếu | Đảo khi bỏ nguồn |
|---|---:|---:|---:|---:|---:|---:|
| airy | 27 | 26 | 0,306629 | [0,056317 … 0,446968] | 0 | 0 |
| boom | 12 | 12 | 0,384539 | [0,321772 … 0,430278] | 0 | 0 |
| bright | 30 | 28 | 0,346044 | [0,263912 … 0,443250] | 0 | 0 |
| clarity | 26 | 25 | 0,333497 | [0,198568 … 0,422820] | 0 | 0 |
| clip | 96 | 63 | 0,875990 | [0,559839 … 0,914649] | 0 | 0 |
| comp | 89 | 58 | -0,076134 | [-0,133755 … -0,009626] | 0 | 0 |
| dark | 29 | 21 | 0,269200 | [0,210435 … 0,316719] | 0 | 0 |
| mic | 43 | 36 | 0,277710 | [0,203336 … 0,335848] | 0 | 0 |
| mud | 28 | 22 | 0,392028 | [0,335674 … 0,426287] | 0 | 0 |
| punch | 40 | 36 | -0,081305 | [-0,281731 … 0,115737] | 0 | 0 |
| stereo | 81 | 47 | 0,292160 | [0,245908 … 0,324052] | 0 | 0 |
| vocal | 39 | 30 | 0,368879 | [0,273833 … 0,446500] | 0 | 0 |
| volume | 25 | 24 | -0,000479 | [-0,003834 … 0,002126] | 0 | 0 |
| warm | 35 | 30 | 0,362360 | [0,291445 … 0,414135] | 0 | 0 |
| xband | 66 | 49 | 0,259738 | [0,190952 … 0,313140] | 0 | 0 |

## Thời gian trong worker

Các đồng hồ không tính thời gian chờ, cài máy hoặc chi phí tạo teacher. Ba hệ dùng chung một lần kết xuất.

| Vai trò | Thiết bị | Giây |
|---|---:|---:|
| fit | GPU | 906,384772 |
| render | CPU | 10599,003084 |
| summary | CPU | 88,570628 |

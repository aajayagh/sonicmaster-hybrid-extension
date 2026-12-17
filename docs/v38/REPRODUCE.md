# Tái tạo bằng chứng V38

## Phạm vi

Bản [main.pdf](paper/main.pdf) và [phụ lục](paper/supplement.pdf) trình bày 45 ứng viên qua 19 vòng đã xét, gồm R21, R23, R26, R28, R29, R31, R32 và R34 cùng các chẩn đoán R19, R22, R24, R25, R27, R30 và R33. R12 dừng ở cổng kỹ thuật. [Bản đồ số](paper/SOURCE_MAP.md) ghim tệp, commit và SHA-256. Không có điểm Official Test.

## Đọc lại từ Git

Ở thư mục gốc của bản checkout đầy đủ có lịch sử Git, chạy bằng Python 3.11 trở lên. Bộ sinh định dạng lại giá trị đã có. Không chạy mô hình, đo tín hiệu hay ước lượng lại thống kê ở máy điều phối.

```sh
python3 -B -S -m scripts.v38.evidence_links
python3 -B -S -m unittest scripts.v38.test_evidence
python3 -B -S -m scripts.v38.make_tables --through r33 --followups-through r34 --check
```

Lệnh đầu kiểm từng liên kết Markdown nội bộ của V38 trong Git và đối chiếu ba yếu tố cho từng hàng của bản đồ số liệu gồm đường dẫn, commit tổ tiên và SHA-256. Tùy chọn --worktree kiểm các chỉnh sửa tại những tệp đã được theo dõi. Mục tiêu của liên kết và dữ liệu trong bản đồ vẫn phải có trong HEAD. Phép kiểm không xác minh URL ngoài hoặc nội dung khoa học. Các kiểm thử độc lập xác minh đường dẫn hợp lệ, đường dẫn không thể dùng ngoài máy, biên nhận có mã kết quả bị đổi và thiếu dòng LEASE. Các trường hợp lỗi được mô phỏng trong bộ nhớ, không chỉnh bằng chứng. Bỏ cờ --check của lệnh make_tables để tạo lại thư mục generated trong bản làm việc được phép. Trình sinh bác bỏ kết quả chưa commit, sai mã băm, thay đổi trường mẫu, kỹ thuật không qua hoặc thiếu biên nhận được ghim. Trong tệp CSV ẩn danh, cột role tách ứng viên và đối chứng. Các ô so khớp để trống ở đối chứng. Các khoảng conditional chỉ tính trên miền có giao. Các giá trị omitted không thay thế kết quả đầy đủ.

## Dựng bản nội bộ

Dùng bản checkout đầy đủ nhánh codex/v5-plan, Python 3.11 trở lên, Git, TeX Live 2026 với pdflatex và bibtex, cùng Poppler. Không cần Kaggle, tài khoản, Python bên thứ ba hoặc dữ liệu nội bộ để kiểm bảng và dựng bản thảo. Lệnh paper_deps cần mạng khi chưa có tệp phụ thuộc. Dùng tên bản dựng chưa tồn tại. Không đưa thư mục làm việc vào phụ lục.

```sh
python3 -B -S -m scripts.v38.paper_deps
python3 -B -S -m scripts.v38.build_paper --through r33 --followups-through r34 --tag verify-moment-01 --isolated
python3 -B -S -m scripts.v38.build_paper --through r33 --followups-through r34 --tag verify-moment-02 --isolated
python3 -B -S -m scripts.v38.verify_paper verify-moment-01 verify-moment-02 --check-pdfs
```

Nguồn dependency được kiểm bởi [danh mục SHA](source_checks.csv) và SHA gói phông trong [paper_deps.py](../../scripts/v38/paper_deps.py). Class ieeeconf v1.1 được lấy từ bản sao đã ghim. Tệp mẫu đi kèm khớp nguồn công bố trên Overleaf sau khi đưa lựa chọn cỡ chữ về 10pt. Chưa kiểm byte của lớp gốc với bản sao. Không đưa class vào repo. Giữ định dạng doubleanonymous của mẫu. Điều chỉnh chuỗi tác giả cho đúng yêu cầu ICME và vị trí dấu cột của lineno trên LaTeX mới để số dòng nằm ở lề ngoài.

### Bản gồm R34

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r34/protocol.json) ở 53dc1f5, [kết quả](../../artifacts/10_extension/v5/post_c3b/r34/result.json) ở 59e3853. [Tự phản biện](SELF_REVIEW_MOMENT_DRAFT.md). Dựng cách ly moment-iso-04, 05 và 06 trên cùng máy. Kiểm từng cặp, gồm cả 04 với 06 và hai PDF đang lưu. Có 142 tệp sinh, 143 từ trong tóm tắt và 25 trích dẫn. ZIP chỉ có phụ lục và 24 CSV. Thêm --cache vào verify_paper để kiểm cả nguồn đã lưu trên máy điều phối. Dùng tên mới mỗi lần dựng.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| [Bài](paper/main.pdf) | 6 trang, 19 phông | `39dc0f240c701a1cbfe3e9f4a3cbdde67ad442c7974c86a22a2180273a46c993` |
| [Phụ lục](paper/supplement.pdf) | 28 trang, 20 phông | `8e03093810fb43e2de3a43bcb4a14681a21ebbc59d25efe7397c1262830bba34` |
| supplement.zip | 458716 byte, tạo khi dựng | `3deadde61fcaef06a5237625518f447ddbe7c3f156695d1e61cdb08e95d1f778` |

Bảng 6 dùng r30_summary và cùng hệ số cho ba danh sách. Bảng 72–75 đi với [208 hệ](paper/generated/r34_policies.csv) và [12 dòng chẩn đoán](paper/generated/r34_diagnostics.csv). Bảng 74 lấy paired_percentile_ci95 của fad_clap. Mục 38.1 dùng riêng groups, jackknife_estimate và ci95 của so sánh với A0, chỉ khi phương pháp ghi đúng là jackknife t bỏ nhóm. Dùng unittest scripts.v38.test_moment_tables để kiểm cả trường hợp đảo hai khoảng. Đối chiếu [sổ](run_index.csv) bằng `python3 -B -m scripts.v38.run_index --through r34 --check`.

### Bản gồm R32

Đăng ký R32 tại 93216ce, [kết quả](../../artifacts/10_extension/v5/post_c3b/r32/result.json) và [phản biện](SELF_REVIEW_R32.md) tại e19838a. [R34](SELF_REVIEW_R34_DESIGN.md) tại 53dc1f5 chỉ thêm ba phương án đang xét vào tổng số đăng ký. Xem [phản biện bài](SELF_REVIEW_PHASE_DRAFT.md). Kiểm 136 tệp sinh, 25 trích dẫn và 132 từ tiếng Anh trong tóm tắt. Bảng 68 đến 71 của phụ lục đi kèm [205 hệ](paper/generated/r32_policies.csv) và [15 dòng chẩn đoán](paper/generated/r32_diagnostics.csv). ZIP gồm phụ lục và 22 CSV.

Ba bản phase-iso-02, 03 và 04 dựng trên cùng máy khớp từng byte. Thêm --cache khi có kho nguồn riêng ở máy điều phối. Không đưa kho này vào gói. Dùng tên khác cho lần dựng mới.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| [Bài](paper/main.pdf) | 6 trang, 18 phông | `6c7225cebd9515063d99396cc4c37f59a58ebed8680dca93e1a2b18b30bb5fc0` |
| [Phụ lục](paper/supplement.pdf) | 27 trang, 20 phông | `e9646ae942792cc61ae32b1dfb34c742ffcadec3b0e8a6e7b5dc8674f1dfd4a9` |
| supplement.zip | 446184 byte, tạo khi dựng | `4cd29f6beaee9a55383f8f2c464a1f4a70f17be181bac1fa63a3f08388c722a4` |

### Bản cũ gồm R30 và R31 tại 7b91c9c

Mốc `--through r33 --followups-through r31` đọc hai kết quả tại 2414b46. [Phản biện](SELF_REVIEW_SIGNED_DRAFT.md) tách 42 ứng viên dùng để xét ảnh hưởng của danh sách đối chứng ở Bảng 63 và 64 khỏi ứng viên thứ 43 ở Bảng 65 đến 67. [Bảng R30](paper/generated/r30_projection.csv) có cả ô không xác định. [Bảng R31](paper/generated/r31_policies.csv) gồm mọi hệ của vòng này. Đối chiếu 130 tệp sinh, 25 trích dẫn và 140 từ tóm tắt. ZIP phải chứa phụ lục và đúng 20 CSV, kể cả bảng R30. Không đưa chứng cứ riêng, dữ liệu âm thanh hoặc tên người dùng vào gói.

Ba lần dựng signed-iso-02, 03 và 04 cùng máy cho kết quả dưới đây. Dùng tên mới cho các lần dựng độc lập. Để kiểm các nguồn đã lưu, thêm --cache vào lệnh verify_paper tại máy điều phối. Không ghi đè biên nhận lịch sử.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf tại 7b91c9c | 6 trang, 18 phông | `aa0050aa59a147f02a55a87dc8cee5d8c7a296c74734de44108c3a9a23e7ee1f` |
| supplement.pdf tại 7b91c9c | 26 trang, 20 phông | `b01bcdca1a386a50e6e5118c19e9173f04749c31dfa0c47b42f2eeabdae830ad` |
| supplement.zip | 434907 byte, tạo khi dựng | `985823dd9da7b5dc96175f852d48fa219ab7a24bb8873598efb0328496b1ec09` |

### Bản cũ có R29 tại 4cc7f9e

Mốc `--through r33 --followups-through r29` đọc chẩn đoán ở 85aa0fb và kết quả R29 ở 862c794. Kiểm 123 tệp sinh gồm [bản đồ](paper/SOURCE_MAP.md), 18 CSV và các tệp TeX. Bảng 57 và 58 dùng R23, [Bảng 59](paper/generated/r33_rematch.tex) trình bày bốn phép so từ R33. Dòng E có điều kiện. Chỉ hàng cuối dùng đủ đối chứng cùng PQ trong mọi mẫu lại. R25 và R27 giới hạn ở 37 ứng viên. Xem [phản biện](SELF_REVIEW_REMATCH_DRAFT.md) và [quyết định R23](SELF_REVIEW_R23.md).

Xem [phản biện bản 42 ứng viên](SELF_REVIEW_BAND_DRAFT.md). [Mã bổ sung](../../scripts/v38/band_tables.py) buộc Bảng 60 đến 62 có đủ 193 hệ trong tệp CSV, cùng biên nhận, phép so, cờ đảo và phụ lục điều phối. Ba bản band-iso-02, 03, 04 đã kiểm trên cùng máy, HOME trống khác nhau. Xem [biên nhận lịch sử](paper/build_inputs_r29.json). Abstract có 137 từ, 25 trích dẫn khớp danh mục. Để kiểm cả bộ đệm nguồn dùng thêm --cache tại máy điều phối. Không thay biên nhận các mốc trước.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf tại 4cc7f9e | 6 trang, 18 phông | `71f538232fe60c92a7207f4eb98df4f693dedb23489e6e421bc263c3fb348979` |
| supplement.pdf tại 4cc7f9e | 24 trang, 20 phông | `37436b365fc8c02d50ba44b298a5067b5d9aad9e996b94ca7549bf48b6dd9971` |
| supplement.zip | 415067 byte, tạo khi dựng | `172dc96f4509bc16a3aa14c23fadcd12c7d802f0836e510782fadcda1f15f8b4` |

Mốc cũ ở e34d188 có [biên nhận đầu vào R33](paper/build_inputs_r33.json). Khi đối chiếu bản cũ cần dùng toàn bộ cây và lệnh tại mốc đó. Không dùng bản thảo mới cho kiểm tra lịch sử.

```sh
python3 -B -S -m scripts.v38.review_order
python3 -B -S -m scripts.v38.eligibility --single r23
python3 -B -S -m scripts.v38.run_index --through r33 --check
```

Sổ 237 phiên sau R31 đã nối một phiên R30 và bốn phiên R31, giữ 232 dòng cũ nguyên byte. Sổ 238 phiên nối thêm screen20 sau khi có bằng chứng tại 7b91c9c. Sau e19838a, ba dòng R32 nối cuối sổ thành 241 phiên, giữ nguyên 238 dòng cũ. [Biên nhận bản dựng 43 ứng viên](paper/build_inputs_r31.json) đã kiểm lại với hai bản 03 và 04. R33 có một lỗi không tạo đầu ra và một lần đã kiểm. Các phần tiếp theo ghi lại mốc dựng cũ theo revision tương ứng.

### Bản 40 ứng viên tại 1bd800a

Mốc `--through r21` chỉ họ phục hồi cuối trong chuỗi đối chứng dùng lại. Mốc này tự nạp R26 và R28 trên các tập đối chứng riêng. Phần chẩn đoán R25 và R27 chỉ có 37 ứng viên ban đầu. Hàm crosscheck_scope đối chiếu lại mọi giao thức và các quyết định trước khi sinh bảng. Phụ lục có Bảng 13 về tối ưu có ràng buộc, Bảng 36 về ghép trong bản thu, Bảng 45–46 về hai phép kiểm độ nhạy và Bảng 47–56 về các so sánh mới.

Các bản forty-iso-07, 08 và 09 dùng HOME riêng trên cùng hệ thống. Đã so 114 tệp sinh, kiểm lại dữ liệu nguồn trích dẫn lưu tại chỗ bằng `--cache`, nội dung 16 CSV cùng PDF trong ZIP và hai PDF trong docs. Tóm tắt 128 từ, 25 trích dẫn. [Phản biện riêng](SELF_REVIEW_FORTY_DRAFT.md). Các mốc dựng ở dưới là lịch sử, dùng revision tương ứng khi đối chiếu.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang, 18 phông | `3fb270bfb40324ba915618583bc6faeccb8ae29898b0578acd01f03e2285c190` |
| supplement.pdf | 21 trang, 20 phông | `42177cee17181ffea334de9cf84df857ee114c8b4453b80ea7aaea6846dde6f5` |
| supplement.zip | 379542 byte, tạo khi dựng | `a013bfd961ccd5bb39baa189aad6bab7389b0de7b68d23c4bbdfc467b1f5e865` |

Chạy `python3 -B -S -m scripts.v38.review_order` và từng lượt `python3 -B -S -m scripts.v38.eligibility --single r21`, thay r21 lần lượt bằng r26 và r28. Kiểm `python3 -B -S -m scripts.v38.run_index --through r28 --check` trên sổ 207 phiên trước khi nối R23. Trạng thái pending không tương đương thất bại khoa học.

### Bản dựng có R27 tại 4b8a8c9

Bộ sinh với --through r20 dùng thêm [kết quả R27](SELF_REVIEW_R27.md) ở 7051d3b và kiểm liên kết nghệ sĩ. Ba bản projection-iso-03, 04 và 05 có HOME riêng trên cùng máy. Có 96 tệp sinh, tóm tắt 142 từ và 25 trích dẫn. [Phản biện riêng](SELF_REVIEW_PROJECTION_DRAFT.md). Chưa có kết quả gộp P, R23 hoặc R26 trong bản này. ZIP ẩn danh được tạo trong từng thư mục dựng.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang | 731c2c37880702d90cb7881b866ec05532b6650104a27971c255db33bd4a2761 |
| supplement.pdf | 17 trang | 6d5698e6e05021d3c1c1905502c9c1ba9bfec04995d252c080d13b153fd69316 |
| supplement.zip | 343167 byte, PDF và 13 CSV | 3a0cefb2813b11c0a417efb6f414d4a3e11cfe1710a94903af752892378d0aba |

### Lịch sử bản dựng có R25 và kiểm quyết định

Vẫn dùng --through r20 cho vòng phục hồi cuối có đủ kết quả. Bộ sinh đọc thêm [R25](SELF_REVIEW_R25.md) và [hai kiểm tra](SELF_REVIEW_SCREEN06.md) từ Git. Ba thư mục input-x-iso-04, 05 và 06 dùng HOME trống trên cùng máy. Khớp từng byte. Có 94 tệp sinh, 129 từ abstract và 24 trích dẫn. [Phản biện bản cập nhật](SELF_REVIEW_X_DRAFT.md). Số liệu R25 và screen06 tại 53849a5. Kết quả R21, R23 và R26 chưa nằm trong bài.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang | 98bbc66f2af73d7f4a4fa449b158db0101732eb5adec29e4ddc67eb3975b19b4 |
| supplement.pdf | 16 trang | 626c7495429d34e76707316627b0f65fe9db8ddbc030bd99fbcb174b6fc8d985 |
| supplement.zip | 333975 byte, PDF và 12 CSV | 29fb86a24b26f15058b4b4689b891cdf8cee05699aeb8a06f5c5b72289deddf0 |

### Bản dựng T lịch sử tại b8c9ebe có đối chiếu R24

Ba lần dựng stereo-t-iso-01, 02 và 03 với HOME trống trên cùng máy cho cùng SHA-256. 92 tệp sinh từ số Git. Tóm tắt 129 từ, 24 trích dẫn, 19 phông nhúng ở mỗi PDF. [Kiểm bản thảo T](SELF_REVIEW_T_DRAFT.md). Dữ liệu của T và R24 tại 6e5571a. Bảng 35 của phụ lục phân biệt ba cách tính chênh lệch. ZIP có PDF phụ lục và 11 CSV ẩn danh, ở thư mục dựng riêng.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang | 45802bde0cef8c42305d55680e23cbcc40e2f7b48608665460448a36069c9b37 |
| supplement.pdf | 15 trang | 072d01b2d97cd93477f8d1ccc5f61ac97ecb6f3817c91e8b284ed95767b7443c |
| supplement.zip | 324036 byte | 8eb4b8cfbd8ff556ee3c7d0699b9540d9e8433b0cf316e32aa2e4b073dacaf55 |

[Biên nhận đầu vào T](paper/build_inputs_r20.json) dùng nguồn b8c9ebe. So cặp 01 và 02, sau đó kiểm lại cặp 02 và 03 bằng `python3 -B -S -m scripts.v38.paper_inputs stereo-t-iso-02 stereo-t-iso-03 --check-record r20`. Có 72 đầu vào tác giả, tám tệp ghim, 106 phụ thuộc hệ thống và ba tệp trung gian. Các tên thư mục trên chỉ hai lần dựng đã lưu. Khi tái lập hãy thay bằng tên hai thư mục mới đã dựng với cùng nguồn và bộ TeX.

### Bản lịch sử H tại 33013c1

Ba lần dựng stereo-h-iso-03, stereo-h-iso-04 và stereo-h-iso-05 dùng HOME trống trên cùng máy, giống nhau từng byte. Tệp cấu hình ghi 137 từ trong abstract, 24 mục tài liệu tham khảo, 19 phông nhúng ở mỗi PDF. Đã ghim R18 và R22 tại 394b514. Bảng 34 trong phụ lục báo những hàng đã đối chiếu theo [screen11](SELF_REVIEW_SCREEN11.md). Không đưa cặp phụ có sai khác khi xếp lượt hòa vào bảng của cặp chính.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang | 8879871a9790ae1a2b378bc9a38876ede0517e7b204203de7f1d0f31e77201a2 |
| supplement.pdf | 13 trang | 300ff7b7835321cb923aebe90c910481b7d3221199c105fa6c8b711904216c34 |
| supplement.zip | 308317 byte, PDF phụ lục và mười CSV | 076091e40fb97f3306d94c49f707f2c5204a90463642768f6bca80fb31ff0dd2 |

Đã đối chiếu [biên nhận đầu vào H](paper/build_inputs_r18.json) từ nguồn 33013c1. Muốn kiểm H cần dùng nguồn và PDF đúng mốc cùng bộ công cụ kiểm đầu vào ở e6e9857, không so với PDF của T. Có 65 đầu vào tác giả, tám tệp đã ghim, 106 phụ thuộc hệ thống và ba tệp trung gian.

### Bản lịch sử qua R17 với chẩn đoán R19

Các lệnh và mã băm riêng của bản C trong tài liệu này áp dụng cho Git ba1a3b6, trước khi có bản H.

Cờ --through r17 chốt các nghiên cứu phương pháp đến C. Từ bản này, bộ sinh còn đối chiếu chẩn đoán hậu kiểm R19 trên chính dữ liệu R16 và tự động đưa vào. Tại mốc C chưa có kết quả H hay T. [Phản biện bản C](SELF_REVIEW_C_DRAFT.md) ghi phạm vi. Bản có khai báo AI qua R16 ở Git 64d6299. Để dựng bản trước R19 dùng đúng Git bb76313. Xem [phản biện bản có chẩn đoán](SELF_REVIEW_INFLUENCE_DRAFT.md) ở b8f942a và [bổ sung ghi nhận sử dụng AI](SELF_REVIEW_DISCLOSURE_DRAFT.md).

Hai lượt cross-05 và cross-06 tạo tệp trùng từng byte trên cùng máy. [Kiểm bản dựng](../../scripts/v38/verify_paper.py) đối chiếu PDF, mã nguồn, khóa trích dẫn, URL, số từ tóm tắt và từng thành viên ZIP. Đối chiếu URL chuẩn hóa ghép arXiv với phiên bản ghi trong BibTeX và DOI với Crossref. Đọc riêng [bảng trích dẫn](paper/CITATION_CHECK.md) để kiểm nội dung. Cờ --cache yêu cầu bản lưu nguồn tại máy điều phối. Kiểm máy khác có thể bỏ --check-pdfs để đối chiếu hai bản dựng với nhau nếu môi trường TeX khác. Nêu mọi khác biệt khi báo kết quả.

| Tệp | Nội dung | SHA-256 |
|---|---|---|
| main.pdf | 6 trang, 126 từ tóm tắt, 24 trích dẫn | b1c765656c411c5ed498a276f67ce463d9111a5028c6c1ae9774c1950f226a91 |
| supplement.pdf | 12 trang | b6a16a11676bb0fed463f334f35558df5f67c28249823f929c389a4799e262de |
| supplement.zip | 290946 byte gồm PDF phụ lục và các CSV U, D, M, Q, W, Y, V, L, C | c263fb9457154282bf3f67d98857014c2ec2ac5ece950b6d26df54e0b0b4e567 |

[Biên nhận R13](../../artifacts/10_extension/v5/post_c3b/r13/receipts.json) gồm năm phiên dự đoán ngoài fold, một phiên fit, bốn phiên kết xuất, tám phần FAD và một phiên gộp. Bộ chỉnh SHA-256 016df4ae08a9c4fc7c39e291da06b603a4a740fff7a8a78f9c5a3ccc4d838214. Nếu có bộ đệm riêng, dùng "$P" -B -m scripts.v38.audit13 rồi "$P" -B -m scripts.v38.report13 để đối chiếu. Không khởi chạy lại phép đo. [R14](#r14--chẩn-đoán-khả-thi) dùng bảng R11 và các mốc R09.

### Các bản dựng trước

Bản R15 với stereo-05 và stereo-06 cùng các mã gốc vẫn ở edd6c2b. Bản level-04 và level-05 ở bb76313 giữ 124 hàng qua R16, kể cả phiên lỗi onlyx16 r1 và các kiểm tra công cụ.

Bản dựng R11 trước đây nằm ngoài Git trong .git/v38/paper của clone điều phối, theo tên --tag. Dùng check-w5 và check-w6 ở hai thư mục trên cùng máy. PDF chính 6 trang, SHA-256 2de83ec12dc4ccbaf84ab442a2435051cec60f146b6b3434f3b22639daed90cf. Phụ lục 3 trang, SHA-256 5fdd67530c858cc5d55867e9df8a01b3b09b1850cf3fb495a4ec3f42b2cc7cbf. ZIP 109911 byte, SHA-256 deb9c5cb439df3ada96bb55835d17d7dc7172f8c59dfe30a31c100316c00d045. Hai lần dựng trùng byte. ZIP chứa phụ lục và năm bảng U, D, M, Q, W. Biểu đồ U, D, M, Q và các bảng G, W trong bài sinh từ Git, xem [bản đồ](paper/SOURCE_MAP.md). Bản cũ đến R10 ở b025615. Không phát hành hoặc nộp.

Đã kiểm riêng với Python -S để loại các gói site-packages, sau đó tải lại class, style và phông vào thư mục TeX trống. Các tệp PDF và ZIP qua R11 ở hai lượt verified-w-stdlib1 và verified-w-clean1 trùng từng byte với check-w6. Cùng máy và TeX Live, chưa phải kiểm tái lập ở hệ điều hành khác. Mã chấm điểm dùng khi đo có trong [nguồn công khai theo commit](https://github.com/AMAAI-Lab/SonicMaster/blob/ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py). Hash trùng worker V37 và giao thức R12. Không cần tải bộ chấm để dựng bản thảo.

## Chỉ mục phiên hoàn tất

[Danh sách 187 phiên qua R20, các chẩn đoán đến R27 và kiểm tra đến screen13](run_index.csv) ghép biên nhận, dòng trong LEASE, thời điểm giao thức được commit, mã kiểm của gói và kết quả. Từ Git chạy `python3 -B -S -m scripts.v38.run_index --through r27 --check`. Khóa chính là tài khoản và tên kernel. Các trường của mô hình mô tả cấu hình nền của vòng, kể cả khi worker chỉ làm thống kê. Thời gian lưu là đồng hồ bên trong worker, không gồm xếp hàng và không phải chi phí thanh toán. Tệp R06 không ghi giờ API xác nhận nên cột đó để trống. Hai yêu cầu R08 bị từ chối có trong biên nhận điều phối, không phải phiên tính toán. Các phiên của vòng chưa đóng không được tính vào chỉ mục. Cờ --through giới hạn các vòng phát triển, vẫn giữ các lần kiểm kỹ thuật đã có kết quả.

## Kiểm kết quả riêng trên máy điều phối

Các thao tác sau cần môi trường Kaggle và biên nhận riêng của SC203.

```sh
P="$HOME/Documents/ChatGPT/sc203-hybrid-v36/.git/v36-runtime/bin/python"
"$P" -B -m scripts.v38.audit
"$P" -B -m scripts.v38.audit07
"$P" -B -m scripts.v38.audit08
```

Các lệnh cần biên nhận gốc trong .git/v37 và .git/v38 của clone, metadata sẵn có trên nhánh research-v5-panel và quyền đọc Git. Chúng không gửi kernel. Tính lại từ đầu yêu cầu đầu vào riêng tư. Chỉ các bảng và kết luận đã lưu mới tái tạo được từ Git thuần. Không chạy lại các phiên đã hoàn tất.

## Đường dẫn phép đo cho môi trường tái lập độc lập

- [Cấu hình](../v37/CONFIG_CANDIDATE.md), [mốc A1](../../artifacts/10_extension/v5/post_c3b/r05/protocol_A1.json), [cách xuất](../../artifacts/10_extension/v5/post_c3b/r05/protocol_envA0.json) và [hướng dẫn gốc](../v37/REPRODUCE.md) xác định A0, M0 và các điều khiển cố định. Learned c4_v3_learned epoch 20, seed 20261201, gamma 1, F111, PCM24. Learned SHA-256 452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50. Radar SHA-256 91c7a769e27d51ff12e65715f0ee163c641369796c7956d4fd4eefa611a6ce09. Split SHA-256 3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669.
- [R06](../../artifacts/10_extension/v5/post_c3b/r06/receipts.json) ghim quy tắc utility, điểm và embedding từng hệ. scripts/v38/worker.py dựng lại FAD bằng cùng ma trận trọng số. scripts/v38/summary.py ghép cặp rồi so tại cùng PQ. Giao thức đã đẩy ở 320ae32, worker dùng thực tế lưu tại 802c331. frozen_stats.py sinh từ mã đã ghim bằng scripts/v37/build_recovery.py.
- [R07](../../artifacts/10_extension/v5/post_c3b/r07/receipts.json) ở mốc đăng ký 802c331. capture07 chỉ đọc X, S và M0 đã xác minh, worker07 chọn hệ trước khi chấm, summary07 ghép các cột mới và cũ. [R08](../../artifacts/10_extension/v5/post_c3b/r08/receipts.json) ở mốc đăng ký ff855a9. capture08 chỉ đọc X, S, worker08 và summary08 làm tương tự. Phân công sửa sau lỗi hạ tầng được ghi trong receipts, không đổi byte worker.
- Mọi phép tính số diễn ra trên Kaggle riêng tư. Đối soát ở [LEASE](LEASE.md) và [sổ quyền](ACCESS.jsonl). Tách 10.000 lượt theo nguồn thành tám phần, giữ đầy đủ mọi biến thể và các phép bỏ nguồn. Tái dùng cùng ma trận trọng số, kiểm SHA trước gộp. Nhãn chỉ vào bước chấm. Xem mỗi protocol.json để kiểm toàn bộ arm, ngưỡng, seed, công thức và luật chọn. Kết quả trước đây dùng nguồn Official Test chỉ được nhắc trong [bản đồ lịch sử](EVIDENCE_MAP.md) và không vào các luật này.

## Giới hạn chẩn đoán và mô hình rủi ro

R09 được ghim tại 06f797b. [Bằng chứng](../../artifacts/10_extension/v5/post_c3b/r09/receipts.json) lưu mã băm nguồn worker, biên nhận API và ma trận bootstrap. Chạy `"$P" -B -m scripts.v38.audit09` trên máy điều phối có sổ riêng để đối chiếu. Không tạo lại phép đo. Kiểm H bằng duyệt mọi cặp tại điểm ước lượng và kiểm U bằng quy hoạch tuyến tính. Hai phép gán có bản sạch không được dùng cho train hoặc suy luận. Không tính FAD nội suy trên các biên.

[Đăng ký tiếp theo](../../artifacts/10_extension/v5/post_c3b/r10/protocol.json) dùng 5 fold tách nguồn của C3e. Trước khi gửi fit, đối chiếu archive của gói m3fit với SHA trong biên nhận. Giữ data.bin, ids.json, inference.json, các mô hình và mặt nạ ngoài Git. Mã nguồn trong fit chỉ gồm fit10.py và method10.py. Phần tính FAD chỉ lấy quyết định, embedding đăng ký và thứ tự lấy mẫu. Chỉ bộ gộp dùng nhãn chấm. Biến thể r10 đã lưu tại 1d6c057.

Dùng `"$P" -B -m scripts.v38.audit10` để kiểm 10 biên nhận trên máy điều phối. Các tệp ở [r10](../../artifacts/10_extension/v5/post_c3b/r10/result.json) chứa số đo. SHA mô hình nằm ở jobs[0].proof.models của receipts.json. Không đưa tệp mô hình vào phụ lục. Các mô hình được tái lập và đối chiếu trên Kaggle, chưa có lần tái lập độc lập của bên thứ ba.

## Kiểm kho FMA

Tải riêng tệp metadata theo [hồ sơ](fma_catalog.json) vào bộ đệm nguồn SC203 nếu cần kiểm độc lập, không dùng audio. Chạy `"$P" -B -m scripts.v38.fma_catalog` để kiểm SHA và số mã duy nhất có URL giấy phép đúng dạng. Không suy ra quyền hoặc độc lập mẫu từ số mục trong danh sách.

## Đối chiếu credit của tập phát triển

Từ thư mục gốc dùng `"$P" -B -m scripts.v38.reference_credits --verify` và `"$P" -B -m scripts.v38.catalog_recheck --verify`. Cả hai không gọi mạng. Cần có clone thứ hai tại revision trong [kiểm ban đầu](credit_audit.json), bộ đệm sources và các biên nhận riêng ở .git/v38/credits. Kết quả gộp [lần bổ sung](catalog_recheck.json) ràng buộc SHA của lần đầu. Kiểm lại từ catalog công khai có thể khác do trang và tên thay đổi. Không đưa biên nhận từng bài hay danh tính nghệ sĩ vào gói ẩn danh. [Phạm vi truy vấn](R3_SOURCE_AUDIT.md).

## Đối chiếu mẫu dàn trang

[Biên nhận](paper/template_comparison.json) và [mã kiểm](../../scripts/v38/template_parity.py). Với bộ đệm sources khớp [sổ SHA](source_checks.csv), chạy `"$P" -B -m scripts.v38.template_parity --tag sps-test-a` một lần với tag mới. Thư mục đích .git/v38/paper/template-sps-test-a. Ví dụ lấy từ phần View Source của [trang chính thức](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj). Kiểm PDF do chính trang này cung cấp, chỉ hai trang đầu. Không chạy shell escape và không cài gói vào hệ thống.

Bản sao công khai đã sửa refs.bib của ví dụ. Bốn nhãn trích dẫn trong ví dụ được gắn theo thứ tự đã đối chiếu ở trang cuối bản mẫu. Không dùng thư mục tài liệu tham khảo đó trong bản thảo. Phép so chỉ kiểm chữ và vị trí ở hai trang đầu chế độ 10pt thông thường, cộng SHA của từng ảnh trang Poppler ở 144 dpi. Tệp .cls, chế độ ẩn danh, thư mục tài liệu tham khảo và phần phụ lục của mẫu chưa được kiểm tương đương toàn bộ.

Dùng `"$P" -B -m scripts.v38.reference_inventory` để kiểm 8 tệp trong commit bffa588, các SHA trích đoạn và vị trí theo manifest Val, không đọc audio hay bảng điểm. Biên nhận [reference_inventory.json](reference_inventory.json) giữ riêng hai SHA của manifest LF và CRLF. Kiểm thất bại nếu phép chuyển qua lại không bảo toàn nội dung hoặc hash ở một trong hai đầu sai.

## R11

Từ [đăng ký](../../artifacts/10_extension/v5/post_c3b/r11/protocol.json) tại 1d6c057, scripts/v38/render11.py phục hồi float M0, áp dụng chỉnh phổ tĩnh và method11.py. Mỗi phiên giữ 560 SHA xuất trước khi chấm. Giữa tài khoản chỉ chuyển embedding. Worker11 dùng cùng thứ tự ID và chỉ số lấy mẫu như mốc trước. Summary11 phục hồi bộ số liệu lịch sử từ mã ghim của R10, kiểm 99 mốc rồi ghép 15 cột. Chạy `"$P" -B -m scripts.v38.audit11` và `"$P" -B -m scripts.v38.report11` để kiểm biên nhận riêng và tái tạo bảng tại máy điều phối. Không gửi lại. [Khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r11/fad_intervals.csv) lưu phương pháp, ước lượng trực tiếp, tâm của khoảng báo cáo, BCa gốc, nhóm jackknife và số lượt ghép. SHA-256 kết quả fea59d3c1dbcb6d04123266f73def1d9af8d793c4796a9591bf56e946d3064cf.

## Kiểm lặp bản thu nội bộ screen01

Đối chiếu [giao thức](../../artifacts/10_extension/v5/post_c3b/screen01/protocol.json) và [sổ chạy](../../artifacts/10_extension/v5/post_c3b/screen01/receipt.json). Lệnh `"$P" -B -m scripts.v38.screen_audit` kiểm lại các tệp gốc và mã đã đóng gói trên máy điều phối. Mã screen_worker chỉ chạy trên Kaggle CPU. Không tái gửi phiên. [Bảng công khai](../../artifacts/10_extension/v5/post_c3b/screen01/summary.csv) không có tên bản thu, vân tay hoặc đường dẫn media.

Screen02 giữ các hàm đặc trưng và lấy mẫu lại đã băm của screen01. [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen02/protocol.json) và [bảng số liệu](../../artifacts/10_extension/v5/post_c3b/screen02/summary.csv). `"$P" -B -m scripts.v38.screen02_audit` kiểm 36 hàng, giá trị lồng nhau, hợp đồng về ID, SHA và biên nhận. Không tái chạy tác vụ trên Kaggle.

Bổ sung phép kiểm `"$P" -B -m scripts.v38.fma_availability` trên bản fma_metadata.zip đã băm. Chỉ đọc hai bảng metadata để đối chiếu mã, nhãn giấy phép, nhóm phát hành và số mã nghệ sĩ. Đối chiếu tệp [biên nhận](fma_availability.json). Dữ liệu HEAD ghi nhận thời điểm cụ thể, không gửi lại khi kiểm và không bảo đảm truy xuất audio.

## Bản cập nhật R12 và trạng thái R13

Hai bản hold-j1 và hold-j2 trùng từng byte. Bài chính ở commit 0c19932 có 6 trang, SHA-256 37d166b8f7e3529ef286c68f0437fecbb66e46c62d8e4fc624853a55cd624a9f. Phụ lục ở cùng commit có 3 trang, SHA-256 07986519147b48df73c9478f7d1dbd61d4dc27be6db0fca05b8be26f793c4aac. ZIP dựng trong thư mục của tag riêng, SHA-256 7ddda91b3be075e9e043ef90477ca4d05b352d52ad20952073fe293ab38c20a3. Đã kiểm trang, chữ, liên kết và ẩn danh trên cùng máy. Giới hạn kiểm class và mẫu vẫn như phần trên.

Thống kê về R12 lấy từ [giao thức](../../artifacts/10_extension/v5/post_c3b/r12/protocol.json), [phạm vi sửa](../../artifacts/10_extension/v5/post_c3b/r12/repair.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/r12/parity.json). Chưa có phép so cặp. Để xác minh với bản lưu riêng dùng `"$P" -B -m scripts.v38.parity12` trên máy điều phối. Không chạy lại. Chỉ mục giữ nguyên các hàng cũ bằng cách xếp từng nhóm theo giờ gửi phiên cuối và xếp trong nhóm theo giờ gửi. Để trống SHA kết quả chất lượng ở cả bảy hàng của R12.

Dùng `python3 -B -S -m scripts.v38.fold_inventory` để kiểm lại năm phân hoạch và SHA theo Git. [Đăng ký R13](../../artifacts/10_extension/v5/post_c3b/r13/protocol.json) khóa checkpoint theo từng fold và hàm biến đổi. [Bằng chứng huấn luyện](../../artifacts/10_extension/v5/post_c3b/r13/training.json) kiểm bằng `"$P" -B -m scripts.v38.training13` khi có biên nhận riêng, không chứa trọng số. Không dùng SHA bộ chỉnh làm bằng chứng chất lượng. Kết quả của R13 đã ghép với biên nhận trong bản qua R14.

## Đối chiếu FMA ở mức metadata

Trên máy điều phối có bản lưu riêng của metadata, từ W chạy các mô đun sau, không dùng GPU, không chấm hoặc đọc bản thu.

~~~sh
"$P" -B -m scripts.v38.fma_directory
"$P" -B -m scripts.v38.fma_checksums
"$P" -B -m scripts.v38.fma_credit_check
"$P" -B -m unittest scripts.v38.test_fma
~~~

Bước đầu đối chiếu [thư mục](fma_directory.json), bước sau kiểm [bảng của nhà phát hành](fma_checksums.json) và so từng nhóm với cỡ tệp, CRC. Hai bước này hỗ trợ --fetch-metadata khi thiếu bản lưu ZIP64 hay bảng checksums. Chỉ yêu cầu metadata tại các URL trong [danh mục](fma_availability.json), dừng khi phiên bản hoặc phạm vi thay đổi. Không ghi lại ngày của biên nhận gốc. Bước thứ ba dùng các biên nhận riêng cho [đối chiếu tên](fma_credit_check.json). Không chuyển danh sách ID, nội dung ghi âm hoặc khóa truy cập vào Git.

## R14 · Chẩn đoán khả thi

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r14/protocol.json) tại 78d9353 dùng đúng gói gộp R11, các điểm R09 và hai tệp [feasible14.py](../../scripts/v38/feasible14.py), [measure14.py](../../scripts/v38/measure14.py). Không chạy đồng thời một bản sao. Một lượt đo độc lập trong Kaggle dùng lại các mảng FAD gộp đã ghim. Đối chiếu [công thức](FEASIBLE_FRONTIER.md) và [bảng](../../artifacts/10_extension/v5/post_c3b/r14/review_tables.md). Dùng `"$P" -B -m scripts.v38.audit14` và `"$P" -B -m scripts.v38.report14` với bộ đệm riêng. Dùng `"$P" -B -m unittest scripts.v38.test_diagnostic14` để kiểm hợp đồng về miền, số lượt thiếu và quy tắc quyết định. Không đọc trọng số chọn ở từng đoạn. Dấu âm ở số làm tròn về không chỉ sai số dấu phẩy động.

## R15 và phần học R16

- [R15](../../artifacts/10_extension/v5/post_c3b/r15/protocol.json) ghép ba dự đoán mới đã đảo phép biến đổi với tín hiệu M0 gốc. Kiểm [mã chạy](../../scripts/v38/round15.py), [kiểm biên nhận](../../scripts/v38/audit15.py) và [bảng](../../scripts/v38/report15.py). Đối chiếu [biên nhận 15 phiên](../../artifacts/10_extension/v5/post_c3b/r15/receipts.json) và [bảng so khớp](../../artifacts/10_extension/v5/post_c3b/r15/review_tables.md). Không chạy lại checkpoint đã có biên nhận.
- [R16](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) học ba mạng tại epoch cố định, xác minh thứ tự, SHA checkpoint và quyền trước khi dùng đầu ra. [Bộ học](../../scripts/v38/train16.py) · [mạng](../../scripts/v38/method16.py) · [kết xuất](../../scripts/v38/render16.py) · [FAD](../../scripts/v38/worker16.py) · [gộp](../../scripts/v38/summary16.py). Các tệp trọng số NPZ chỉ ở kho riêng. Giữ đủ 159 hệ cũ trong tổng số 164 hệ. Tách [phiên lỗi trước chấm](../../artifacts/10_extension/v5/post_c3b/r16/failure_onlyx16.json) khỏi [lần khôi phục](../../artifacts/10_extension/v5/post_c3b/r16/repair_onlyx16.json).
- Với bộ đệm tại máy điều phối, lệnh "$P" -B -m unittest scripts.v38.test_r15_contract scripts.v38.test_r16_contract kiểm cấu trúc và biên nhận phụ thuộc. Không mở tín hiệu hoặc tính lại số. Chỉ chạy audit15, report15 rồi audit16, report16 khi có đủ đầu ra từng vòng. Các lệnh này nằm trong scripts.v38 và yêu cầu kho riêng, khác với việc dựng bản thảo ở trên.

### Đối chiếu quyết định phát triển

[Kiểm độc lập từ Git](../../scripts/v38/eligibility.py) bằng `python3 -B -S -m scripts.v38.eligibility --through r20`. Mười một vòng có ứng viên đã gộp. R09, R14, R19, R22 và R24 chỉ chẩn đoán. R12 thiếu kết quả gộp. Từ 37 ứng viên, 28 qua điểm và trượt cận, năm trượt cả hai, bốn vượt cận và trượt điểm. Danh sách đủ điều kiện phải trống. Xem [phản biện T](SELF_REVIEW_R20.md).

### Kiểm phụ thuộc nếu cần xác nhận

Dùng `python3 -B -S -m scripts.v38.control_roster r15` hoặc thay r15 bằng r16, r17, r18, r20 để so danh sách đầu ra và chính sách trong Git. Thêm --verify-cache trên máy điều phối để đối chiếu SHA của ba bộ tham số cũ và ba mạng dự báo R16, thêm ba mạng lọc khi đã gồm R18. [Cách diễn giải](R3_CONTROL_DEPENDENCIES.md) nêu riêng đối chứng cần xếp hạng theo lô. Không nạp dữ liệu hoặc tự chọn ứng viên.

### Đối chiếu biên nhận GPU trước số liệu cuối

Trên máy điều phối với bộ đệm gốc, dùng các lệnh sau để kiểm biên nhận. Lệnh từ chối ghi đè nội dung khác. [R15](../../artifacts/10_extension/v5/post_c3b/r15/extraction.json) chỉ chứa dấu kiểm đầu ra GPU. [R16](../../artifacts/10_extension/v5/post_c3b/r16/training.json) ghi SHA của ba tệp mạng, đường học, mã gói và thời gian. Bộ kiểm đầy đủ về sau so các bản ghi này với các hàng đầu của biên nhận cuối. Hai bước không ghi điểm phục hồi.

~~~sh
"$P" -B -c 'from scripts.v38.audit15 import export_extraction; export_extraction()'
"$P" -B -m scripts.v38.training16
~~~

### Kiểm mã quyết định với số đoạn thay đổi

[Biên nhận kiểm](../../artifacts/10_extension/v5/post_c3b/screen03/receipt.json) dùng [bản sửa](../../artifacts/10_extension/v5/post_c3b/screen03/repair.json) và giữ riêng [lỗi ban đầu](../../artifacts/10_extension/v5/post_c3b/screen03/failure.json). Khi có bộ đệm tại máy điều phối, đối chiếu bằng `"$P" -B -m unittest scripts.v38.test_screen03` và `"$P" -B -m scripts.v38.screen03_audit`. Không gửi lại. Trong chỉ mục, cột thời gian CPU bỏ trống ở lỗi kiểm đầu vào do không có bộ đếm trả về. Seed 42 của screen03 chỉ dùng tạo ma trận kiểm thử và hoán vị, không phải seed bootstrap.

## Kiểm các phụ thuộc của R17 và đường utility

Lệnh kiểm cấu trúc tại máy điều phối dùng bộ đệm riêng đã ghim. Không bắt đầu phiên Kaggle mới để chạy các lệnh này.

~~~sh
"$P" -B -m unittest scripts.v38.test_r17_contract scripts.v38.test_screen04
"$P" -B -S -m scripts.v38.control_roster r17 --verify-cache
~~~

- [R17](../../artifacts/10_extension/v5/post_c3b/r17/protocol.json) dùng ba tín hiệu đã hoàn nguyên theo [biên nhận R15](../../artifacts/10_extension/v5/post_c3b/r15/extraction.json) và tín hiệu gốc. [Ghép thành phần](../../scripts/v38/method17.py) và [đo sai lệch không gian](../../scripts/v38/spatial17.py) được gọi ở hai thời điểm khác nhau trong [mã kết xuất](../../scripts/v38/render17.py). [Bộ gộp](../../scripts/v38/summary17.py) cần cả kết quả R16 đã xác minh. Chỉ sau khi đủ biên nhận có thể dùng scripts.v38.audit17 và scripts.v38.report17 với bộ đệm gốc.
- [screen04](../../artifacts/10_extension/v5/post_c3b/screen04/protocol.json) là kiểm tra kỹ thuật. [Cách trích](../../scripts/v38/activations04.py) chỉ tạo đặc trưng từ X và S. Sau khi thu bằng [bộ điều phối](../../scripts/v38/screen04_dispatch.py), dùng scripts.v38.screen04_audit để kiểm đủ lô, gói nguồn, quota và tiêu chí sai lệch. Không tính là ứng viên mới.

- [screen05](../../artifacts/10_extension/v5/post_c3b/screen05/protocol.json) chỉ kiểm [phép so bổ sung](FIXED_SLOPE_CHECK.md) trên mảng dựng. Kiểm khóa cấu trúc bằng `"$P" -B -m unittest scripts.v38.test_fixed_slope`. Tính toán chỉ ở phiên Kaggle, sau đó đối chiếu bằng [mã kiểm](../../scripts/v38/screen05_audit.py). Không cộng số ca kiểm vào số hệ đã thử.


## R18 · Truy xuất bộ lọc

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r18/protocol.json) khóa từ trước ba vai trò, mục tiêu từ các tích phổ, thứ tự dữ liệu, bốn phép bỏ thành phần và luật chọn duy nhất. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r18/training.json) có mã băm từng tệp NPZ và bản ghi tổng hợp tốc độ. Xem [kiểm sau khi thu](SELF_REVIEW_R18_TRAINING.md). Trên máy điều phối với bộ đệm gốc, kiểm lại mà không tính tín hiệu bằng các lệnh sau.

~~~sh
"$P" -B -m unittest scripts.v38.test_r18_contract
"$P" -B -m scripts.v38.training18
"$P" -B -S -m scripts.v38.control_roster r18 --verify-cache
~~~

[Mã học](../../scripts/v38/train18.py) kiểm trực tiếp công thức năng lượng, [mã kết xuất](../../scripts/v38/render18.py) khóa SHA trước chấm. Không giải nén trọng số chưa kiểm vào mô hình. [Mã gộp](../../scripts/v38/summary18.py) giữ đủ 169 hệ cũ của R17. Chỉ kiểm audit18 và report18 khi có đủ kết quả gốc. Không dùng tệp học để thay cho kết quả gộp.

## Kết quả R16 và dữ liệu chẩn đoán

- [Bộ gộp](../../scripts/v38/summary16.py) dùng cả 159 hệ cũ và năm kết xuất. Kiểm mã quyết định từ Git bằng `python3 -B -S -m scripts.v38.eligibility --through r16`. Xem [phản biện R16](SELF_REVIEW_R16.md). Cả hai ứng viên vượt cận nhưng không hệ nào đạt tất cả điều kiện. [Hồ sơ gốc](../../artifacts/10_extension/v5/post_c3b/r16/influence.json) của phép bỏ nguồn duy nhất làm thay đổi cổng điểm được trích từ sai số đã lưu bằng scripts.v38.influence16.
- Tại máy điều phối dùng các mô đun audit16, report16, influence16 trong scripts.v38 với kho riêng gốc. Việc này chỉ đối chiếu số đã lưu. Các tệp xuất lại phải trùng byte. Không chấm lại hoặc đổi lần sửa onlyx16.
- [R19](../../artifacts/10_extension/v5/post_c3b/r19/protocol.json) có [bảng đầu vào theo số thứ tự](../../scripts/v38/influence19_inputs.py). Kiểm cấu trúc tại máy điều phối bằng `"$P" -B -m unittest scripts.v38.test_r19_contract`. Phép tính mới chỉ thực hiện trong [worker Kaggle](../../scripts/v38/worker19.py), không tải tín hiệu. [Đối chiếu](../../scripts/v38/audit19.py) sau khi thu. Các khoảng về PQ, SSIM và FAD của phương pháp là bản lấy lại nguyên vẹn từ R16.

Gói kiểm thử không cần tập âm thanh. Chạy từng mô-đun bằng `python -m unittest scripts.v38.test_r19_contract` trong môi trường dự án có biên nhận gốc. Với Python không nhận thư mục namespace khi dùng discover, có thể truyền danh sách đầy đủ tên mô-đun. Các phép kiểm đăng ký và tệp nguồn không thực thi mô hình.

**Đính chính M0.** Giữ bản trích ban đầu để truy xuất sai khác. [Ô thay thế](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json) lấy từ panel0/spectral.json của phiên export0 theo [SHA bản PCM](../../artifacts/10_extension/v5/post_c3b/r05/export0/receipt.json). Phải dùng bản này khi diễn giải ô M0. Bộ gộp R16 vốn dùng panel0.

**R19.** [Phiên r1 lỗi](../../artifacts/10_extension/v5/post_c3b/r19/failure.json) không có kết quả. [Đăng ký sửa lần một](../../artifacts/10_extension/v5/post_c3b/r19/repair.json) giữ nguyên thống kê, thay duy nhất dãy sai số trực tiếp M0. Bản cache riêng ở .git/v38/r19/panel0-spectral.json phải khớp SHA của export0. Mã kiểm dựng lại hai bảng ẩn danh và từ chối mọi thay đổi ngoài trường M0. Bộ điều phối dùng .git/v38/r19-repair1 để không ghi vào bộ đệm cũ. Mọi phép tính ở Kaggle. Tệp vị trí tuyệt đối, dữ liệu theo đoạn và nhật ký gốc không đi vào gói ẩn danh.

Sau khi thu R19, [biên nhận](../../artifacts/10_extension/v5/post_c3b/r19/receipts.json) khóa [kết quả](../../artifacts/10_extension/v5/post_c3b/r19/result.json) và mã nguồn. Với bộ đệm ban đầu dùng `"$P" -B -m scripts.v38.audit19`. Lệnh đối chiếu lại từng khoảng và lần bỏ nguồn có ảnh hưởng với R16. Không tái tính thống kê trên Mac. Xem [kết luận và phân tầng](SELF_REVIEW_R19.md). Sổ phiên phải ghi riêng r1 lỗi và r2 thành công. Báo thời gian chưa biết của r1 là ô trống.

## R20 · Phân bố thời gian

[Danh sách đầy đủ](../../artifacts/10_extension/v5/post_c3b/r20/protocol.json) ghi phiên bản nguồn, ba tập tham số, hạt giống, mạng dự kiến và mọi cánh đối chứng. Trước phép đo dùng `"$P" -B -m unittest scripts.v38.test_r20_contract` để kiểm cấu trúc với bộ đệm riêng. Bộ điều phối round20 và share20 tách gói học từ train, gói kết xuất, quyền embedding và gói gộp. Chỉ chạy phép học và đo trên Kaggle. Kiểm training20 sau khi cả ba phiên kết thúc và thu quyền, kiểm audit20 và report20 sau khi nhận được bộ gộp. Không suy ra kết quả chất lượng từ mất mát học.

Ba mạng R20 đã qua [kiểm riêng](SELF_REVIEW_R20_TRAINING.md). [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r20/training.json) ghim từng tệp NPZ theo SHA và lưu vết thời gian của GPU. Sau khi có biên nhận trong Git, dùng `"$P" -B -S -m scripts.v38.control_roster r20 --verify-cache` để kiểm các tệp cần cho xác nhận về sau. Mã chỉ kiểm phụ thuộc, không mở dữ liệu mới.

## Kiểm trước dữ liệu mới

- [Kiểm metadata giọng hát](R3_SOURCE_AUDIT.md) bằng `"$P" -B -m scripts.v38.fma_voice_fields`. Cần snapshot metadata đã ghim và bản mã nguồn SonicMaster đúng commit. Không đọc tệp audio. Chạy kiểm thử riêng bằng `"$P" -B -m unittest scripts.v38.test_fma`.
- [Gói screen06](SELF_REVIEW_SCREEN06_DESIGN.md) kiểm cấu trúc bằng `"$P" -B -m unittest scripts.v38.test_screen06`. Dùng tín hiệu Val ở kho gốc. Không chạy thuật toán trên Mac, không sinh kết quả xác nhận từ thí nghiệm công cụ.

### Kiểm bảng ghép screen07

[Danh sách kiểm](SELF_REVIEW_SCREEN07_DESIGN.md) dẫn tới giao thức, mã ghép và phép kiểm FAD. `"$P" -B -m unittest scripts.v38.test_screen07` kiểm cấu trúc với mã nguồn đã commit mà không cần mở audio hoặc chạy lại phép đo. Phiên tính toán thuộc CPU riêng trên Kaggle. Không gắn kho dữ liệu, mô hình hoặc kết quả của hệ thống thật.

Sau [lỗi kiểm kiểu trả về](../../artifacts/10_extension/v5/post_c3b/screen07/failure.json), chỉ [bản sửa đã đăng ký](../../artifacts/10_extension/v5/post_c3b/screen07/repair.json) dùng thư mục screen07-repair1. Không chạy lại r1. [Bản sửa đã qua kiểm](SELF_REVIEW_SCREEN07.md). Khi có bộ đệm dùng `"$P" -B -m scripts.v38.screen07_audit` để đối chiếu. Không gửi lại r2.

### Đối chiếu kết quả R17

Từ bộ đệm riêng đã thu đủ, dùng `scripts.v38.audit17` và `scripts.v38.report17` để so bản xuất với [biên nhận](../../artifacts/10_extension/v5/post_c3b/r17/receipts.json). Không gửi lại phiên. SHA-256 của [kết quả](../../artifacts/10_extension/v5/post_c3b/r17/result.json) là `c7e377a4595fe434490d81954f9144730d03295f35c4cf2fb63195f2de25e1a4`. Từ Git, `"$P" -B -S -m scripts.v38.eligibility --through r17` kiểm lại các điều kiện chọn và `scripts.v38.interpret17.assessments` xử lý riêng các khoảng ở nhóm stereo. KTC FAD trong [bảng](../../artifacts/10_extension/v5/post_c3b/r17/review_tables.md) dùng paired_percentile_ci95. Giữ trường ci95 của jackknife riêng. [Thuyết minh](SELF_REVIEW_R17.md).

### Kiểm đăng ký R21

[Định nghĩa](../../artifacts/10_extension/v5/post_c3b/r21/protocol.json) ghim mã nguồn của [bộ giải](../../scripts/v38/matrix21.py), [xử lý](../../scripts/v38/method21.py), [kết xuất](../../scripts/v38/render21.py), [FAD](../../scripts/v38/worker21.py) và [gộp](../../scripts/v38/summary21.py). Mạng fitboth đã lưu trong [biên nhận R16](../../artifacts/10_extension/v5/post_c3b/r16/training.json), SHA-256 f0b5343cfeadc7b9e7c976bce54e7fc8c8149c48300b172278d2c5a062947737. Không cần luyện lại. Từ Git có thể chạy `python3 -B -S -m scripts.v38.control_roster r21`. Tại máy điều phối có bộ đệm, `"$P" -B -m unittest scripts.v38.test_r21_contract` kiểm cấu trúc còn `--verify-cache` của control_roster kiểm SHA mạng. Không dùng kiểm cấu trúc thay phép chạy Kaggle. Chỉ dùng [kiểm gộp](../../scripts/v38/audit21.py) và [bảng](../../scripts/v38/report21.py) khi có đầy đủ biên nhận.

### Kiểm trước screen08

Một lược đồ mới và phép đổi tỷ lệ ma trận, xem [phản biện](SELF_REVIEW_SCREEN08_DESIGN.md). Tại máy điều phối, dùng `"$P" -B -m unittest scripts.v38.test_screen08` kiểm việc đóng gói và xử lý các biên nhận giả định. Việc kiểm số chỉ trên Kaggle sau khi có đăng ký ở origin. Các số dựng không được đưa vào bảng kết quả phát triển.

### Kiểm miền sai số của screen09

[Thiết kế](SELF_REVIEW_SCREEN09_DESIGN.md) và [mô đun](../../scripts/v38/attribute_panel.py) chỉ đọc trường lỗi ở từng đoạn sau khi có bản ghi khóa quyết định. Dùng `"$P" -B -m unittest scripts.v38.test_screen09` để kiểm kiểu trường, khóa và biên nhận giả định. Không mở nhạc hoặc đo ở máy điều phối.

### Kiểm giao metadata

Dùng `"$P" -B -m scripts.v38.fma_joint_fields` và `"$P" -B -m scripts.v38.openmic_scope` với bộ đệm SC203. Đọc lại danh mục FMA, tệp checksum và danh sách phân hoạch OpenMIC đã khóa SHA, không lấy âm thanh, nhãn từng bài hay đặc trưng âm nhạc. Mặc định chỉ so biên nhận. [Phản biện phạm vi](SELF_REVIEW_FMA_JOINT.md). Đối chiếu kiểm thử giả lập bằng `"$P" -B -m unittest scripts.v38.test_fma_joint`.

### Đối chiếu bản C với cấu hình TeX tách riêng

Hai lần dựng tiếp theo dùng HOME mới, tắt shell escape, chỉ truyền biến đường dẫn cần thiết cho các tiến trình TeX và ghi tệp đầu vào của lần chạy cuối. Từ bản có công cụ kiểm này và nội dung bài qua R17, đặt tên thư mục chưa sử dụng.

```sh
python3 -B -S -m scripts.v38.build_paper --through r17 --tag check-c-01 --isolated
python3 -B -S -m scripts.v38.build_paper --through r17 --tag check-c-02 --isolated
python3 -B -S -m scripts.v38.paper_inputs check-c-01 check-c-02 --check-record r17
```

[Biên nhận](paper/build_inputs_r17.json) dùng đúng nội dung bài tại 3d841ad. [Hàm kiểm](../../scripts/v38/paper_inputs.py) đối chiếu 58 đầu vào của tác giả với Git, tám tệp phụ thuộc riêng, 106 tệp TeX hệ thống và ba tệp trung gian. Danh sách đầu vào của hai lượt này khớp nhau. Bài chính, phụ lục và ZIP vẫn khớp các mã băm của cross-05 và cross-06. Đây là hai lần dựng trên cùng máy. Biên nhận có thể khác nếu dùng bản phân phối TeX khác dù chữ hiển thị trùng nhau. Bỏ --check-record r17 để xem biên nhận tại máy đó. Không đổi SHA tệp gốc để làm khớp.

### Kiểm bảng tại điểm quan sát

[screen10](SELF_REVIEW_SCREEN10_DESIGN.md) dùng đúng các CSV ở 3d841ad và tỷ số thuộc tính từ kết quả gốc cùng các giao thức, không đọc nhạc. Chạy `"$P" -B -m unittest scripts.v38.test_screen10` để kiểm cấu trúc. Số phải được kiểm trên Kaggle sau khi đăng ký. Chỉ tái lập phép so điểm từ bảng, không thể khôi phục toàn bộ CI từ các giá trị trung bình.

### Gói đối chiếu số tổng hợp qua bản C

Tại máy điều phối dùng `"$P" -B -m scripts.v38.replay_bundle --tag cross-reviewer-01`. Lệnh kiểm cả bằng chứng Kaggle và mã băm bảng nguồn tại 3d841ad, ghi mới hoặc đối chiếu tệp ZIP đã có. [Biên bản](SELF_REVIEW_SCREEN10.md). Gói gồm 12 mục, không có tệp nhạc, trọng số, dữ liệu theo đoạn hay thông tin tài khoản. Người kiểm tra chỉ cần Python chuẩn để đối chiếu bảng. Theo giới hạn dự án, phép kiểm số đã thực hiện trên Kaggle. Không dùng công cụ này để suy ngược CI hoặc FAD. Đây là tệp nội bộ riêng, không tự động đính kèm bài.

### Dữ liệu định dạng AAM

Các lệnh `"$P" -B -m scripts.v38.aam_directory` và `"$P" -B -m scripts.v38.aam_format` so tệp lưu riêng với các SHA trong Git. Mặc định không dùng mạng. [Kiểm](SELF_REVIEW_AAM_FORMAT.md) chỉ dùng thông tin ZIP và các trường định dạng, không đọc hoặc phát khung tín hiệu. Lệnh `"$P" -B -m unittest scripts.v38.test_aam_format` dùng header giả định.

### Lịch sử dùng nguồn và kiểm kết luận thành phần

Trên máy có hai checkout và tệp SigSep đã ghim, chạy `"$P" -B -m scripts.v38.musdb_history` để đối chiếu [biên nhận gộp](musdb_history.json). [Phạm vi](SELF_REVIEW_MUSDB_HISTORY.md) chỉ gồm các khóa thuộc EXT.

Các trình báo cáo R18, R20 và R21 dùng [đối chiếu thành phần](../../scripts/v38/component_claims.py) sau khi kiểm kết quả đã gộp. Nó đọc cận trực tiếp từ đúng chiều của từng cặp và đối chiếu quyết định chính bằng [eligibility](../../scripts/v38/eligibility.py). Dùng `"$P" -B -m unittest scripts.v38.test_component_claims` để kiểm điều kiện trên dữ liệu dựng. Phép thử tương tác SSIM ở R21 chỉ để mô tả.

### Chẩn đoán R22 về sai số theo từng đoạn

[Thiết kế](SELF_REVIEW_R22_DESIGN.md), [giao thức](../../artifacts/10_extension/v5/post_c3b/r22/protocol.json) và [suy luận về ma trận phổ](../../learn/v38_28_width_covariance.md). Dùng `"$P" -B -m unittest scripts.v38.test_r22_contract` trong môi trường có tệp lỗi R17 đã ghim và bảng Val được phép. Việc dựng lại gói cần quyền đọc các đầu vào riêng này. Trên máy điều phối, [r22_inputs](../../scripts/v38/r22_inputs.py) kiểm tệp, thứ tự và bỏ định danh. Không chạy [r22_worker](../../scripts/v38/r22_worker.py) trên máy điều phối. Phiên riêng dùng lệnh chung của screen_offline, tên mô đun `scripts.v38.round22`, theo thứ tự build, submit một lần, collect. Đối chiếu trạng thái trước từng bước và không gửi lại phiên có biên nhận. Chạy `"$P" -B -m scripts.v38.audit22` sau khi thu. Chỉ thêm phiên vào run_index khi kết quả đã có trong Git. Mỗi ma trận có hàng là thay đổi sai số độ rộng và cột là thay đổi sai số hiệp phương sai. Thứ tự giảm, ngang, tăng. Ô góc phải hàng đầu là biến cố quan tâm.

### Kiểm độ nhạy của phân vị rời rạc

[screen11](SELF_REVIEW_SCREEN11_DESIGN.md) có mô đun điều phối `screen11_dispatch`, kiểm bằng `screen11_audit`. Chỉ nhận gói đúng SHA gốc nếu đã ghim trong Git. Dùng `"$P" -B -m unittest scripts.v38.test_screen11` để kiểm hợp đồng và mã nguồn. Phép tính thứ hạng và khoảng chạy trên Kaggle. Cần đọc đầy đủ kết luận kiểm kỹ thuật bên cạnh kết quả R22.

### R18

Đối chiếu [mạng](../../artifacts/10_extension/v5/post_c3b/r18/training.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r18/receipts.json), [chỉ số](../../artifacts/10_extension/v5/post_c3b/r18/policies.csv) và [bảng](../../artifacts/10_extension/v5/post_c3b/r18/review_tables.md). Trên máy có bộ đệm gốc, chạy `"$P" -B -m scripts.v38.audit18` và `"$P" -B -m scripts.v38.report18` để so tệp theo byte. Trên bản sao Git, chạy `"$P" -B -m scripts.v38.eligibility --through r18` để kiểm lần lượt từng phép chọn. Giữ cột hỗ trợ bằng không của M1. Điểm thấp phạt lượt thiếu không phải hiệu SSIM tại cặp quan sát.

### Kiểm trên phổ dựng

[screen12](SELF_REVIEW_SCREEN12_DESIGN.md) kiểm [frame_contrast](../../scripts/v38/frame_contrast.py). Kiểm cấu trúc qua `"$P" -B -m unittest scripts.v38.test_screen12`. Dùng screen12_dispatch trên tài khoản đã ghim, screen12_audit để đối chiếu. Chỉ mã, mảng dựng và tên trường hợp kiểm, không có dữ liệu âm nhạc.

### Dự phòng R23

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r23/protocol.json) ghim mã liên quan, đầu vào R16 và [screen12](SELF_REVIEW_SCREEN12.md). Kiểm hợp đồng tại máy điều phối bằng `"$P" -B -m unittest scripts.v38.test_r23_contract`. Dùng `python3 -B -S -m scripts.v38.control_roster r23` để xác minh phạm vi. [Bộ điều phối](../../scripts/v38/round23.py) không gửi trước khi T và P đều không có đề cử sau tổng hợp. [Bộ gộp](../../scripts/v38/summary23.py) cần 184 hệ P trên đúng Val, không mở dữ liệu ngoài. Chưa có kết quả và không được tính vào số đã thực hiện.

Dùng `"$P" -B -m scripts.v38.fma_full_directory` với thư mục ZIP64 và metadata đã lưu để kiểm [chỉ mục không cắt](fma_full_directory.json). Tùy chọn --fetch-metadata chỉ lấy thư mục và phần cuối kho khi chưa có trong bộ đệm riêng. Không giải mã âm thanh.

### Kiểm mã băm FMA full

Bản ghi [kiểm trùng](SELF_REVIEW_FMA_FULL.md) dùng tệp checksums công bố. Trên máy có bộ đệm đã ghim, chạy `"$P" -B -m scripts.v38.fma_full_checksums` rồi `"$P" -B -m scripts.v38.fma_full_flags` để kiểm lại ngoại tuyến. Tùy chọn --fetch-metadata chỉ ở bước đầu và chỉ đọc mục văn bản checksums nếu thiếu. Kiểm khóa trùng giả lập bằng `"$P" -B -m unittest scripts.v38.test_full_catalog`. Không dùng kết quả này làm phép xác nhận.

Kiểm hai nguồn đính chính riêng bằng `"$P" -B -m scripts.v38.fma_id3_check`. Mã chỉ đọc bảng tên công khai và metadata đã ghim. [Biên nhận ID3](fma_id3_check.json) tách nghi vấn báo cáo về thời lượng khỏi trùng mã băm.

### Kiểm sau R22

Kiểm `"$P" -B -m scripts.v38.openmic_collisions` với bộ đệm metadata nguyên gốc, so [biên nhận](openmic_collisions.json). Danh sách MD5 và SHA-1 chỉ được so trong cùng loại tệp. [R24](SELF_REVIEW_R24_DESIGN.md) ghim hàm tạo bảng R17 qua SHA đầu vào R22. Kiểm đăng ký bằng `"$P" -B -m unittest scripts.v38.test_r24_contract`. Chỉ chạy worker trong Kaggle theo quy tắc chủ duy nhất và biên nhận. Sau khi có kết quả, `scripts.v38.audit24` đối chiếu phạm vi, dấu, mức biên và SHA.

[Khắc phục mean21](SELF_REVIEW_R21_REPAIR.md) chỉ cho phép phiên r2 sau khi xác minh Git và phiên r1 không có tệp đầu ra. `scripts.v38.test_r21_contract` kiểm gói gốc, SHA gói có chẩn đoán và định danh. Mọi số trong bài chỉ được lấy sau khi kết quả và biên nhận vào Git. Yêu cầu HTTP 429 không được tính là lần chạy.

### R20 và R24 sau khi kiểm biên nhận

[Biên nhận T](../../artifacts/10_extension/v5/post_c3b/r20/receipts.json) có năm kết xuất, ba mạng, tám phần và một lượt gộp. `scripts.v38.audit20` và `scripts.v38.report20` kiểm với kho riêng. Sau khi Git có số và sổ đã nối, dùng `python3 -B -S -m scripts.v38.eligibility --through r20` và `python3 -B -S -m scripts.v38.run_index --through r27 --check`. [R24](../../artifacts/10_extension/v5/post_c3b/r24/result.json) bổ sung bảng trong bản thu cho bài qua T. [Kiểm stem](SELF_REVIEW_R3_STEMS.md) cần kho metadata đã ghim và đúng Git của nhánh Bảo.

### Truy vết hai phép kiểm quyết định

[screen06](SELF_REVIEW_SCREEN06.md) tại b8f942a. Kiểm đăng ký và giá trị băm bằng `"$P" -B -m unittest scripts.v38.test_screen06` ở máy có đủ cache riêng. [Hai cột và các thành phần dùng chung](../../artifacts/10_extension/v5/post_c3b/screen06/bindings.json) đã đối chiếu bằng `"$P" -B -m scripts.v38.screen06_bindings`. Bước này cần các gói riêng của hai lần chạy, chỉ kiểm định danh, cột và SHA. Không chạy lại phiên Kaggle. Có thể kiểm độc lập SHA, biên nhận và sổ phiên từ Git sau khi đã lưu.

### R25 · Phép thêm X

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r25/protocol.json) tại 9684526. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r25/result.json) SHA-256 `3d41afed19c6da5b59c9d9facde77c5d5b5c982c2931051638b4b943c87b1aef`. [CSV](../../artifacts/10_extension/v5/post_c3b/r25/sensitivity.csv) có 37 dòng dữ liệu, giá trị rỗng biểu diễn không xác định. Dùng `"$P" -B -m scripts.v38.report25 --check` kiểm 11 nhóm cũ, từng lần bỏ nguồn, điểm, dấu hiệu và bytes bảng. Lệnh này chỉ đọc số đã lưu. Để so FAD, dùng trường estimate cho hiệu gộp trực tiếp và jackknife_estimate cho tâm dự phòng khi có. Xem [cách đọc](SELF_REVIEW_R25.md).

Phép đo gốc chỉ trên Kaggle. [Ghép đầu vào](../../scripts/v38/r25_inputs.py) yêu cầu kho riêng R06, các điểm panel0 và panel2 đúng biên nhận V37, đầu ra R11 tới R20 và gói gộp R20. Không chứa nhạc. [Worker](../../scripts/v38/r25_worker.py) ràng buộc r25-index.json bằng SHA của plans.json rồi xác minh 29 tệp. [Điều phối](../../scripts/v38/round25.py) chỉ cấp một phiên CPU riêng sau khi xác minh Git, tài khoản, dung lượng, quyền và LEASE. [Kiểm](../../scripts/v38/audit25.py) đối chiếu bằng chứng sau khi thu. Không tải lại hoặc chạy lại các phiên đã xong.

### Truy vết đầu vào X và phiên học R26

[Biên nhận đầu vào X](paper/build_inputs_r25.json) gắn với mã nguồn 5ae0154. Đã tạo từ input-x-iso-04 và 05, kiểm bằng 05 và 06. Dùng `python3 -B -S -m scripts.v38.paper_inputs input-x-iso-05 input-x-iso-06 --check-record r25` trên hai bản dựng đã có. Khi dựng ở nơi khác, thay bằng tên thư mục mới. Có 74 đầu vào tác giả, tám phụ thuộc ghim, 106 tệp hệ thống và ba tệp trung gian. Phiên bản TeX khác có thể tạo biên nhận khác.

[R26](../../artifacts/10_extension/v5/post_c3b/r26/protocol.json) tại 53849a5. [Kiểm đăng ký](../../scripts/v38/test_r26_contract.py) bằng `"$P" -B -m unittest scripts.v38.test_r26_contract`. [Biên nhận học](../../artifacts/10_extension/v5/post_c3b/r26/training.json) có SHA mạng, thứ tự lô, phiên bản môi trường, thời gian, tài khoản và cửa sổ quyền đọc. Dùng `"$P" -B -m scripts.v38.audit26 training` với đủ bộ đệm riêng. Chỉ kiểm biên nhận, không chạy lại phiên huấn luyện. Bước render sử dụng mạng đã nạp lại đúng từng hệ số. Quyền đọc crop đã thu hồi trước khi đóng gói render. Chưa có phép gộp đủ để chốt.

[Kiểm metadata cổ điển](SELF_REVIEW_R3_CLASSICAL.md) bằng `"$P" -B -m scripts.v38.r3_classical --check`. Cần bản kê JSON của hai kho, CSV công bố cùng bảng ghi công và tài liệu đã ghim. Mã chỉ đối chiếu byte, trường metadata, tên và số lượng. Không tải hoặc giải mã nhạc và không tạo danh sách xác nhận.

### Kiểm phần còn lại của R26

Sau khi thu đủ các phiên, `"$P" -B -m scripts.v38.audit26 final` kiểm các cửa sổ quyền, môi trường, thứ tự đăng ký, đầu vào, ngưỡng và lịch sử mọi lần bỏ bản. `"$P" -B -m scripts.v38.report26` chỉ chép các ước lượng đã đo thành bảng. Dùng --check để kiểm lại. Không chạy hai lệnh trước khi phiên summary hoàn tất. Sau khi lưu đủ biên nhận vào Git, có thể dùng `python3 -B -S -m scripts.v38.eligibility --single r26` để ghép các mốc PQ cũ đã định danh với kết quả gọn. Phép này không tuyên bố các vòng có mã nhỏ hơn đã xong. Không dùng --through r26 khi P và R23 chưa hoàn tất.

[Kiểm X trong phép xác nhận tương lai](SELF_REVIEW_SCREEN13_DESIGN.md) gồm `"$P" -B -m unittest scripts.v38.test_screen13` cho cấu trúc và một phiên Kaggle CPU trên số dựng đã đăng ký riêng. Không thay thế dữ liệu R3. Sau commit biên nhận học R26 dùng `"$P" -B -m scripts.v38.control_roster r26 --verify-cache` để kiểm các SHA đã ghim. Sổ qua R25 vẫn kiểm với --through r25 cho tới khi có kết quả gộp R26.

### Đọc kết quả không theo thứ tự hoàn tất

Dùng `python3 -B -S -m scripts.v38.review_order` để [đọc thứ tự xét](../../scripts/v38/review_order.py) từ các bản ghi trên Git. Kiểm lần lượt các vòng đã đóng tới T. Với P, R23 và R26, khi chưa có cặp biên nhận và kết quả thì báo pending. Nếu mới có một trong hai tệp thì dừng đối chiếu do chứng cứ chưa đồng bộ. Trường earlier_unresolved liệt kê các vòng ưu tiên trước còn chờ kết quả, có đề xuất cần xét riêng hoặc chưa có bản phản biện. Trường review_record chỉ xác nhận tệp có mặt. Không kết luận có thể mở R3 từ một dòng, không dùng kiểm tra này để cấp phiên hay chạm tập khóa.

### Biên nhận khả năng cấp phiên cùng tập nguồn

[Đối chiếu](SELF_REVIEW_R21_INPUTS.md) gắn [tệp chứng cứ mới](../../artifacts/10_extension/v5/post_c3b/r21/service_evidence.json) với [lịch sử gốc](../../artifacts/10_extension/v5/post_c3b/r21/dispatch_hold.json). Dùng `"$P" -B -m scripts.v38.service21 check` khi có bộ đệm riêng để đối chiếu lịch sử, tên, SHA và loại phiên. Không tự tạo lại biên nhận. Kiểm hợp đồng bằng `"$P" -B -m unittest scripts.v38.test_service21`. Việc kiểm không đặt lịch hay cấp quyền.

[Phạm vi URL ghi công](SELF_REVIEW_FMA_ATTRIBUTION.md) được kiểm bằng `"$P" -B -m scripts.v38.fma_attribution` với bộ đệm của các lần kiểm FMA trước và văn bản CC đã ghim. Không dùng --new khi biên nhận đã có. Kiểm ba tình huống trùng chéo độ dài, trùng tên khác ID và cùng nghệ sĩ nhiều nhãn bằng `"$P" -B -m unittest scripts.v38.test_fma_attribution`.

### Kiểm liên thông và độ nhạy với điểm gãy

Chạy `"$P" -B -m scripts.v38.catalog_recheck --verify`, rồi `"$P" -B -m scripts.v38.credit_components` trên bộ đệm ghi công. [Biên nhận nhóm](credit_components.json) chỉ giữ số lượng. Các lần kiểm cùng URL khác ngày giữ mã riêng và SHA của từng lần đọc.

[R27](SELF_REVIEW_R27_DESIGN.md) ghim [kho R25](../../artifacts/10_extension/v5/post_c3b/r25/receipt.json) và mọi mã phụ thuộc. Dùng `"$P" -B -m unittest scripts.v38.test_r27_contract` để kiểm hợp đồng. Chỉ bản dựng trên Kaggle mới chạy phép tính. Trình tự là round27 build, submit, collect, rồi audit27. Xem LEASE và trạng thái trước, không gửi lại phiên đã có. Bộ kiểm phải xác nhận riêng cận, hỗ trợ, mọi điểm đầy đủ và 80 lần bỏ bản của từng trường hợp theo [giao thức](../../artifacts/10_extension/v5/post_c3b/r27/protocol.json).

[Biên nhận R27](../../artifacts/10_extension/v5/post_c3b/r27/receipt.json) đã kiểm. Từ kho có lịch sử Git, chạy `"$P" -B -m scripts.v38.report27 --check` để kiểm 37 hàng, 11 hồ sơ đối chứng, R25, 5.994 điểm và các cờ hỗ trợ. Không chạy lại công việc trên Kaggle.

Với [tiêu đề Musopen](SELF_REVIEW_MUSOPEN_HEADERS.md), dùng `"$P" -B -m scripts.v38.musopen_format` để đối chiếu ngoại tuyến. Tùy chọn `--fetch` chỉ lấy các tiêu đề còn thiếu từ danh mục ghim. [Bốn kiểm thử](../../scripts/v38/test_musopen_format.py) dùng tiêu đề giả và phản hồi HTTP giả.

### R28 · Chọn giữa hai bộ xử lý đã có

Xem [phản biện thiết kế](SELF_REVIEW_R28_DESIGN.md) và [giao thức](../../artifacts/10_extension/v5/post_c3b/r28/protocol.json). Máy điều phối cần kho riêng của R16 và R25, không có nhạc mới. Dùng `"$P" -B -m unittest scripts.v38.test_r28_contract scripts.v38.test_review_order`. [Mã ghép](../../scripts/v38/stage28.py) xác minh thứ tự, hai đầu cùng một SHA mạng, hai tập embedding và tám phần FAD. Mỗi vai trò dùng đúng một biên nhận. Kiểm Git trên origin, API, quyền, sổ, quota, thư mục ý định và ACK trước khi thao tác. Chỉ trên phiên chưa có, trình tự là stage28 prepare, upload và verify, round28 build, submit và collect, audit28 rồi report28 và --check. Đối chiếu lại kết quả đã có bằng report28 --check. Sau commit kết quả mới chạy eligibility --single r28, review_order và kiểm sổ. Không coi phiên chạy thành công là đủ điều kiện đề cử.

[screen14](SELF_REVIEW_SCREEN14_DESIGN.md) kiểm 182 hệ dựng, không đọc điểm phát triển. Dùng `"$P" -B -m unittest scripts.v38.test_screen14` để kiểm sơ đồ, quyền, chữ ký và lỗi cấu trúc. Trình tự cho duy nhất một phiên hợp lệ là screen14_dispatch build, submit, collect, sau đó screen14_audit. Có ý định hoặc ACK thì kiểm biên nhận trước, không gửi lại.

Đối chiếu [biên nhận dựng có R27](paper/build_inputs_r27.json) trên mã 4b8a8c9. Hai bản projection-iso-03 và 04 tạo biên nhận, bản 04 và 05 kiểm lại. 76 tệp nguồn, tám phụ thuộc ghim, 106 tệp TeX hệ thống và ba tệp trung gian. Sau hai lần dựng mới trên cùng hệ thống, dùng `python3 -B -S -m scripts.v38.paper_inputs verify-t-01 verify-t-02 --check-record r27` trên đúng revision của bản giấy. [screen14](SELF_REVIEW_SCREEN14.md) đã hoàn tất, không gửi lại.

### R21, R26 và bước kỹ thuật R23

- [R21](SELF_REVIEW_R21.md) đủ dữ liệu và biên nhận, đã chạy audit21 và report21. Giữ một lần gián đoạn ở mã băm đầu tiên cùng toàn bộ lịch sử các yêu cầu không được cấp phiên. Bốn quyền đều thu hồi và kiểm ở cả hai phía. Không tạo lại quyền.
- [R26](SELF_REVIEW_R26.md) đã chạy audit26 final, report26 và report26 --check. Thời gian huấn luyện tách khỏi kết xuất và phân tích. Dùng `python3 -B -S -m scripts.v38.eligibility --single r26` sau commit. Không dùng --through r26 khi R23 chưa có kết quả.
- [R23](SELF_REVIEW_R23_REPAIR.md) có một phiên sum23 dừng trước xử lý và hai lần log23 chưa được cấp. Đây là mốc trước khi xử lý xong. Xem [quyết định sau khi thu đủ](SELF_REVIEW_R23.md). Dùng `"$P" -B -m unittest scripts.v38.test_recovery23 scripts.v38.test_r23_contract`. Không đưa ghi chép máy chủ vào Git. Không thay điều kiện trước khi ước lượng.

### Đối chiếu đầu vào của bản 40 ứng viên

[Biên nhận của 1bd800a](paper/build_inputs_r28.json) được tạo bằng `python3 -B -S -m scripts.v38.paper_inputs forty-iso-07 forty-iso-08 --new-record r28` sau khi đã lưu mã. Không tạo lại biên nhận đó. Ở revision 1bd800a, sau khi dựng lại hai bản bằng --through r21, dùng `python3 -B -S -m scripts.v38.paper_inputs verify-forty-01 verify-forty-02 --check-record r28`. Đã đối chiếu trên 08 và 09. Trên cùng hệ thống có 91 tệp nguồn, 8 phụ thuộc ghim và 106 tệp hệ thống. Không suy ra khả năng tái lập trên máy khác.

### Kiểm kỹ thuật bảo toàn quan hệ giữa hai kênh

[screen15](SELF_REVIEW_SCREEN15.md) kiểm ma trận của từng dải. [screen16](SELF_REVIEW_SCREEN16_DESIGN.md) kiểm đường tổng hợp và PCM24. Dùng `"$P" -B -m unittest scripts.v38.test_screen15 scripts.v38.test_screen16` để kiểm liên kết, phân quyền, gói nguồn và biên nhận giả lập. Không thực thi hàm xử lý tín hiệu trên máy điều phối. Các mô đun screen15_dispatch và screen16_dispatch chỉ dùng qua ba thao tác build, submit, collect trong thư mục riêng, một phiên mỗi bản đăng ký. Sau khi COMPLETE, đọc hai tệp JSON bằng mô đun audit tương ứng. Không chạy lại phiên đã có.

### Kiểm cập nhật mẫu ICME ngày 17/12

Với bộ đệm riêng đã có, chạy `"$P" -B -c 'from scripts.v38.catalog_recheck import validate_sources; print(validate_sources())'` để đối chiếu URL, kích thước và SHA với [sổ nguồn](source_checks.csv). So các đoạn hướng dẫn trong r29-author.html với check28-icme-author.html. So nội dung thẻ pre sau khi bỏ khoảng trống hai đầu giữa r29-sps-template.html và icme27-kit. SHA của r29-sps-paper.pdf phải khớp trường inputs.conferencekit của [biên nhận](paper/template_comparison.json). Ở bản dựng forty-iso-09, main.log xác nhận ieeeconf v1.1, 10pt và chế độ ẩn danh. Các bước này không xác minh được từng byte của tệp lớp gốc.

### Kiểm ghép đối chứng theo thứ hạng

Kiểm [đăng ký screen17](../../artifacts/10_extension/v5/post_c3b/screen17/protocol.json) với `"$P" -B -m unittest scripts.v38.test_screen17`. Đối chiếu danh sách bằng control_roster riêng cho r23 và r29. Trên Kaggle, [mã thử](../../scripts/v38/screen17_worker.py) dùng các tham số và trường quan sát dựng. Kiểm [biên nhận](../../scripts/v38/screen17_audit.py) sau khi phiên đã hoàn tất. Không chạy lại hoặc ghép tệp của một ứng viên vào tập đối chứng của ứng viên khác.

### Nguồn bằng chứng R31 trước khi gộp

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r31/protocol.json) tại 6798e8b và [biên nhận](../../artifacts/10_extension/v5/post_c3b/r31/training.json) ghi seed, thứ tự crop, đầu vào, môi trường, lịch sử hàm mất mát và cửa sổ đọc. Dùng `"$P" -B -m scripts.v38.audit31 training` khi đã có đủ bộ đệm riêng. Mã băm SHA-256 của network.npz là `6f414380ede39d457d14d69acd6d71cfba1e0051b0af12858f76af1b4242970e`. Chỉ kiểm tệp đã thu. Không cấp lại quyền. Sau khi biên nhận đã có trong Git, `"$P" -B -m scripts.v38.control_roster r31 --verify-cache` đối chiếu các mạng phụ thuộc, không chạy suy luận.

### Đối chiếu bản sau shape23

Nguồn tại bc90962. Ở revision này dùng --through r23 và hai tên verify-shape-01, verify-shape-02. Sau đó chạy `python3 -B -S -m scripts.v38.paper_inputs verify-shape-01 verify-shape-02 --check-record r23`. Biên nhận build_inputs_r23.json được tạo bằng shape-iso-04 và 05, kiểm lại bằng 05 và 06, cùng máy. So 95 tệp nguồn, 8 phụ thuộc đã ghim và 106 tệp hệ thống. Không thay biên nhận để khớp môi trường khác.

### Chỉ mục SMD v2.1

Trên máy điều phối có bộ đệm riêng, chạy `"$P" -B -m scripts.v38.smd_directory --check` để đối chiếu [biên nhận](smd_directory.json). Hai tệp trong thư mục `$K/screening/smd-v21` là meta.json và central-directory.bin. Tệp thứ hai gồm chỉ mục 30.691 byte tại 3.225.258.111 và 22 byte cuối. Chỉ dùng hai phần đã lưu. Mã không giải nén tệp thành viên. Dùng `"$P" -B -m unittest scripts.v38.test_smd_directory` để kiểm các trường hợp sai trên tiêu đề dựng. Đối chiếu SHA các tài liệu qua source_checks.csv. Không có dữ liệu xác nhận trong Git.

### Kiểm thiết kế chỉnh pha và chuẩn bị bảng kết quả

Chạy `"$P" -B -m unittest scripts.v38.test_screen18 scripts.v38.test_followup_tables` cho các hợp đồng, không tạo đầu ra nghiên cứu. [screen18](../../artifacts/10_extension/v5/post_c3b/screen18/protocol.json) ghim thư viện và bộ dựng của screen16, cộng [phép xoay](../../scripts/v38/phase_step.py) và [bộ kiểm](../../scripts/v38/screen18_worker.py). Chỉ thực thi số học trên Kaggle riêng. [Bộ đối chiếu](../../scripts/v38/screen18_audit.py) chỉ đọc biên nhận đã thu.

[Phần định dạng bảng](../../scripts/v38/followup_tables.py) lấy dữ liệu từ Git qua committed_panel sau khi có phản biện và đủ biên nhận. Phần này chưa được đưa vào bản dựng bc90962. Dữ liệu giả trong kiểm thử không phải ước lượng. Cột khoảng có điều kiện bỏ lượt thiếu hỗ trợ. Cận quyết định dùng toàn bộ lượt theo giao thức. Khoảng FAD của hiệu ghép theo lượt lấy từ paired_percentile_ci95. Các số đo ngoài PQ và SSIM có thể trống với hệ lịch sử. Không thay chỗ trống bằng 0.

### Ghép đầu ra R31 cho tập có mã mới

Chạy `"$P" -B -m unittest scripts.v38.test_screen19` để đối chiếu [đăng ký](../../artifacts/10_extension/v5/post_c3b/screen19/protocol.json), mã gói và kiểm biên nhận giả. [Bộ kiểm](../../scripts/v38/screen19_worker.py) chỉ chạy trên Kaggle. Nguồn của thứ tự hệ là fresh_panel31.from_git tại bản có biên nhận học. Chỉ sử dụng mã trường tự tạo. Không chạy trên tập thật.

### Đối chiếu kết quả screen18 và screen19 mà không cấp lại phiên

Từ gốc kho, chạy đoạn sau bằng Python của môi trường điều phối. Đọc trực tiếp các tệp đã lưu trong Git. Hàm verify_result kiểm điều kiện trong giao thức, không chạy lại mã xử lý tín hiệu hoặc tái tạo ma trận.

```python
import hashlib, json, subprocess
from scripts.v38 import screen18_audit, screen19_audit

for name, module in [('screen18', screen18_audit), ('screen19', screen19_audit)]:
    root = 'artifacts/10_extension/v5/post_c3b/' + name + '/'
    def saved(k):
        return subprocess.check_output(['git', 'show', 'HEAD:' + root + k + '.json'])
    spec, data, rec = (saved(k) for k in ['protocol', 'result', 'receipt'])
    receipt = json.loads(rec)
    proof = receipt['proof']
    assert hashlib.sha256(spec).hexdigest() == proof['protocol']
    assert hashlib.sha256(data).hexdigest() == proof['payload']
    assert proof['revision'] == receipt['protocol_commit']
    assert spec == subprocess.check_output(['git', 'show', proof['revision'] + ':' + root + 'protocol.json'])
    result = json.loads(data)
    module.verify_result(result, json.loads(spec))
    assert result['passed'] is True
    print(name, len(result['cases']), proof['payload'])
```

Kỳ vọng 12 và 3 trường hợp. Xem [kiểm pha](SELF_REVIEW_SCREEN18.md) và [kiểm ghép cột](SELF_REVIEW_SCREEN19.md). Không gọi lệnh submit hoặc collect. Sau khi có biên nhận trong Git, nối sổ theo thứ tự LEASE cuối của từng vòng và kiểm toàn bộ bằng run_index --through r28 --check tại mốc này.

### R32 · Đối chứng theo pha

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json) và [phản biện](SELF_REVIEW_R32_DESIGN.md). Chạy `"$P" -B -m unittest scripts.v38.test_r32_contract` trong môi trường điều phối có bộ đệm cũ. Xem [mã khóa](../../scripts/v38/r32_lock.py) để đọc quyết định. Không tạo lại đăng ký. Dùng `round32.protocol(True)` sau khi đẩy để kiểm lại Git. Hai gói shared và separate dùng cùng mạng R16 và một biên độ từ free29. Không có bước học mới.

[Điều phối](../../scripts/v38/round32.py) chỉ nhận đầu ra khớp định danh, mã và phiên bản riêng tư đã cấp. [Ghép](../../scripts/v38/stage32.py) kiểm riêng từng bảng SHA free29 với R29 và cả hai bộ biên nhận cũ trên origin. Gói đo gồm sáu khối embedding, một bảng điểm và một bảng chẩn đoán, cộng danh mục. [Tổng hợp](../../scripts/v38/summary32.py) chỉ chạy trên CPU Kaggle riêng. Sau khi thu đủ, dùng audit32 rồi report32 và report32 --check. Sau khi đã lưu kết quả, biên nhận và phản biện trong Git, đối chiếu bằng eligibility --single r32 và review_order. Chưa có kết quả tại mốc đăng ký. Không chạy lại lệnh gửi khi tái lập các bảng.

[Chỉ mục](run_index.csv) đã có thêm hai dòng screen18 và screen19 từ e0e5fba và giữ nguyên tiền tố 226 dòng phiên. Lệnh run_index --through r28 --check tại mốc đó đối chiếu đủ 228 phiên.

### Kiểm danh mục piano và danh sách hệ của R32

Trong môi trường điều phối đã lưu bản CSV MAESTRO và các bản mô tả ở [bảng nguồn](source_checks.csv), dùng các lệnh sau. Phần SMD cần hai khối chỉ mục đã kiểm, không cần WAV hoặc điểm. Cờ --check đối chiếu với [bản lưu](smd_repertoire.json) và không ghi lại.

```sh
caffeinate -i "$P" -B -m scripts.v38.smd_repertoire --check
caffeinate -i "$P" -B -m scripts.v38.fresh_panel32
caffeinate -i "$P" -B -m scripts.v38.control_roster r32 --verify-cache
caffeinate -i "$P" -B -m unittest scripts.v38.test_smd_repertoire scripts.v38.test_fresh_panel32 scripts.v38.test_followup_tables
```

Đối chiếu [số tên theo từng phần](SELF_REVIEW_SMD_REPERTOIRE.md) và [mã danh sách](R3_CONTROL_DEPENDENCIES.md). Các kiểm của [bảng kế tiếp](../../scripts/v38/followup_tables.py) dùng dữ liệu giả. Dữ liệu thật chỉ được xuất sau khi đủ gói chấm, gói đối chứng, phản biện riêng và lịch sử trên Git. R32 cần hai vòng trước, một mốc free29 và 15 hàng chẩn đoán.

### R33 · Chẩn đoán sau kết luận R23

[Thiết kế](SELF_REVIEW_R33_DESIGN.md) và [khóa](../../scripts/v38/r33_lock.py). Không chạy lệnh tạo lại giao thức. Với bộ đệm và biên nhận R21, R23, R25, R27 đã xác minh, dùng `caffeinate -i "$P" -B -m unittest scripts.v38.test_r33_contract`. Sau khi đã đẩy, kiểm `scripts.v38.round33.protocol(True)` và `scripts.v38.round33.audit()` sau khi dựng gói. Chỉ cho phép [worker](../../scripts/v38/r33_worker.py) đo trên Kaggle. Bảng ghép theo thứ tự R23 được tạo trong bộ nhớ từ 10 đầu ra đã có biên nhận. Không đưa tệp này vào Git. Chỉ thu một lần khi COMPLETE, kiểm lại bằng audit33 trước khi kết luận.

#### R33 sau sửa chỉ số

Bản đăng ký ban đầu chỉ dùng để kiểm sự cố. Không tạo lại hoặc cấp lại r1. [Bản sửa](../../artifacts/10_extension/v5/post_c3b/r33/repair.json) ghim mã gốc, lỗi và biểu thức thay thế. Dùng `scripts.v38.repair33.protocol(True)` và `scripts.v38.repair33.audit()` để kiểm gói r2 khi có. Bằng chứng riêng cần có log cũ và hai gói, không nạp log lên Git. [Kiểm thử](../../scripts/v38/test_r33_recovery.py) chỉ kiểm biên nhận và gói trong bộ nhớ.

Sau khi có biên nhận và kết quả r2, kiểm bảng từ Git bằng `caffeinate -i "$P" -B -m scripts.v38.report33 --check`. [Bộ kiểm](../../scripts/v38/audit33.py) đối chiếu phân nhóm, dấu, mã đối chứng, điểm và lần bỏ bản với R23. [Bộ xuất](../../scripts/v38/report33.py) giữ ô trống khi E thiếu miền. gap_intervals gồm 12 đại lượng, gap_omissions có 80 hàng theo thứ tự đã ghim, gap_signs là bảng dấu, gap_optimizers đếm từng cặp và gap_partition ghi bốn nhóm trong các lần M không dương. Không có phép chọn V5 ở R33.

Đã thu xong r2. [Phản biện R33](SELF_REVIEW_R33.md) đối chiếu năm bảng với kết quả. Để kiểm dạng bảng cho bản thảo sau khi đã lưu phản biện trong Git, dùng `"$P" -B -S -c 'from scripts.v38.gap_tables import reviewed; print(reviewed())'`. [Mã](../../scripts/v38/gap_tables.py) chỉ dùng thư viện chuẩn và kiểm phiên bản nguồn. Nếu gọi từ chương trình tạo bảng chạy bằng -m, truyền vào hàm đọc committed và sổ SOURCES của chương trình đang chạy. Chưa thay đổi PDF ở mốc này.

[Kiểm SMD theo năm](SELF_REVIEW_SMD_CHRONOLOGY.md) dùng cùng bộ đệm như smd_repertoire và chỉ mục thư mục đã ghim. Chạy `python -B -m scripts.v38.smd_chronology --check` trên môi trường điều phối. [Biên nhận](smd_chronology.json) có SHA-256 37d6c4d4b89d31af3e883b0755707a68ee5eedc7c51d15eb1207dc074a21f42a. Hai cách nối tên và năm đều giữ mục không đọc được mã. Không yêu cầu tệp thành viên ZIP.

## Nơi chạy các phiên CPU còn mở

[Phụ lục vận hành](../../artifacts/10_extension/v5/post_c3b/primary_reduction/transport.json) thay địa chỉ cho bốn phiên chưa cấp. Xem [phản biện](SELF_REVIEW_PRIMARY_REDUCTION.md). Đối chiếu mã điều phối bằng primary_store.declaration và bản đã đẩy bằng primary_store.released. Chỉ bản sao của các tệp số đã khóa được gắn lên tài khoản đang dựng. Không dùng các lệnh gửi hoặc tải lên theo địa chỉ cũ. Các tệp protocol.json, mã xử lý và gói đầu vào trong kernel vẫn giữ nguyên. Giữ tất cả biên nhận đã phát hành. Chỉ đánh giá kết quả mới sau khi có đủ kiểm tra nguồn và đầu ra.

## Kiểm R29 và danh mục ngày 17/12

Từ Git, kiểm SHA kết quả với [biên nhận](../../artifacts/10_extension/v5/post_c3b/r29/receipts.json), dùng môi trường điều phối với Python -B để chạy các mô-đun scripts.v38.report29 --check, scripts.v38.eligibility --single r29 và scripts.v38.review_order. Với bộ đệm đã xác minh, scripts.v38.guard_changes r29 --check đối chiếu thứ tự 560 đoạn, mã băm tệp và trích toàn bộ trường hợp đảo cờ thuộc tính. [Bảng](../../artifacts/10_extension/v5/post_c3b/r29/guard_changes.json) chỉ chứa sai số đã đo. [Thay đổi nơi gộp](SELF_REVIEW_PRIMARY_REDUCTION.md) áp dụng cho phiên thứ hai. Hai kho số có bảng kê đã kiểm từ chương trình trên Kaggle. Không cấp lại phiên, quyền đọc hay tạo lại kho.

Với kho cục bộ đã ghim, scripts.v38.smd_western --check kiểm lại [200 hàng](smd_western.json). scripts.v38.fma_cc0_pages kiểm [ba trang](fma_cc0_pages.json) từ [danh mục nguồn](source_checks.csv), metadata, checksum, ghi công. Đòi đúng phiên bản tệp HTML và URL kèm theo, không tải lại. [Biên nhận bản thảo R33](paper/build_inputs_r33.json) tại e34d188 trỏ tới các đầu vào trước R29. Không dùng lại mã của bản cũ để chứng nhận bản sau.

## Kiểm độ nhạy R30

Chạy trên nhánh có [bản khóa](../../artifacts/10_extension/v5/post_c3b/r30/bindings.json) tại 4cc7f9e, [biên nhận](../../artifacts/10_extension/v5/post_c3b/r30/receipt.json), phản biện và kết quả. Giữ nguyên thứ tự nguồn và kho R25. Các lệnh sau chỉ đọc trên máy điều phối.

```sh
caffeinate -i "$P" -B -m scripts.v38.report30 --check
caffeinate -i "$P" -B -m unittest scripts.v38.test_primary_ledger scripts.v38.test_r30_release scripts.v38.test_common_tables
```

Đối chiếu [tệp CSV](../../artifacts/10_extension/v5/post_c3b/r30/projection.csv) theo bộ ba vòng, hệ và danh sách đối chứng. Cột upper trống khi không bảo đảm khớp. Nguồn số là đầu ra CPU đã lưu. Các cận cùng dùng hệ số hiệu chỉnh trên 8.274 cặp. Bản sao của R25 gắn trên chủ mới khớp prior_stage đã khóa trong biên nhận R29. Đối chiếu cả lệnh cấp và SHA bảng kê gốc trước khi đọc số. [Biên nhận đầu vào bản có R29](paper/build_inputs_r29.json) được tạo từ hai bản dựng rồi kiểm lại với bản thứ ba. Không lấy đó làm biên nhận cho kết quả R30.

## Kiểm R31

Đối chiếu [mạng và quyền](../../artifacts/10_extension/v5/post_c3b/r31/training.json) với lần học ở đầu [biên nhận](../../artifacts/10_extension/v5/post_c3b/r31/receipts.json). Dùng Python -B chạy scripts.v38.report31 --check, scripts.v38.eligibility --single r31 và scripts.v38.review_order sau khi có kết quả trên nhánh. Lệnh scripts.v38.guard_changes r31 --check cần bộ đệm có mã băm khớp, chỉ đọc lại hàng có cờ thay đổi. Kiểm ba bảng và CSV từ hàm format_panel trong scripts.v38.followup_tables. Chỉ dựng bản có kết quả mới từ commit có cả hai phản biện R30 và R31. Không chạy lại bất kỳ phiên huấn luyện, chấm, tổng hợp hay cấp quyền nào.

## Kiểm screen20 và quyền nguồn

Đối chiếu [kết quả](../../artifacts/10_extension/v5/post_c3b/screen20/result.json) với payload của [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen20/receipt.json), rồi kiểm protocol_commit, thời gian, mã phiên và [dòng cấp](LEASE.md). Các mô-đun unittest scripts.v38.test_screen20 và scripts.v38.test_common_tables chỉ kiểm tính nhất quán hợp đồng và đầu vào bảng. Không chạy lại tín hiệu. Xem [giới hạn sau xuất](SELF_REVIEW_SCREEN20.md). Bộ đệm 341 bản ghi nguồn gồm [các trang điều khoản FMA](../../learn/v38_50_fma_permissions.md). Kiểm SHA tài liệu không xác nhận quyền sử dụng bản thu.

## Kiểm thiết kế R34

Dùng môi trường điều phối với caffeinate -i và Python -B để chạy unittest scripts.v38.test_r34_contract. Bộ kiểm chỉ xét mã băm, gói, nhánh quyền và các bản ghi giả. [Mã điều phối](../../scripts/v38/round34.py) dùng bộ giải đã đối chiếu byte với screen20 ngoài điều kiện đường dẫn, [bộ dựng](../../scripts/v38/render34.py) cần 560 mã đã đo của từng hệ b100k5 và free29. Không chấm lại hai hệ đó. [Bộ gộp](../../scripts/v38/summary34.py) dùng bộ số R25 và R32 có kiểm SHA, ba đầu ra Kernel riêng và chữ ký của từng phép đo. Gói chỉ sẵn sàng khi đủ các bằng chứng đã khóa trước đó. Không tạo lại giao thức, cấp phiên hoặc mở dữ liệu từ các bước kiểm trên máy này.

### Kiểm tại máy điều phối trước khi gửi R34

Chạy `caffeinate -i "$P" -B -m unittest scripts.v38.test_dispatch34_render scripts.v38.test_r34_contract` để tái hiện lỗi đường dẫn và kiểm bản sửa bằng dữ liệu giả. Các ca này không gọi dịch vụ. Đối chiếu [biên bản và SHA](SELF_REVIEW_R34_PREFLIGHT.md). Giao thức và mã gửi lên Kaggle giữ nguyên. Điều phối lần đầu của từng phiên dựng dùng dispatch34_render, phần tổng hợp dùng round34. Không thực hiện lệnh cấp khi tái lập sổ hoặc kiểm kết quả.

### Đối chiếu kế hoạch và danh mục trước R3

Chạy lần lượt các môđun `scripts.v38.fresh_panel34`, `scripts.v38.control_roster r34 --verify-cache` và `scripts.v38.bach_catalog --check` dưới caffeinate với Python -B. Cần bản lưu metadata đã kiểm theo [sổ SHA](source_checks.csv), hồ sơ ghi công, metadata MAESTRO cũ và trọng số cố định. Kiểm thử bằng unittest với scripts.v38.test_fresh_panel34, scripts.v38.test_waveform_ledger và scripts.v38.test_bach_catalog. Không tạo danh sách xác nhận từ các mã trùng. Chỉ nối sổ run_index sau khi có biên nhận đầy đủ trong Git. Lần dừng trước lệnh gửi không phải một phiên tính.

## Kiểm danh mục AlbumDB và ChoraleBricks

`caffeinate -i "$P" -B -m scripts.v38.album_catalog --check` đối chiếu [biên nhận](album_catalog.json) theo [sổ nguồn](source_checks.csv), hồ sơ ghi công hiện có và hai tệp riêng directory.bin, capture.json tại $K/screening/albumdb-v1. [Phản biện](SELF_REVIEW_ALBUM_CATALOG.md) ghi phạm vi và điểm chưa xác minh. Chạy unittest scripts.v38.test_album_catalog để kiểm trường hợp sai định danh, số thứ tự, mục trùng và cách đếm khi thiếu tên. Không tải thêm tệp thành viên.

## Tái kiểm kết quả R32

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r32/receipts.json) dùng [điều phối đã sửa](SELF_REVIEW_PRIMARY_REDUCTION.md). Thay hướng dẫn audit32 của phần đăng ký bằng primary_summary audit r32 tại thời điểm thu. Không dùng lệnh gửi cũ hoặc tạo lại kho. Chạy theo thứ tự dưới đây sau khi có bằng chứng và phản biện trong Git. Lệnh guard_changes cần đầu ra cục bộ đã ghim.

```sh
caffeinate -i "$P" -B -m scripts.v38.report32 --check
caffeinate -i "$P" -B -m scripts.v38.guard_changes r32 --check
python3 -B -S -m scripts.v38.eligibility --single r32
python3 -B -S -m scripts.v38.review_order
```

Đã kiểm 19 phép so ghép, 80 lần bỏ bản và một cờ đổi. [Mã đọc](../../scripts/v38/phase_tables.py) dùng điều kiện dấu chưa làm tròn cho chẩn đoán pha. [Kiểm gói](../../scripts/v38/verify_paper.py) yêu cầu bốn bảng đi cùng hai tệp CSV khi trình bày R32.

## Kiểm danh mục DEAM

Dùng máy điều phối có kho metadata, các biên nhận ghi công và nhánh riêng lịch sử. [Hồ sơ](SELF_REVIEW_DEAM.md) đối chiếu ZIP danh mục của Geneva với ba bảng lịch sử đã ghim. Không có lệnh tải nhạc. Không dùng lệnh tạo lại [biên nhận](deam_history.json).

```sh
caffeinate -i "$P" -B -m unittest scripts.v38.test_deam_history
caffeinate -i "$P" -B -m scripts.v38.deam_history --check
```

## Kiểm lại bản thảo 44 ứng viên

[Biên nhận](paper/build_inputs_r32.json) của 81287fd có SHA-256 `128c775a1ef2062662d806c024a786e7c95cadd64233cbf2d4824c5a2d1b03da`. Đã dùng phase-iso-02 và 03 để lập, 03 và 04 để kiểm. Tại phiên bản đó, dùng hai tên mới cho hai lần build_paper cách ly với `--through r33 --followups-through r32 --isolated`. Thay tên tương ứng trong lệnh paper_inputs sau. Biên nhận đối chiếu 113 tệp tác giả, 8 phụ thuộc ghim, 106 tệp hệ thống và 3 tệp trung gian trên cùng máy. Giữ bản ghi cũ nếu môi trường khác.

```sh
caffeinate -i "$P" -B -S -m scripts.v38.make_tables --through r33 --followups-through r32 --check
caffeinate -i "$P" -B -S -m scripts.v38.paper_inputs phase-iso-03 phase-iso-04 --check-record r32
```

## Kiểm mã xuất bảng R34 trước khi có kết quả

Chạy `caffeinate -i "$P" -B -m unittest scripts.v38.test_moment_tables scripts.v38.test_followup_tables scripts.v38.test_phase_tables scripts.v38.test_common_tables`. [Các ca R34](../../scripts/v38/test_moment_tables.py) chỉ dựng đầu vào kiểm thử trong bộ nhớ. Chúng tách thay đổi khoảng cách tới bản sạch và tới nền khỏi hai điều kiện đề cử. Cận đúng bằng 0 không đủ. Không dùng số đã làm tròn để xét dấu.

Sau khi có kết quả, biên nhận, thay đổi cờ và lượt tự phản biện R34 trong Git, [môđun xuất](../../scripts/v38/moment_tables.py) mới đọc được dữ liệu thật. Môđun đối chiếu ba SHA trong [hồ sơ trước khi gửi](../../artifacts/10_extension/v5/post_c3b/r34/render_preflight.json), mã khóa đầu vào và thời gian bốn phiên, rồi kiểm cả hai kho riêng và lịch sử R32. Dùng `--through r33 --followups-through r34` cho make_tables và build_paper khi cập nhật bản thảo. Bốn bảng phải đi cùng r34_policies.csv và r34_diagnostics.csv. Hai tệp chứa danh sách chính sách và các hiệu ghép cặp. Giữ riêng chẩn đoán mômen với phép so SSIM ở cùng PQ.

## Đối chiếu thư mục bản thu giọng hát

Chạy `caffeinate -i "$P" -B -m scripts.v38.voice_catalog --check` rồi `caffeinate -i "$P" -B -m unittest scripts.v38.test_voice_catalog`. Cần [sổ nguồn](source_checks.csv), các bản metadata trong $K/sources và năm cặp tệp .zip.dir cùng .zip.json trong $K/screening/voice-17. Bản ghi .dir chỉ có thư mục trung tâm và phần cuối ZIP64. [Biên nhận](voice_catalog.json) lưu SHA từng bản kê dải, không chứa nhạc. Đối chiếu cả lịch sử EXT đã đo. [Phản biện](SELF_REVIEW_VOICE_CATALOG.md) ghi giới hạn của lần kiểm.

## Kiểm kết quả R34

[Phản biện](SELF_REVIEW_R34.md) và [bảng](../../artifacts/10_extension/v5/post_c3b/r34/review_tables.md). Tại mốc đã commit kết quả, chạy dưới caffeinate với Python -B các môđun scripts.v38.report34 --check, scripts.v38.eligibility --through r34, scripts.v38.review_order. Với ba gói đã thu trong bộ đệm, kiểm thêm scripts.v38.guard_changes r34 --check. Lệnh audit34 đã ghi biên nhận một lần, không chạy lại trên bộ hồ sơ hiện hữu. Dùng scripts.v38.run_index --through r34 --check sau khi đã nối sổ. Phần trình bày lấy kích thước khối, số cặp xoay và tham số cửa sổ từ đăng ký đã ghim, có kiểm từ chối thông số sai ở test_moment_tables.

## Đầu vào bài R34 và giao thức R35

[Biên nhận R34](paper/build_inputs_r34.json) gắn với nguồn 246ea94. Đã lập từ moment-iso-04 và 05, đối chiếu trên 05 và 06. Tại bản nguồn này, sau khi dựng hai bản cách ly với hai tên mới, dùng scripts.v38.paper_inputs với hai tên và `--check-record r34` để đối chiếu TeX Live, mã đầu vào, PDF và ZIP. Đây là kiểm tra trong cùng môi trường. Không ghi đè thư mục hay biên nhận trước.

Chạy `caffeinate -i "$P" -B -m unittest scripts.v38.test_r35_contract scripts.v38.test_review_order scripts.v38.test_eligibility scripts.v38.test_guard_changes` để kiểm giao thức, tách tập, danh sách đối chứng, SHA trong các gói, quyền và ngăn gửi trùng trên API giả. [Tệp đăng ký](../../artifacts/10_extension/v5/post_c3b/r35/protocol.json) đã sinh một lần. [Bộ khóa](../../scripts/v38/r35_lock.py) cung cấp hàm definition để kiểm lại nội dung. [Điều phối](../../scripts/v38/round35.py) chỉ cấp sau khi kiểm origin và bằng chứng các bước trước. Cần bộ đệm riêng cho phần kiểm gói. Không gửi lại để tái kiểm.

## R35 · Kiểm biên nhận học và phụ thuộc

Bản đăng ký `cfd2162447e8086bf832bcdfe94562cba6d939ee` có SHA-256 `14928765e26869511c50a2ca6ee32b2023878b937213558ae3bbad7c89c01c90` cho protocol. [Biên nhận học](../../artifacts/10_extension/v5/post_c3b/r35/training.json) SHA-256 `aba3c820007388283b36877bef67b3b91713d518c6505a432f100b4ae701d409`. Tệp riêng `$K/r35/collected/fit/balance35.json` SHA-256 `e2f2e1de7387d342c37fc9380bce7ad3d7c66c454fec4f4d776dc97ec10a230b`. Hai ma trận 64 × 9 và 64 × 25. Không seed khi học. Biên nhận ghi SHA danh sách, phiên bản phần mềm, gói và mã từng tệp. Chỉ kiểm lại, không gọi lại lệnh tạo biên nhận, học hoặc gửi.

```sh
caffeinate -i "$P" -B -m scripts.v38.control_roster r35 --verify-cache
caffeinate -i "$P" -B -m scripts.v38.fresh_panel35
caffeinate -i "$P" -B -m scripts.v38.sousa_catalog --check
caffeinate -i "$P" -B -m unittest scripts.v38.test_audit35 scripts.v38.test_balance_ledger scripts.v38.test_fresh_panel35 scripts.v38.test_sousa_catalog
```

Đọc từ Git sau khi thêm biên nhận. Cần bộ đệm hệ số riêng cho lệnh đầu và metadata đã lưu theo [sổ nguồn](source_checks.csv) cho lệnh thứ ba. Kiểm tra lịch cấp, ràng buộc đầu vào, dấu phép so, thay đổi khả năng ghép và đơn vị bản thu dùng ca giả. Chưa thể kiểm chứng số đo của ba phiên dựng bằng bộ kiểm này.

## Kiểm định dạng bảng cân bằng và danh mục Musopen

`caffeinate -i "$P" -B -m unittest scripts.v38.test_balance_tables scripts.v38.test_musopen_editions` kiểm trường hợp thiếu nghiệm, cận sát 0, dấu hiệu số và thay đổi miền ghép bằng ví dụ giả, sau đó kiểm chỉ mục. [Bộ xuất R35](../../scripts/v38/balance_tables.py) sẽ yêu cầu kết quả, năm phiên, biên nhận học, thay đổi theo lần bỏ bản và tự phản biện có trong Git. Chưa đưa điểm R35 vào bản thảo R34. Kiểm bộ cũ với `caffeinate -i "$P" -B -S -m scripts.v38.make_tables --through r33 --followups-through r34 --check`.

`caffeinate -i "$P" -B -m scripts.v38.musopen_editions --check` dùng bốn hồ sơ r35-archive trong $K/sources và các cặp dvd-0, dvd-2, dvd-3 có đuôi .dir cùng .json ở $K/screening/dvd-r35. Mỗi tệp .dir chỉ chứa mục lục và phần kết. [Biên nhận](musopen_editions.json) ghim tệp .json có mã băm từng phản hồi. Lấy URL hồ sơ từ [sổ nguồn](source_checks.csv). Không cần mở bản nhạc.

## Xác minh gói R36 mà không đo lại

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r36/protocol.json) tại `607624ff90e531d4a84fea6b60e589d11219fc9e`, SHA-256 `af2d34f7f4e950a94cb2a48faae26b6660b6c6dddef39fa367c73d7aee584fa2`. Các lệnh dưới đây chỉ kiểm Git, biên nhận và bộ đệm cục bộ. Không cấp việc, không tải nhạc.

```sh
caffeinate -i "$P" -B -m unittest scripts.v38.test_r36_contract scripts.v38.test_audit36 scripts.v38.test_agreement_ledger scripts.v38.test_fresh_panel36 scripts.v38.test_balance_tables scripts.v38.test_chopin_catalog
caffeinate -i "$P" -B -m scripts.v38.control_roster r36 --verify-cache
caffeinate -i "$P" -B -m scripts.v38.fresh_panel36
caffeinate -i "$P" -B -m scripts.v38.review_order
caffeinate -i "$P" -B -m scripts.v38.chopin_catalog --check
```

Bộ kiểm phụ thuộc cần trọng số đã lưu để đối chiếu theo mã băm. [Bản kê Chopin](chopin_catalog.json) cần các tệp chopin36, cczero-license và r3-cc0-deed-17.html tại $K/sources cùng các bản kê cũ của catalog_recheck và smd_repertoire. Không nhập bộ này làm tập xác nhận.

Khi đọc bảng FAD trong R35, [bộ xuất](../../scripts/v38/balance_tables.py) tách điểm gộp và phân vị của các hiệu ghép khỏi khoảng do bộ gộp chọn cho share35 so với A0. Nếu trường method là paired source BCa, dùng ci95 nguyên trạng. Chỉ khi method là paired delete-group jackknife t mới báo số nhóm, tâm giả giá trị và khoảng t. Đã đối chiếu hai trường hợp bằng dữ liệu cũ của blend26 và lapped34. Không suy ngược phương pháp từ việc khoảng có chứa điểm gộp hay không.

## Kiểm trước đo screen21 và danh mục ban nhạc

Dùng môi trường điều phối như trên. Chỉ thao tác trên biên nhận và gói giả khi chạy các lệnh dưới đây. Cần bản lưu có SHA trong [danh sách nguồn](source_checks.csv) và danh sách train, Val đã xác minh.

```sh
caffeinate -i "$P" -B -m scripts.v38.ensemble_catalog --check
caffeinate -i "$P" -B -m unittest scripts.v38.test_ensemble_catalog scripts.v38.test_screen21 scripts.v38.test_agreement_tables
```

[Giao thức thực thi](../../artifacts/10_extension/v5/post_c3b/screen21/preflight.json) chỉ sửa thứ tự cộng của tổng hàng so với [bản đầu](../../artifacts/10_extension/v5/post_c3b/screen21/protocol.json). [Bộ điều phối](../../scripts/v38/screen21_dispatch.py) kiểm cả hai mã và các phụ thuộc với commit đăng ký, không dùng đường gửi cũ. Không có dữ liệu đưa vào từ kho ngoài. Không chạy phép giải trên máy điều phối. Không dùng dữ liệu giả trong bản thảo. [Bộ xuất R36](../../scripts/v38/agreement_tables.py) kiểm 213 chính sách, sáu hiệu mô tả và số ứng viên sau quyết định R35. Đọc cận chưa làm tròn trong JSON.

## Nguồn metadata của hai bộ nhạc theo buổi

Chạy `caffeinate -i "$P" -B -m scripts.v38.concert_catalog --check` trong worktree với các tệp concert22 và [bản đối chiếu nhãn cấp kho](ensemble_catalog.json). Lệnh kiểm sáu bảng JSON trong ZIP metadata, quan hệ bản gốc và bản chuyển định dạng theo thông tin lưu trữ, cây Git và mã của hai tệp văn bản. [Bốn ca thử độc lập](../../scripts/v38/test_concert_catalog.py) dùng địa chỉ, ID, mốc giờ và cây Git giả lập. Không tải nhạc hoặc xác minh tệp âm thanh bằng lệnh này.

## Kiểm danh mục Netlabels

Từ bộ đệm nguồn đã xác minh, dùng `caffeinate -i "$P" -B -m scripts.v38.netlabels_catalog --check` và `caffeinate -i "$P" -B -m unittest scripts.v38.test_netlabels_catalog`. [Mã kiểm](../../scripts/v38/netlabels_catalog.py) không gửi lại truy vấn. Các hàng nl23- trong [sổ SHA](source_checks.csv) giữ hai URL truy vấn, metadata bộ sưu tập, bốn bản kê và tài liệu truy cập. So chữ ký công bố theo bộ kích thước, SHA-1, MD5, CRC32 với cùng loại tệp và vai trò. [Biên nhận](netlabels_catalog.json) dùng dữ liệu ghi công đã kiểm của 500 mã. Không mở âm thanh. Giữ nguyên ảnh chụp để tái lập vì danh sách công khai có thể thay đổi.

## Kiểm phép ghép theo nguồn cho hai danh sách đã khóa

```sh
caffeinate -i "$P" -B -m scripts.v38.fresh_panel35
caffeinate -i "$P" -B -m scripts.v38.fresh_panel36
caffeinate -i "$P" -B -m unittest scripts.v38.test_fresh_attributes scripts.v38.test_screen22
```

Các kiểm này chỉ dùng metadata, bản kê và mã đóng gói. [Chương trình chạy riêng tư](../../scripts/v38/screen22_worker.py) nhận hai kế hoạch từ Git cùng mẫu sinh dữ liệu dựng. [Mã đóng gói](../../scripts/v38/screen22_dispatch.py) lấy `frozen_stats.py` từ hàm `stats()` của [build_recovery](../../scripts/v37/build_recovery.py) và kiểm mã băm cùng [screen13](../../artifacts/10_extension/v5/post_c3b/screen13/protocol.json). Không lưu tệp sinh thành bản gốc thứ hai. [Các điều kiện kiểm](SELF_REVIEW_SCREEN22_DESIGN.md) bao gồm cả lượt không có mẫu số và trường hợp đúng bằng ngưỡng. Tác vụ điều phối duy nhất giữ đăng ký, kiểm quyền và ngăn gửi trùng. Các lệnh trên không gửi tác vụ hoặc chạy đánh giá trên máy.

## Đọc lại screen21 không gửi phiên mới

Đối chiếu [giao thức gốc](../../artifacts/10_extension/v5/post_c3b/screen21/protocol.json) với [bản đã chạy](../../artifacts/10_extension/v5/post_c3b/screen21/preflight.json) ở 1fe423a. Đã có [kết quả](../../artifacts/10_extension/v5/post_c3b/screen21/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen21/receipt.json). Sau khi đẩy, dùng `caffeinate -i "$P" -B -m scripts.v38.run_index --through r34 --check` khi sổ đã nối qua screen21 và R34. [Mã đối chiếu](../../scripts/v38/screen21_audit.py) kiểm riêng từng điều kiện, không chạy lại tín hiệu.

Đã có [biên nhận screen22](../../artifacts/10_extension/v5/post_c3b/screen22/receipt.json). Sau khi đẩy, dùng [run_index](../../scripts/v38/run_index.py) với vòng phục hồi cuối đã ghi, kiểm lại bằng `--check` ở cùng mốc. Sổ bao gồm mọi screen đã có kết quả trong Git. Hai lệnh không gửi lại phép thử.

## Lệnh giới hạn mức chỉnh theo dải

[Screen23](../../artifacts/10_extension/v5/post_c3b/screen23/protocol.json) dùng [cùng tín hiệu dựng](../../scripts/v38/screen16_worker.py) với [screen21](SELF_REVIEW_SCREEN21.md). Đối chiếu thiết kế bằng `caffeinate -i "$P" -B -m unittest scripts.v38.test_screen23`. Lệnh chỉ kiểm biên nhận giả và đóng gói, không gọi Kaggle. [Chương trình](../../scripts/v38/screen23_worker.py) chỉ chạy trên CPU riêng sau khi đăng ký. Đối chiếu [mã băm](../../scripts/v38/screen23_dispatch.py), [quy tắc](../../scripts/v38/screen23_audit.py) và [suy dẫn](../../learn/v38_63_bounded_shape.md). Không huấn luyện và không mở bản nhạc.

## Đối chiếu kết quả R35 từ Git

Đăng ký cfd2162, [biên nhận học](../../artifacts/10_extension/v5/post_c3b/r35/training.json), [năm phiên](../../artifacts/10_extension/v5/post_c3b/r35/receipts.json), [bảng](../../artifacts/10_extension/v5/post_c3b/r35/review_tables.md) và [tự phản biện](SELF_REVIEW_R35.md) cùng chỉ về bộ hệ số e2f2e1de7387d342c37fc9380bce7ad3d7c66c454fec4f4d776dc97ec10a230b. Dùng đúng môi trường điều phối, từ gốc nhánh sau khi đẩy quyết định.

~~~sh
caffeinate -i "$P" -B -m scripts.v38.eligibility --through r35
caffeinate -i "$P" -B -m scripts.v38.review_order
caffeinate -i "$P" -B -m scripts.v38.report35 --check
~~~

Trong môi trường giữ các biên nhận chấm riêng, chạy thêm `caffeinate -i "$P" -B -m scripts.v38.guard_changes r35 --check` để đối chiếu bản chép thay đổi. Hai lần xuất đã kiểm khi đóng vòng. Không gửi lại, không ghi lại biên nhận đã thu. Chỉ kiểm sổ bằng `run_index --through r35 --check` khi sổ đã nối đủ năm phiên và [screen23](../../artifacts/10_extension/v5/post_c3b/screen23/receipt.json). Đầu ra [screen23](../../artifacts/10_extension/v5/post_c3b/screen23/result.json) từ gói f42d580 dùng tín hiệu dựng.

# Bằng chứng SC203 và lịch sử sử dụng dữ liệu

Đối chiếu theo commit trên cả hai kho. Mọi kết quả đã đọc được đánh dấu đã chạm, kể cả chỗ thiếu CI. Mọi hàng bên dưới là kết quả lịch sử trừ khi ghi run V38.

## Phạm vi và cách đọc

Hai ảnh Git là [panel ba76cb192](https://github.com/ntbaoheyhey/sc203-spambase-stability/tree/ba76cb19200a248070b121c166103a7fe9bacc25) và [Hybrid bffa588](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/bffa58874e887d649e992192a2d9537150a7adc9). [Chỉ mục panel](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/e90618ce042b75077e7824a6f38ec5670efabf46/docs/v38/INDEX.md) giữ 539 nhóm đường dẫn và 1.424 sự kiện trong sáu sổ. [Chỉ mục Hybrid](historical_paths.csv) giữ 99 nhóm. [Mã lập chỉ mục](../../scripts/v38/index_history.py) chỉ đọc Git. Một sự kiện, một shard hay một mốc lưu không phải một biến thể. Không nhập nhật ký thô, thông tin đăng nhập, tệp audio, dữ liệu khóa hoặc thay đổi cục bộ ngoài phạm vi.

Mỗi hàng sau mô tả một câu hỏi khoa học. Một số hàng dẫn đến nhiều phép so có chung mẫu. Dấu “?” chỉ trường chưa xác nhận ở cấp báo cáo, không điền mẫu số bằng suy đoán. KTC là khoảng 95% theo báo cáo gốc. Dương hoặc âm nói về câu hỏi ở cột đầu, không phải phép xếp hạng xuyên bộ dữ liệu. “Đã chạm” bao gồm cả số người khác công bố nội bộ mà V38 chỉ được đọc trong báo cáo.

## Kho panel của Bảo từ tháng 11

| Vòng và câu hỏi | Split đã chạm | Nguồn / clip | Kết quả lịch sử và KTC | Kết luận | Bằng chứng |
|---|---|---|---|---|---|
| V4 có trùng split không? | thống kê metadata | 25.000 / 175.000 | Không thấy giao trong audit cũ. Kiểm danh mục, không có KTC. | kỹ thuật | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v4/HANDOFF.md) |
| V5–V7 độ ổn định và blend | validation thăm dò | 32 nguồn cho độ lặp, 3.264 đầu ra B2 | SD trung bình Mel-SSIM bằng 0 ở hai phép kiểm seed. Bảng trộn cho copy 0,91045, frozen 0,63337. Không suy ưu thế nghe từ SSIM. KTC xem bảng gốc. | mô tả | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v5/REPORT_v5.md) |
| V8–V10 tái lập | pilot và hạ tầng | ? / ? | Hồ sơ chưa có phán quyết R2, không xem upload hay dự toán là số đo. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v8/REPORT_v9_short.md) |
| V11 pilot, HPO và kiểm độ nhạy | pilot đã xem | ? / ? | Có sổ thử và ablation, R2–R4 chưa có số xác nhận tại mốc này. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v11/REPORT_v11_overnight.md) |
| V12–V14 M3 thắng Pareto? | validation pilot | 64 / ? | 150 trial. ΔPQ +0,052395 dưới 0,10. Không có CI xác nhận mới. | âm | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v12/REPORT_v12.md) |
| V15 tái lập bảng 3 | đối chiếu lịch sử | 474 / ? | Khớp 19/24 ô, 11/12 chiều. SSIM S 0,606780 [0,599836, 0,613766]. Khác thiết bị. | một phần | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L5-L8) |
| V16–V19 có đủ 150 lượt? | validation cũ | ? / 150 vị trí | 122 đánh giá, hai thiếu ở mốc sau. 599 sự kiện không đồng nghĩa 599 phương án. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v16/REPORT_v18.md) |
| V20 B1 thay đổi fidelity/PQ? | nguồn test lịch sử, chỉ dẫn lại báo cáo | 200 / 1.400 | B1-0 ΔSSIM +0,138513 [0,130864, 0,146017], ΔPQ −0,554105 [−0,604087, −0,505908]. B1-C và B1-selected cũng trượt. | âm | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v20/REPORT_PHASE_A.md) |
| V21–V22 phân rã codec | TRAIN | 100 / 4.800 bản ghi | Tỷ phần giảm Mel-SSIM của codec 97,869939% [97,195972, 98,458065]. Không diễn giải thành tỷ lệ tổn hại cảm nhận. | mô tả | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L10-L13) |
| V22 khác biệt giữa codec | TRAIN | 40 / ? | Oobleck 0,652537 [0,635839, 0,668201], DAC 0,764138 [0,752492, 0,775227], EnCodec 0,780886 [0,770477, 0,791396]. Rate khác nhau. | mô tả | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L15-L18) |
| M1 chiếu DSP | TRAIN | 64 / 448 | SSIM +0,131254 [0,113407, 0,149433], PQ −0,073185 [−0,110173, −0,038261]. M1 ở đây khác M1 của V37. | đánh đổi | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L25-L28) |
| V22–V24 Pareto F0 | TRAIN dự kiến | 64 / 448 | Đối soát 6.720 ô, chưa có kết luận frontier đủ miền. Không có CI phương pháp từ metadata. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L30-L33) |
| V25 sweep và độ quan trọng | TRAIN | 64 / ? | 32 cấu hình đủ mẫu, joint 11/40. PQ O00 7,869249 [7,733935, 7,985246]. Không đủ fANOVA. | một phần | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L35-L38) |
| V26–V29 SkipChunk K1+ | TRAIN | 64 / ? | ΔPQ đuôi +0,307054 [0,229557, 0,395787], ViSQOL +0,220620 [0,184964, 0,257675]. | dương cục bộ | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L40-L43) |
| K2–K7 lặp và hiệu ứng | TRAIN sau 8 nguồn chọn | 56 / ? | K2 ΔPQ +0,008422 [0,004247, 0,012658]. K2, K5, K7a qua, K3 và K7b chưa rõ, K6 dừng. | hỗn hợp | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L40-L43) |
| V30 H1 kiểm thay đổi upstream | TRAIN | 64 / ? | PR5 ΔPQ đuôi +0,250546 [0,183708, 0,327760]. K1+ không thay đổi tín hiệu sau PR5 ở độ dài này. | dương cho PR5 | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L45-L48) |
| H2 độ dài | TRAIN và danh mục | 16 / 6 độ dài mỗi nguồn | 25 và 29,9 giây dương, 20,1 chưa rõ. 49,2980% độ dài danh mục có chunk dư. CI riêng xem bảng. | phụ thuộc độ dài | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v30/H2_REPORT.md) |
| H3 chuyển hệ | TRAIN | 16 / hệ | AudioSR giảm 20,204688 giây [10,557539, 29,746862]. Resemble giảm 16,539453 [16,181564, 17,053510] nhưng trượt ViSQOL. Apollo đồng nhất. | âm về chất lượng | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L55-L58) |
| H4 cơ chế pad/carry | TRAIN | 16 / ? | ΔPQ đuôi +0,010225, khoảng hiệu chỉnh [−0,001736, 0,029312]. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L60-L63) |
| H5 đa so sánh | hồi cứu K | 64 hoặc 56 / ? | Holm giữ K1+, K2, K5, K7a. Chưa thiết lập FWER cho luật tổ hợp. Không sinh KTC riêng. | giới hạn | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L65-L68) |
| H6 đủ điều kiện chạy chính thức? | metadata lịch sử | không chấm | Chỉ audit, không tái sử dụng cache. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L70-L73) |
| H7 đo phụ Zimtohrli | TRAIN | 64 / ? | PR5 cải thiện khoảng cách toàn bài 0,001219427 [0,000990706, 0,001473573]. | dương phụ | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L75-L78) |
| V29–V32 tầng nào trội trên giọng? | test60 đã dùng | 60, chính 48 vocal / ? | Các khoảng ghép A−B đều chứa 0. Không suy tương đương. | chưa kết luận | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/EVIDENCE_BOOK.md#L80-L83) |
| Nhánh N | dev144 và confirm240 theo kế hoạch | không chấm phương pháp | Không đủ căn cứ chọn tầng, không fit V hoặc T. Không có CI điều trị. | chưa mở | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/lanes/c2/NEGATIVE_REPORT.md) |
| V33–V35 IAD và blend | DEV_FIT | 32 / 224, FOCUS 28 / 140 | Ở w=0,25 hai KTC của E3 so blend dương trên mẫu chung, đều chứa 0 trên hợp FOCUS/vocal. | hỗn hợp | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/CLAIMS_MAP.md) |
| H-C1 tại PQ khớp | SonicMaster VAL đã xem | 275 / 1.562 | ΔMel-SSIM +0,0907 [0,0843, 0,0975], ΔMulti-Mel-SNR +0,2458 [0,1607, 0,3312] dB. EQ tối và miền thiếu giao hạn chế diễn giải. | dương có điều kiện | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/CLAIMS_MAP.md#L7) |
| H-C1 giọng và blend | VAL E001 | 19 / 126 | Ba KTC có điều kiện dương. FOCUS 7 bài/9 biến thể thiếu giao ở điểm trung bình. | có điều kiện | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/CLAIMS_MAP.md#L9) |
| Định vị giọng với ba separator | VAL quartet | 115 / 802, FOCUS 72 / 98 | KTC A−B âm trên mẫu chung, dương trên FOCUS với cả ba bộ tách. Không dùng làm kết luận nhân quả. | đổi dấu | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/v33/CLAIMS_MAP.md#L3-L5) |
| C4 cũ, kiểm độ phủ blend | VAL đã xem | 279 / 1.580 | 25.280 khóa thực thi, 24.992 trong mẫu 275/1.562. Không phải chấm C4 của Hybrid. | kỹ thuật | [nguồn](https://github.com/ntbaoheyhey/sc203-spambase-stability/blob/ba76cb19200a248070b121c166103a7fe9bacc25/docs/lanes/c4/STATE_C4.md) |

## Kho Hybrid từ Pilot đến r05

Pilot, Pilot Val và Dev 280 có nguồn thuộc test_manifest lịch sử theo [plan §4](../../PLAN_HYBRID_V5_FINAL.md). V38 chỉ đọc kết luận công bố trước. Không sử dụng nhóm này để chọn biến thể. Không đọc dữ liệu hoặc tệp kết quả của Locked Confirm. Split clean dùng 500 nguồn validation chính thức trong [C2](../v5_plan/REPORT.md). Trùng nội dung ở các phép đo trước khiến cả 500 nguồn này thuộc phạm vi phát triển. Không coi fold mới, seed mới hay prompt mới trên cùng nhạc là tập xác nhận.

| Câu hỏi | Split đã chạm | Nguồn / clip | Kết quả, KTC hoặc giới hạn | Kết luận | Artifact |
|---|---|---|---|---|---|
| Pilot v3 có thay đổi theo prompt? | Dev | 40 / 280 | ΔPQ so A0 cùng prompt chung −0,09457 [−0,14375, −0,05029], prompt gốc −0,07155 [−0,11847, −0,03095]. | âm | [W4](../v36/HANDOFF_FOR_THAO_ANH.md) |
| Override γ=1 | Dev | 40 / 280 | ΔPQ so A0 −0,04703 [−0,09524, −0,00695]. | điểm đạt, CI qua biên | [B2](../v36/HANDOFF_FOR_THAO_ANH.md) |
| Có cần teacher, radar local và gate mềm? | Dev | 40 / 280 | 14 cấu hình. PQ v3 7,5737, B3 6,8277, hai B4 7,5629 và 7,5659, B5 7,5517. CI trong bảng ghép. | hỗn hợp | [B3–B5](../v5_plan/REPORT.md) |
| Điều chỉnh mức âm | Dev | 40 / 280, 22 volume | Tỷ số volume Base-CTF từ +0,154414 về +0,004153. Không phải đánh giá nghe. | dương cục bộ | [W1](../v5_plan/REPORT.md) |
| Trọng số loss | Dev | 40 / 280 | PQ v3 trừ Uniform +0,00393 [−0,00029, 0,00933], trừ CTF local +0,35285 [0,29131, 0,43957]. | chưa tách cơ chế | [B6](../../artifacts/10_extension/v5/post_c3b/r05/b6/b6_paired.json) |
| Pilot OOD | MedleyDB | 2 / 16 | PQ v3 so A0 −0,07506 [−0,37922, 0,22911]. | mô tả | [V36](../v36/HANDOFF_FOR_THAO_ANH.md) |
| Tách train và Val | official validation | 420 / 2.940 và 80 / 560 | Chia theo nguồn, đủ 7 biến thể mỗi bài. A0 hai prompt đã tạo. Không có KTC cho số đếm. | kỹ thuật | [C1–3](../v5_plan/REPORT.md) |
| A1 có giải quyết clip? | clean Val | 80 / 560 | M0 ΔPQ −0,04576 [−0,08143, −0,01634], ΔSSIM +0,19097. PCM24 clip +0,08409 và bright +0,06282. Không arm nào qua. | âm | [A1](../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) |
| Nguồn gây dao động guard | clean Val | 63 / 96 clip, 28 / 30 bright | Bỏ 1458848 đưa clip về −0,03189, bỏ 1466090 đưa bright về +0,02410. Giữ mọi nguồn. | nhạy | [Guard và CI](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv) |
| Cách xuất và tương tác | clean Val | 80 / 560 | X3 WAV clip +0,08305, X4 +0,33070. Shapley pha cho −PQ +0,04823 [0,02989, 0,06848]. | đánh đổi | [C3c](../../artifacts/10_extension/v5/post_c3b/r04/c3c/export_guards.json), [C3d](../../artifacts/10_extension/v5/post_c3b/r04/c3d/interaction_ci.json) |
| Giá trị bản đồ cổng | clean Val | 80 / 560 | Lấy trung bình làm ΔPQ −0,00915 [−0,01545, −0,00299]. Ba seed dịch thời gian cũng giảm PQ. | dương cục bộ | [C3d.4](../../artifacts/10_extension/v5/post_c3b/r04/c3d_controls/control_summary.json) |
| EnvA0 so M1 | clean Val | 80 / 560 | Hai κ dương vẫn trượt clip. Không có giao tại điểm PQ, chỉ 3.755 và 151/10.000 lượt có giao. Không có CI chính hợp lệ. | âm | [T3](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) |
| M2 có giảm thiệt hại? | clean Val | 80 / 560 | Trả 156 đoạn về A0. MR-STFT +0,00956 [0,00474, 0,01329]. Trượt bright. | âm theo mean | [M2](../../artifacts/10_extension/v5/post_c3b/r05/m2tail0/m2_tail.json) |
| O1/O2/O3 xác định trần | clean Val, O3 tập con | 80 / 560, 16 / 112 | O1 và O2 giảm 0,70% và thêm 0,48%. O3 giảm 0,03782% [0,01290%, 0,10422%]. | dưới sàng lọc | [O3](../../artifacts/10_extension/v5/post_c3b/r05/oracle0/result.json) |
| C3e dự đoán rủi ro | clean train ngoài fold | 420 / 2.940 | R1 AUROC 0,9058. Ở 80%, Δloss −0,00739 [−0,01345, −0,00329]. | tín hiệu trên crop | [OOF](../../artifacts/10_extension/v5/post_c3b/r05/c3e/risk.json) |
| M3 duy trì lợi ích? | clean Val | 80 / 560 | Tại 404 giữ, mức cải thiện PCM24 −0,29% [−0,89%, 0,36%] so M2. Không mở M4–M7. | âm | [M3](../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) |
| Thay đầu vào decoder bằng T | clean Val | 80 / 560 | MR-STFT tăng 22,78% [18,67%, 27,60%]. | âm | [Codec](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) |
| Prompt chung | clean Val | 80 / 560 | M0 trừ A0 −0,06198 PQ [−0,09814, −0,03272]. | cảnh báo | [T4](../../artifacts/10_extension/v5/post_c3b/r05/blind_result.json) |
| Đổi seed có cứu guard? | clean Val | 80 / 560 lặp 3 | PQ 7,59914 ± 0,00172 SD mẫu. Cả ba trượt clip và bright. KTC ghép riêng. | âm | [T6.1](../../artifacts/10_extension/v5/post_c3b/r05/seeds_contrasts.csv) |
| Xác nhận r05, đã dùng một lần | MAESTRO piano | 60 / 420 | ΔPQ −0,19290 [−0,23107, −0,15984], punch +0,19929 [0,09183, 0,33930]. Không tái dùng. | âm | [Quyết định](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json) |
| Medley ngoài miền | MedleyDB | 2 / 16 | ΔPQ theo bài +0,22658 và −0,20032, KTC gộp không đủ suy rộng. | mô tả | [OOD](../../artifacts/10_extension/v5/post_c3b/r05/medley/medley_descriptive.json) |
| Stress ngoài dải | MAESTRO C5 | 50 / 50 | ΔPQ −0,26287 [−0,33967, −0,18856]. Chỉ lịch sử. | âm | [C5](../../artifacts/10_extension/v5/post_c3b/r05/c5/paired.json) |
| Mối nối và tốc độ | 10 nguồn MAESTRO trong 60 | 10 bản dài | RTF 0,3891 [0,3830, 0,3986], tám CI hiệu chứa 0. Không đồng nghĩa lỗi không nghe thấy. | mô tả | [Bài dài](../../artifacts/10_extension/v5/post_c3b/r05/long/paired.json) |

Bảng [hiệu ghép chi tiết](prior_contrasts.csv) chép các ước lượng, phương pháp CI, số lượt hợp lệ và tâm jackknife nếu có từ năm CSV r05. Các bảng kiểm chi tiết có [Val](../../artifacts/10_extension/v5/post_c3b/r05/val_guards.csv), [prompt](../../artifacts/10_extension/v5/post_c3b/r05/blind_guards.csv), [đa seed](../../artifacts/10_extension/v5/post_c3b/r05/seeds_guards.csv), [độc lập](../../artifacts/10_extension/v5/post_c3b/r05/independent_guards.csv) và [bài dài](../../artifacts/10_extension/v5/post_c3b/r05/long_seams.csv). Không gộp CI của từng nhánh như các nghiên cứu độc lập.

## Sổ loại trừ

- Tất cả tập được nêu bên trên, cả nguồn chọn ngưỡng, HPO, Dev, Pilot, TRAIN đã dùng, OOF, audit hậu nghiệm và âm thanh bên ngoài đã có số đều không đủ tư cách xác nhận mới. Giữ nguyên 110 nguồn MAESTRO và 29 RIR cũ ngoài mọi lựa chọn V38. Không dùng các quan sát r05 để điều chỉnh âm thanh theo tập độc lập.
- Chỉ train trên split được phép của SonicMaster. Cần kiểm danh tính bản ghi, tác phẩm, nghệ sĩ, giao âm thanh và giấy phép ngoài ở R3 trước sinh. Dev của Pilot có gốc test, không đưa vào bất kỳ tiêu chí chọn V38.
- Kết quả W1/W2/W5 hoặc chỉ số của các tập khóa đã có trong báo cáo cũ chỉ dẫn phạm vi qua [báo cáo gốc](../v5_plan/REPORT.md). Không đọc lại bảng khóa. Chưa tuyên bố có một thống kê tổng hợp trên mọi thí nghiệm tháng 11.

## V38 · R06, một vòng phát triển

Các hàng dưới đều đã chạm Val 80 nguồn, 560 clip, 10.000 lượt ghép seed 42. Sáu ứng viên đã qua ngưỡng tuyệt đối nhưng không đạt điều kiện hơn biên ở cùng PQ. KTC dưới đây có điều kiện trên miền giao. [Mỗi điểm và guard](../../artifacts/10_extension/v5/post_c3b/r06/result.json) · [Danh sách 17 hệ](../../artifacts/10_extension/v5/post_c3b/r06/policies.csv).

| Luật | ΔSSIM so M1 [KTC95 có giao] | Lượt M1 | ΔSSIM so biên đầy đủ [KTC95 có giao] | Lượt đầy đủ | Cận dưới hiệu chỉnh |
| --- | ---: | ---: | ---: | ---: | ---: |
| t35k5 | +0,050608 [0,004672, 0,138606] | 9404 | +0,000310 [−0,001051, 0,009419] | 9859 | −2,000000 |
| t35k10 | +0,033580 [−0,000090, 0,124538] | 9639 | −0,002176 [−0,005630, −0,000100] | 9991 | −0,008141 |
| t50k5 | +0,008913 [0,001312, 0,077816] | 9907 | −0,000490 [−0,002493, 0,000802] | 10000 | −0,003257 |
| t50k10 | +0,003690 [−0,003287, 0,047698] | 9914 | −0,003107 [−0,005726, −0,001169] | 10000 | −0,006696 |
| t65k5 | +0,007237 [0,001905, 0,043520] | 9950 | +0,000753 [−0,000621, 0,001546] | 10000 | −0,001102 |
| t65k10 | +0,002086 [−0,002128, 0,016850] | 9290 | −0,001684 [−0,003604, −0,000026] | 10000 | −0,004201 |

## V38 · R07, phát triển lần hai trên cùng Val

Liệu cấu trúc đo từ đầu vào có giúp chọn được phương án ngang PQ và hơn SSIM hay không? Trên 80 nguồn, 560 clip Val đã chạm, bốn luật qua gate nhưng không hơn biên đầy đủ. Không có xác nhận. [Tệp chi tiết](../../artifacts/10_extension/v5/post_c3b/r07/result.json) gồm toàn bộ đối chứng, KTC có điều kiện và chẩn đoán từng nguồn. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r07/receipts.json).

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| p25k5 | 0.7946 | −0,040683 [−0,076006, −0,011656] | +0,005315 [+0,001178, +0,018239] | 9965 | −0,000159 [−0,001080, +0,000417] | 10000 | −0,001256 |
| p50k5 | 0.7446 | −0,036824 [−0,071955, −0,008513] | +0,007485 [+0,001596, +0,050698] | 9943 | −0,000531 [−0,002136, −0,000032] | 10000 | −0,002514 |
| p100k5 | 0.6643 | −0,028512 [−0,063555, −0,001552] | +0,021487 [−0,000471, +0,110740] | 9782 | −0,003121 [−0,007041, −0,001212] | 10000 | −0,008534 |
| p200k5 | 0.5357 | −0,008424 [−0,037979, +0,015050] | +0,089229 [+0,023928, +0,150642] | 7563 | −0,011850 [−0,018749, −0,003555] | 10000 | −0,020702 |

## V38 · R08, vẫn dùng 80 nguồn Val và 560 clip cũ

Điều biến có giúp chọn giữa A0 và EnvA0 ở cùng PQ hay không? Bốn ứng viên đạt ngưỡng điểm, bốn hiệu so khớp đầy đủ âm, không có ứng viên độc lập. [Thống kê](../../artifacts/10_extension/v5/post_c3b/r08/result.json), [giải thích biến động](SELF_REVIEW_R08.md). KTC so khớp có điều kiện trên miền giao.

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| m35k5 | 0,6536 | −0,019739 [−0,053479, +0,006345] | +0,057993 [+0,006854, +0,146272] | 9200 | −0,000218 [−0,003811, +0,000556] | 10000 | −0,004753 |
| m50k5 | 0,7196 | −0,033229 [−0,067569, −0,005704] | +0,008947 [+0,001335, +0,079064] | 9906 | −0,001436 [−0,003595, −0,000744] | 10000 | −0,004258 |
| m65k5 | 0,7643 | −0,036930 [−0,072405, −0,008450] | +0,007185 [+0,001519, +0,051334] | 9942 | −0,000760 [−0,002387, −0,000330] | 10000 | −0,002757 |
| m80k5 | 0,8446 | −0,042163 [−0,077726, −0,013233] | +0,004124 [+0,000687, +0,013128] | 9914 | −0,000260 [−0,001046, +0,000154] | 10000 | −0,001274 |

## V38 · R09, chẩn đoán nội bộ Val

Bốn truy vấn tại cùng PQ và hai quy tắc dùng bản sạch, 80 nguồn và 560 clip đã chạm từ r06. Mức đầu qua tiêu chí định hướng, chưa có ứng viên. Không dùng lựa chọn theo bản sạch khi train hoặc suy luận. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r09/result.json) và [kiểm giới hạn](SELF_REVIEW_R09.md).

| Mức | PQ | SSIM thực | H | U | U−H | KTC95 ghép | Khoảng sàng lọc |
|---|---:|---:|---:|---:|---:|---:|---:|
| t35k5 | 7,625280 | 0,777296 | 0,777950 | 0,787947 | 0,009997 | [0,006546, 0,011515] | [0,005864, 0,012293] |
| t50k5 | 7,613495 | 0,783092 | 0,784477 | 0,789552 | 0,005075 | [0,002855, 0,006139] | [0,002400, 0,006601] |
| t65k5 | 7,608979 | 0,786839 | 0,786926 | 0,790085 | 0,003158 | [0,001709, 0,003604] | [0,001455, 0,003897] |
| t75k5 | 7,605706 | 0,788702 | 0,788702 | 0,790379 | 0,001677 | [0,000773, 0,001998] | [0,000512, 0,002167] |

## V38 · R10, dự đoán ngoài fold

Năm fold train 420 nguồn, 2.940 crop và bộ Val 80 nguồn, 560 clip đã chạm. Không có lợi thế trước đối chứng tại cùng PQ. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r10/result.json) và [kiểm nguồn nhạy](SELF_REVIEW_R10.md). KTC so khớp trên miền có giao.

| Luật | Giữ | ΔPQ so A0 [KTC95] | ΔSSIM so M1 [KTC95] | Lượt M1 | ΔSSIM so đầy đủ [KTC95] | Lượt đầy đủ | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| q60k5 | 0,5857 | −0,009633 [−0,040911, +0,014639] | +0,090769 [+0,023267, +0,156596] | 7744 | −0,005731 [−0,013653, −0,000408] | 9998 | −0,015935 |
| q70k5 | 0,6786 | −0,027481 [−0,062369, −0,000143] | +0,023042 [−0,005658, +0,115309] | 9698 | −0,005543 [−0,013882, −0,001094] | 10000 | −0,016872 |
| q80k5 | 0,7589 | −0,037774 [−0,072376, −0,010098] | +0,002039 [−0,007826, +0,043417] | 9511 | −0,005350 [−0,012760, −0,000683] | 10000 | −0,015216 |
| q90k5 | 0,7625 | −0,038303 [−0,072794, −0,010429] | +0,001558 [−0,007819, +0,040546] | 9404 | −0,005484 [−0,012763, −0,000777] | 10000 | −0,015051 |

## R3 · Liệu tách mã bản thu đã tách nghệ sĩ chưa?

| Câu hỏi | Tập và số lượng | Kết quả | KTC và phạm vi | Bằng chứng |
|---|---|---|---|---|
| Tên nghệ sĩ có xuất hiện ở cả hai nhóm không? | Train sạch 420 nguồn, Val sạch 80 nguồn, 3.500 hàng metadata từ phần validation chính thức | Có tên cho 416 và 78 bản. Có 15 chuỗi chung, ứng với 15 bản Val. Chỉ 51 và 11 bản có ID nghệ sĩ. Chưa kết luận khác nghệ sĩ | Kiểm kê tất định, không có KTC hiệu quả. Không đọc điểm mới hoặc loại mẫu. Các bản này đều thuộc nguồn phát triển cũ | [Lượt đầu](credit_audit.json), [bổ sung](catalog_recheck.json), [giới hạn](R3_SOURCE_AUDIT.md) |

[Kiểm trích đoạn](reference_inventory.json) · Trên 420 + 80 nguồn phát triển, cả 500 mã FLAC và 500 mã PCM đã đăng ký đều khác nhau. Đây là kiểm danh tính byte của đoạn sạch có sẵn, không có KTC. Chưa thể loại trừ bản sao bị chuyển mã, thay tốc độ hoặc trùng một phần bài. Không có xác nhận mới.

## R11 · Giảm công suất theo dải có tốt hơn ở cùng PQ không?

Tập phát triển được dùng lại, 80 nguồn và 560 đoạn. Cả 4/4 qua ngưỡng điểm. Không có điểm nào hơn biên đầy đủ, với 10.000 lượt hỗ trợ cho mỗi điểm. KTC 95% ghép theo nguồn, giữ nguyên mọi nguồn. Không có tập mới.

| Luật | Tỷ lệ giữ | ΔPQ so A0 [KTC] | ΔSSIM so M1 [KTC] | Lượt M1 | ΔSSIM so đầy đủ [KTC] | Cận điều chỉnh |
|---|---:|---:|---:|---:|---:|---:|
| w40k5 | 0,675000 | −0,024887 [−0,057982 … 0,000578] | 0,037433 [0,003556 … 0,124712] | 9666 | −0,001357 [−0,004118 … −0,000962] | −0,005109 |
| w50k5 | 0,721429 | −0,035043 [−0,068963 … −0,007792] | 0,006483 [−0,000451 … 0,058588] | 9932 | −0,002930 [−0,005222 … −0,001955] | −0,006090 |
| w65k5 | 0,782143 | −0,039629 [−0,074717 … −0,011446] | 0,004702 [−0,000149 … 0,024524] | 9956 | −0,001708 [−0,003204 … −0,000994] | −0,003609 |
| w75k5 | 0,832143 | −0,042874 [−0,077952 … −0,014713] | 0,002648 [−0,000387 … 0,010318] | 9484 | −0,001270 [−0,002392 … −0,000717] | −0,002648 |

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r11/protocol.json) · [Đo lường](../../artifacts/10_extension/v5/post_c3b/r11/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r11/receipts.json) · [Bảng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r11/review_tables.md) · [Khoảng FAD](../../artifacts/10_extension/v5/post_c3b/r11/fad_intervals.csv) · [Phản biện](SELF_REVIEW_R11.md)

## Screen01 · Kỹ thuật nhận diện bản ghi, không tính là vòng R2

[Kiểm công cụ](R3_SOURCE_AUDIT.md) trên 500 crop phát triển sẵn có, tạo truy vấn từ 80 ID trong số đó. Không có dữ liệu xác nhận. Mỗi ca bắt buộc đạt 80/80 ở grid78. Khi chỉ dịch thời gian, chênh tỷ lệ so center78 là 0,4500 [0,3375 … 0,5625]. Tốc độ ngoài lưới chỉ đạt 3/80 và trùng ba giây giữa đạt 0/80. Không dùng kết quả âm để cấp phép qua bộ lọc. [Giao thức](../../artifacts/10_extension/v5/post_c3b/screen01/protocol.json) · [Bảng](../../artifacts/10_extension/v5/post_c3b/screen01/summary.csv) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen01/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen01/receipt.json)

## Screen02 · Kiểm công cụ sau screen01

Truy vấn từ 120 nguồn khác trong 420 bản phát triển dùng cho huấn luyện. So với 500 crop cũ. Tám ca đã định trước đều 120/120. Chênh tỷ lệ khi tăng tốc giữa các nút so grid78 là 0,9000 [0,8417 … 0,9500]. Không có cờ khác ID. Dương trong phạm vi kiểm kỹ thuật, không chứng minh khả năng khái quát, không phải R3 hoặc vòng chấm phục hồi. [Chi tiết](R3_SOURCE_AUDIT.md). [Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen02/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen02/result.json) · [Toàn bộ so sánh](../../artifacts/10_extension/v5/post_c3b/screen02/summary.csv) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen02/receipt.json)

## R12 · Phân bố cùng mức thay đổi trên phổ phức

| Câu hỏi | Dữ liệu đã chạm | Kết quả | CI và kết luận | Nguồn |
|---|---|---|---|---|
| Đặt thay đổi tại vùng mơ hồ của X và rõ hướng của S có tăng SSIM ở cùng PQ? | Val phát triển cũ, 80 nguồn, 560 đoạn, bốn đầu ra gốc đã chấm riêng | 7 ID thuộc 6 nguồn trong mỗi đối chứng oriented và uniform vượt ngưỡng tương đối 10⁻⁶. Cả 3 lượt sửa cùng sai lệch, 0 hàng được chấm lại | Chưa có phép so cặp, chưa tính CI. Giữ vì lỗi kỹ thuật, không xét chọn. Không tái dùng làm xác nhận | [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r12/protocol.json) · [Sửa](../../artifacts/10_extension/v5/post_c3b/r12/repair.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r12/parity.json) · [Phản biện](SELF_REVIEW_R12.md) |

## R14 · Khả thi ở cùng PQ khi giữ mọi cổng

Tập phát triển Val đã dùng, 80 nguồn và 560 đoạn. Phép đo mới giải hai bài toán tối ưu từ các điểm từng đoạn đã có. Cùng 10.000 lượt theo nguồn, seed 42 và 80 lượt bỏ nguồn. Không có waveform mới, FAD ghép của hệ thật dùng lại các mảng đã gộp. Ở cả bốn mức, các cận bảo thủ là [−2, 2]. Kết luận chưa phân định, không đề cử. Không đủ điều kiện dùng làm xác nhận.

| Mốc | Ug − H | KTC 95% có điều kiện | Có miền | PQ dưới sàn | Thấp nhất và cao nhất khi bỏ một nguồn |
|---|---:|---:|---:|---:|---:|
| t35k5 | +0,009803 | [+0,006288 … +0,011381] | 9675 | 325 | +0,009250 … +0,009997 |
| t50k5 | +0,004850 | [+0,002466 … +0,006031] | 8539 | 1461 | +0,004496 … +0,005118 |
| t65k5 | +0,002917 | [+0,001279 … +0,003434] | 7735 | 2265 | +0,002466 … +0,003043 |
| t75k5 | +0,001487 | [+0,000140 … +0,001803] | 7143 | 2857 | +0,001301 … +0,001522 |

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r14/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r14/result.json) · [Bảng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r14/review_tables.md) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r14/receipts.json) · [Phản biện](SELF_REVIEW_R14.md)

## R13 · Tách lợi ích chỉnh phổ và lợi ích của quyết định giữ clip

Dữ liệu đã chạm gồm 420 nguồn train, 2.940 đoạn ngoài fold và 80 nguồn Val, 560 đoạn đã dùng ở các vòng trước. Đo mới bốn nhánh gồm 2.240 kết xuất, 16 luật có ngưỡng và so với toàn bộ 114 hệ cũ. Không có dữ liệu mới để xác nhận. Kết quả dương mô tả ở 24 cặp cùng ngưỡng. Chưa xác lập vượt biên cùng PQ. Đủ 10.000 lượt bootstrap ghép theo nguồn, seed 42.

| Ứng viên | ΔPQ so A0 [KTC 95%] | ΔSSIM so A0 [KTC 95%] | ΔSSIM cùng PQ [KTC 95%] | Cận dưới hiệu chỉnh |
|---|---:|---:|---:|---:|
| y40k5 | −0,014195 [−0,046684 … +0,011140] | +0,181540 [+0,167476 … +0,195406] | +0,001295 [−0,004512 … +0,003499] | −0,006933 |
| y50k5 | −0,022760 [−0,056233 … +0,004004] | +0,185622 [+0,171627 … +0,199552] | −0,003599 [−0,007861 … −0,000652] | −0,008859 |
| y65k5 | −0,025769 [−0,059701 … +0,002015] | +0,189486 [+0,175846 … +0,203112] | −0,002889 [−0,004514 … −0,000162] | −0,004836 |
| y75k5 | −0,027375 [−0,061006 … +0,000559] | +0,191469 [+0,177844 … +0,205010] | −0,001853 [−0,002465 … +0,000365] | −0,002743 |

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r13/protocol.json) · [Huấn luyện](../../artifacts/10_extension/v5/post_c3b/r13/training.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r13/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r13/receipts.json) · [Bảng chi tiết](../../artifacts/10_extension/v5/post_c3b/r13/review_tables.md) · [Phản biện](SELF_REVIEW_R13.md)

## R15 và R16 · Chỉ có bằng chứng trung gian

| Câu hỏi | Nguồn đã chạm | Đã làm | Chưa kết luận |
|---|---|---|---|
| [R15](../../artifacts/10_extension/v5/post_c3b/r15/protocol.json) đã hoàn nguyên đủ ba phép biến đổi chưa? | Cùng 80 nguồn Val, 560 đoạn mỗi phép | [Biên nhận GPU](../../artifacts/10_extension/v5/post_c3b/r15/extraction.json) có 3 lần dự đoán bổ sung, 1.680 SHA trong bản kê riêng, đã kiểm 8 trường hợp. | Chưa gộp hoặc tính KTC cho 5 ứng viên và 154 đối chứng. |
| [R16](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) có đủ ba bộ dự báo phân vị không? | Cùng 420 nguồn train, 2.940 crop 5 giây học riêng từng mô hình. Trọng số không vào Git. | [Ba biên nhận](../../artifacts/10_extension/v5/post_c3b/r16/training.json) có cùng thứ tự mẫu, 26.307 tham số, 10 epoch, 2.100 bước mỗi bộ dự báo, cả hai quyền đã đóng 403. | Chưa tính chất lượng, các KTC hoặc lợi ích độ rộng phân vị trên Val. |

Hai bước không thêm tập xác nhận. Đã đăng ký 11 vòng từ R06 tới R16 với tổng 174 phương án mới. Lượt dự đoán trung gian và mạng phụ huấn luyện không cộng thêm vào số chính sách. Số đã đánh giá đủ phải theo từng kết quả gộp riêng.

## screen03 · Kiểm tương thích phần mềm

Từ đặc trưng đã lưu của 80 nguồn Val, 560 đoạn, kiểm 133 luật cục bộ. Không thấy quyết định khác. Bổ sung kích hoạt M3 dựng cho kiểm thử, giữ nguyên hệ số đã học, so 139 luật kèm thứ hạng theo lô trên chín kích thước. Không có KTC, điểm chất lượng hoặc kết luận khái quát hóa. Không mở nguồn mới. [Lỗi ban đầu](../../artifacts/10_extension/v5/post_c3b/screen03/failure.json) · [Giao thức sửa](../../artifacts/10_extension/v5/post_c3b/screen03/repair.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen03/result.json) · [Phản biện](SELF_REVIEW_SCREEN03.md).

## R15 · Khi giữ cùng PQ, có thể tăng SSIM và vẫn qua mọi thuộc tính không?

Cùng 80 nguồn Val, 560 đoạn, năm đầu ra trực tiếp và 20 luật theo ngưỡng. 5 ứng viên so với 154 đối chứng, lấy mẫu lại 10.000 lần theo nguồn, seed 42. g100k5 có hiệu SSIM cùng PQ +0,000657 [0,000185 … 0,001128], cận dưới đã hiệu chỉnh +0,000138. Tỷ số stereo 0,331704 [0,269781 … 0,393919] trên 81 đoạn thuộc 47 nguồn, giới hạn 0,05. Không đảo khi bỏ nguồn. Tất cả 5 trượt stereo, 4 trượt thêm cận dưới. Dương ở phép so SSIM của một hệ, âm cho quyết định chính. Không chọn ứng viên. Tập này đã dùng phát triển và không hợp lệ cho xác nhận.

[Giao thức](../../artifacts/10_extension/v5/post_c3b/r15/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r15/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/r15/receipts.json) · [Bảng đầy đủ](../../artifacts/10_extension/v5/post_c3b/r15/review_tables.md) · [Kiểm độc lập](SELF_REVIEW_R15.md).

### screen05 · Xác minh phép so tuyến tính phụ

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen05/protocol.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/screen05/result.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen05/receipt.json) · [phản biện](SELF_REVIEW_SCREEN05.md). 15 ca dựng, 9, 40 và 83 nhóm với bảy dòng mỗi nhóm. Đạt kiểm mã, không đánh giá khôi phục hoặc độ phủ thống kê. Không có nguồn nhạc, điểm chọn hệ hay KTC hiệu quả.

### screen04 · Đường trích M3 trên âm thanh đã chạm

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/screen04/protocol.json) · [kết quả](../../artifacts/10_extension/v5/post_c3b/screen04/result.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen04/receipt.json) · [kiểm riêng](SELF_REVIEW_SCREEN04.md). 80 nguồn, 560 cặp Val của R2. Đủ 30 đặc trưng, không khác quyết định với 139 quy tắc. Kiểm kỹ thuật toàn lô, không có KTC chất lượng, không có tập mới. Chưa có bằng chứng đồng nhất từng thành phần với ma trận gốc không lưu.

### R16 · Đã gộp đủ 164 hệ trên Val phát triển

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r16/protocol.json) · [bảng](../../artifacts/10_extension/v5/post_c3b/r16/review_tables.md) · [kết quả](../../artifacts/10_extension/v5/post_c3b/r16/result.json) · [biên nhận](../../artifacts/10_extension/v5/post_c3b/r16/receipts.json) · [phản biện](SELF_REVIEW_R16.md). Cùng 80 bản thu, 560 đoạn đã chạm. 420 bản huấn luyện tách mã. ΔSSIM ở cùng PQ của n100k5 là +0,005483 [0,004150, 0,006935], của h100k5 là +0,002747 [0,001687, 0,004633]. Hai cận điều chỉnh dương. Hệ đầu trượt PQ, airy, boom. Hệ sau trượt clip 0,105700 [−0,038448, 0,122794]. [Một lần đảo theo nguồn](../../artifacts/10_extension/v5/post_c3b/r16/influence.json) khi bỏ 1458848. Không chọn lại. Không xác nhận độc lập.

### R18 · Chỉ phần huấn luyện

[Biên nhận ba mạng](../../artifacts/10_extension/v5/post_c3b/r18/training.json) · [đối chiếu](SELF_REVIEW_R18_TRAINING.md). 420 nguồn train cũ, 2.940 đoạn. Không thêm dữ liệu mới, không có điểm chất lượng, không có KTC hoặc quyết định về V5. Quyền tạm đã đóng. R17 đang triển khai độc lập.

## Đính chính nguồn của ô M0 và lần kiểm R19 đầu

| Câu hỏi | Dữ liệu | Kết quả, độ bất định | Kết luận và dữ liệu đã chạm |
|---|---|---|---|
| Sai số M0 ở ví dụ thay đổi quyết định | Val R16, một đoạn trong nhóm clip 63 nguồn và 96 đoạn | [Số của panel0](../../artifacts/10_extension/v5/post_c3b/r16/influence_correction.json) là 0,00097698. Trích dẫn cũ dùng c3b 0,00240076. Đây là một ô đã ghi, không có CI riêng. | [R16](SELF_REVIEW_R16.md) dùng panel0 khi gộp. Giữ toàn bộ nguồn. |
| Có thể phân rã theo mẫu số chưa | Val R16, 80 nguồn và 560 đoạn, 15 thuộc tính | [r1 lỗi](../../artifacts/10_extension/v5/post_c3b/r19/failure.json), không có tệp trả về hoặc CI mới | Chưa kết luận. [Sửa riêng dãy M0](../../artifacts/10_extension/v5/post_c3b/r19/repair.json). Không thêm nguồn hoặc biến thể. |

## Chẩn đoán R19 đã gộp

| Câu hỏi | Dữ liệu đã chạm | Kết quả | Diễn giải |
|---|---|---|---|
| Một bản thu chiếm đa số mẫu số clip? | Val R16, 63/96 trên 80/560 | 86,87% cho nguồn từng đảo kết luận. Do mô tả mẫu nên không báo CI của nồng độ. h100k5 trừ M0 +0,021607 [0,004119, 0,026168]. | Có, chỉ ở clip trong 15 thuộc tính. [Bảng](../../artifacts/10_extension/v5/post_c3b/r19/concentration.csv) · [phép so](../../artifacts/10_extension/v5/post_c3b/r19/result.json) · [phản biện](SELF_REVIEW_R19.md). Không có phương pháp mới hoặc xác nhận. |

## Phần học R20

[Ba phiên học](../../artifacts/10_extension/v5/post_c3b/r20/training.json) dùng 420 nguồn train, 2.940 đoạn. [Kiểm riêng](SELF_REVIEW_R20_TRAINING.md) xác nhận trọng số, không có CI chất lượng hoặc phép chấm Val trong phần học. Chưa được dùng để kết luận phương pháp.

## R17 · Dùng lại Val cho phát triển

| Câu hỏi | Split và số nguồn/đoạn | Ước lượng [KTC 95%] | Kết luận và bằng chứng |
|---|---|---|---|
| Ghép kênh có vượt đối chứng tại cùng PQ? | Val 80/560, cùng các vòng trước | ΔSSIM b100k5 +0,000124 [−0,002728, 0,000344], e100k5 +0,000231 [−0,002601, 0,000564]. | Cả hai đạt điểm nhưng cận hiệu chỉnh âm. [Bảng](../../artifacts/10_extension/v5/post_c3b/r17/review_tables.md) · [gốc](../../artifacts/10_extension/v5/post_c3b/r17/result.json). |
| Kênh hiệu có ảnh hưởng đến độ rộng? | Nhóm stereo Val 47/81 | Sai số b100k5 trừ g100k5 −0,145716 [−0,177502, −0,115338]. Khoảng cách ma trận e100k5 trừ power17 +0,031164 [0,018779, 0,047706]. | Có tác động mô tả, hai thước đo không đồng nhất. [Phản biện](SELF_REVIEW_R17.md). Tất cả nguồn trên đã dùng, không đủ điều kiện xác nhận. |

## Phạm vi loại trừ từ kho Bảo

[Kiểm EXT](SELF_REVIEW_MUSDB_HISTORY.md) tại e90618ce04 nối đúng 40 mã và tên trong danh mục đầu vào với 120 hàng đã đo ở bảng codec. Chỉ dùng trường danh tính. Loại các bản MedleyDB này khỏi mọi lượt xác nhận. [Biên nhận](musdb_history.json) không ghi điểm, khoảng hay tệp âm thanh. [Kiểm lại 982 hàng tổng hợp](SELF_REVIEW_SCREEN10.md) đến C dùng lại chính Val, không thêm bản thu hoặc cơ hội đề cử.

## R22 · Hai thước đo trên cùng một đoạn

Hậu kiểm trên các đoạn Val đã dùng ở R17, không thêm tín hiệu hay ứng viên. 53/81 đoạn stereo thuộc 35 trong 47 bản thu đồng thời giảm sai số độ rộng và tăng sai số ma trận ở e100k5 trừ power17. Tỷ lệ theo đoạn 0,6543 [0,5339, 0,7654] với tiêu chí dấu, cả hai thay đổi vượt 0,00001 thì còn 51/81. Trên cả 560 đoạn của 80 bản thu có 198 trường hợp. [Biên nhận và giới hạn BCa](SELF_REVIEW_R22.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r22/result.json).

## R18 · Bộ lọc phức chung

| Câu hỏi | Split và số nguồn/đoạn | Ước lượng [KTC 95%] | Kết luận và bằng chứng |
|---|---|---|---|
| f100k5 so cùng PQ trên 173 đối chứng | Val 80/560 đã dùng | ΔSSIM +0,000600 [0,000300, 0,000816], hỗ trợ 10.000 lượt | Qua cận, cả hai đầu mút trượt ngưỡng tuyệt đối. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r18/result.json) |
| f100k5 có qua cổng nhóm? | Cùng Val, giữ đủ | ΔPQ so A0 −0,173290 [−0,220672, −0,131996], stereo 0,306523 [0,259342, 0,339897] | Trượt PQ và sáu thuộc tính. [R6](SELF_REVIEW_R18.md). Không có xác nhận. |

## R21 lỗi trước chấm và câu hỏi R24

- [Đối chứng mean21](SELF_REVIEW_R21_REPAIR.md) · Val phát triển 80 nguồn, 560 đoạn dự kiến. Đã kiểm kết xuất nền đầu tiên và dừng trước xử lý. Số đoạn chấm bằng 0. Không có khoảng, không thay kết quả từng hệ. [Dấu kiểm](../../artifacts/10_extension/v5/post_c3b/r21/failure_mean21.json).
- [R24](SELF_REVIEW_R24.md) · cùng 80 nguồn, 560 đoạn của R17. Trên 47 nguồn có cả hai nhóm, hiệu tần suất trong bản +0,3255 [0,1825, 0,4573], biên phụ +0,3450 [0,2048, 0,4831]. Mô tả dương sau R22, không thêm phương án. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r24/result.json).
- [OpenMIC](SELF_REVIEW_OPENMIC.md) · siêu dữ liệu 20.000 khóa có sáu cặp cùng MD5 tệp đặc trưng, 0 cặp cùng MD5 Ogg. Kiểm kê toàn danh sách, không lấy mẫu, không tính KTC. Không dùng âm thanh hay chọn bản.

## Đối chiếu bổ sung nguồn có giọng tách riêng

[Biên nhận lịch sử EXT](r3_stems.json) · 100 tên, 94 bản được chuẩn bị, 6 ngắn, 0 lần chấm trong khâu chuẩn bị. Không tính thay cho phép chấm 40 bản MedleyDB ở bước sau. Cả 54 bản DSD cần làm rõ quyền. [MoisesDB](SELF_REVIEW_R3_STEMS.md) mới kiểm danh mục, không thống kê điểm, chưa có tập xác nhận.

## R20 · Phân bổ năng lượng theo thời gian

[Val sạch](../../artifacts/10_extension/v5/post_c3b/r20/result.json) · 80 bản, 560 đoạn đã chạm ở các vòng trước. [Kết quả](SELF_REVIEW_R20.md) âm. time20 so 178 đối chứng có ΔSSIM +0,000263 [−0,000899, 0,000640] ở cùng PQ. Clip 0,579400 [−0,044603, 0,659103] với 63 bản, 96 đoạn. [Đủ 179 hệ](../../artifacts/10_extension/v5/post_c3b/r20/policies.csv). Không dùng làm xác nhận.

## screen06 · Khôi phục đặc trưng của các quy tắc cục bộ

[Val sạch đã chạm](../../artifacts/10_extension/v5/post_c3b/screen06/result.json) · 80 nguồn, 560 đoạn. [Kết luận kỹ thuật](SELF_REVIEW_SCREEN06.md) đạt, sáu sai lệch cực đại bằng 0, không đổi quyết định ở 133 luật. Không chấm hiệu quả, không ước lượng CI cho tiêu chí so khớp từng phần tử. Đã kiểm [liên kết với screen04](../../artifacts/10_extension/v5/post_c3b/screen06/bindings.json).

## R25 · Có mất cận dương khi đối chứng có thể chọn X?

[Phân tích hồi cứu trên Val đã xem](../../artifacts/10_extension/v5/post_c3b/r25/result.json) · 80 bản, 560 đoạn. Giả thuyết âm. Không mất cận trong bốn cận dương, không có cận dương mới. n100k5 thay đổi −0,002143 [−0,003576, −0,001053]. [Giới hạn](SELF_REVIEW_R25.md). Không dùng làm xác nhận. Không có biến thể mới.

## Nguồn ngoài · Kiểm danh mục nhạc cổ điển

[330 dòng MusicNet, 145 tệp Musopen](r3_classical.json) · Tài liệu và tên, không có đoạn đã chấm. Chưa kiểm tính độc lập âm học, quyền từng bản hoặc số kênh. [Phản biện riêng](SELF_REVIEW_R3_CLASSICAL.md). Không đưa vào R3.

## screen13 · Hai vai trò của X

[Ba cấu hình dựng](../../artifacts/10_extension/v5/post_c3b/screen13/result.json) · 12, 40 và 80 nguồn nhân bảy. [Kiểm kỹ thuật](SELF_REVIEW_SCREEN13.md) đạt. Không đo hệ thật, không chọn dữ liệu xác nhận, không thêm phương án.

## Kiểm thêm trường giấy phép trước R3

[Metadata FMA](fma_attribution.json) · ba URL có tổng cộng 7.276 mã trong danh mục phát hành, giao hai chỉ dấu và các điều kiện đối chiếu có 356 mã từ 32 mã nghệ sĩ. [Phản biện](SELF_REVIEW_FMA_ATTRIBUTION.md). Chưa mở bản nhạc hoặc kiểm chất lượng. Không gán tư cách xác nhận.

## R27 · Độ nhạy của chênh ở cùng PQ

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r27/protocol.json) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r27/result.json) · [Đối chiếu riêng](SELF_REVIEW_R27.md). Val đã xem 80 bản, 560 đoạn. 37 trường hợp cũ, không thêm biến thể. Hai trong bốn cận dương giữ dấu khi chiếu miền 95% chung trên 7.388 tọa độ. n100k5 và h100k5 vẫn trượt điểm. Dương đối với giả thuyết nhạy cảm, chưa có xác nhận. Không dùng lại Val làm R3.

## R3 · Tiêu đề kỹ thuật

[145 khối STREAMINFO](musopen_format.json) · 42 byte metadata mỗi tệp, chưa chạm điểm. Hai kênh khai báo, không kết luận stereo thực, chưa đo âm thanh. [Phản biện](SELF_REVIEW_MUSOPEN_HEADERS.md).

## screen14 · Hai lựa chọn khác teacher

[Biên nhận riêng](../../artifacts/10_extension/v5/post_c3b/screen14/receipt.json) · [Đầu ra](../../artifacts/10_extension/v5/post_c3b/screen14/result.json) · [Phản biện](SELF_REVIEW_SCREEN14.md). 84, 280, 560 dòng dựng ở 12, 40 và 80 nhóm, giữ hai đầu ra trên cả trường thuộc tính. Chưa chạm dữ liệu mới.

## R28 · Quyết định giữa hai đầu ra R16

[Biên nhận](../../artifacts/10_extension/v5/post_c3b/r28/receipts.json) · [Đoạn và bảng gộp](../../artifacts/10_extension/v5/post_c3b/r28/result.json) · [Kiểm riêng](SELF_REVIEW_R28.md). Val đã xem, 80 bản và 560 đoạn. rise28 có chênh SSIM so 181 đối chứng +0,000261 [−0,000267, 0,000583], trượt clip. Kết quả âm, hai luật mới trên các tín hiệu đã có, không mở R3.

## Hai phép so trên Val đã hoàn thành sau R28

- [R21](SELF_REVIEW_R21.md) · 80 bản, 560 đoạn. [Số gốc](../../artifacts/10_extension/v5/post_c3b/r21/result.json). Giữ hai tổng công suất. Chênh SSIM ở cùng PQ −0,000677 [−0,001564, +0,000191]. Trượt clip và cận. Âm. Năm phương án.
- [R26](SELF_REVIEW_R26.md) · 420 bản train, 2.940 crop, cùng 80 bản Val và 560 đoạn. [Số gốc](../../artifacts/10_extension/v5/post_c3b/r26/result.json). Phối mạng dạng sóng với teacher. Chênh SSIM ở cùng PQ −0,104811 [−0,112040, −0,097870]. Âm. Ba phương án. Không dùng cho R3.

## Phạm vi bản thảo sau ba phép so

[Đối chiếu 40 ứng viên](SELF_REVIEW_FORTY_DRAFT.md) tổng hợp 14 vòng đã có quyết định trên cùng 80 bản Val. R25 và R27 chỉ bao phủ 37 ứng viên qua R20. [Phụ lục](paper/supplement.pdf) bổ sung R21, R26 và R28 theo bộ đối chứng riêng. 179 phương án phân tích đủ, 20 ở R12 bị ngắt và 5 đang xử lý trong R23. Không có mẫu xác nhận mới từ các vòng này.

- [screen15](SELF_REVIEW_SCREEN15.md) · Giữ tổng năng lượng yêu cầu và ma trận phổ stereo ban đầu trước tổng hợp. Đạt 15 ca dựng, loại 8 đầu vào sai. Không nguồn, không clip, không CI và không chạm dữ liệu. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen15/receipt.json) · [Sai số](../../artifacts/10_extension/v5/post_c3b/screen15/result.json).
- [screen16](SELF_REVIEW_SCREEN16.md) · 12 tín hiệu dựng và ba cách phân bổ, đủ 36 ô kỹ thuật. [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen16/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen16/receipt.json). Chỉ số sau tổng hợp là mô tả. Không bản thu, không CI, không chạm dữ liệu.

- [R23 log23 r1](SELF_REVIEW_R23_LOG.md) · Val, nguồn thứ nhất chưa chấm, 0/560 đoạn được chấm, không có CI. [Lỗi](../../artifacts/10_extension/v5/post_c3b/r23/failure_log23.json) tại phép so SHA của FLAC nền. Không phát sinh biến thể hoặc nguồn mới. [Phạm vi sửa](../../artifacts/10_extension/v5/post_c3b/r23/repair_log23.json).

- [R29](../../artifacts/10_extension/v5/post_c3b/r29/protocol.json) · Giữ ma trận phổ theo dải khi sửa mức có vượt biên ở cùng PQ không? Val sạch đã dùng, 80 bản, 560 đoạn, ba phương án, 192 đối chứng cho project29. [Kiểm thiết kế](SELF_REVIEW_R29_DESIGN.md). Chưa có kết quả hoặc CI, không thêm nguồn xác nhận.

- [screen17](SELF_REVIEW_SCREEN17.md) · Kiểm chia lô có làm sai các quyết định phụ thuộc thứ hạng không. Bảng dựng 12, 80, 114 nguồn × 7, không nhạc. [Sáu ca](../../artifacts/10_extension/v5/post_c3b/screen17/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen17/receipt.json). Dấu hiệu nhận diện đúng cả hai luật khi cố ý chia sai. Chỉ kiểm kỹ thuật xác định, không CI hoặc nguồn xác nhận.

- [R30](../../artifacts/10_extension/v5/post_c3b/r30/protocol.json) · Độ nhạy của cận so cùng PQ khi thay danh sách đối chứng và hiệu chỉnh sai số. Val đã dùng, 80 bản và 560 đoạn, dự kiến 42 ứng viên trong 198 hệ. [Khóa thiết kế](SELF_REVIEW_R30_DESIGN.md). Không thêm biến thể, chưa chạy hoặc có CI mới.

- [R31](SELF_REVIEW_R31_DESIGN.md) · Học phân vị của mức và sai phân có dấu. SonicMaster train 420 bản, 2.940 đoạn. Val đã chạm 80 bản, 560 đoạn. [Giao thức](../../artifacts/10_extension/v5/post_c3b/r31/protocol.json) có 201 đối chứng cho joint31. [Phiên học](../../artifacts/10_extension/v5/post_c3b/r31/training.json) đủ 10 epoch, 2.100 bước, seed 42, nạp lại khớp. Hai phiên dựng đang chạy. Chưa có kết quả gộp hoặc CI. Không dùng tập xác nhận.

- [R23](SELF_REVIEW_R23.md) · Phép giữ hai trung bình công suất. Val 80 bản đã chạm, 560 đoạn. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r23/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/r23/receipts.json). shape23 đạt điểm. So 188 đối chứng tại cùng PQ, ΔSSIM +0,000136 [−0,000212, +0,001042] với 10.000 lượt. Không đạt cận. Đóng hướng, không mở xác nhận.

- [SMD v2.1](SELF_REVIEW_SMD_DIRECTORY.md) · Thư mục ZIP và trang tác giả, 50 tên, tám mã người chơi. [Biên nhận](smd_directory.json). Không mở nhạc, không đo hiệu năng hay chọn nguồn. Chưa xác nhận quyền và không trùng bản.
- [screen18](SELF_REVIEW_SCREEN18.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen18/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen18/receipt.json). Kiểm pha trên 12 tín hiệu dựng, bốn cách xoay. Đạt 48/48 tổ hợp. Hai giá trị vượt biên ở mỗi nhánh quá tải. Không có nhạc thật, CI hay điểm chất lượng.

- [screen19](SELF_REVIEW_SCREEN19.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen19/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen19/receipt.json). Ghép 202 hệ trên ba bảng dựng 77, 567 và 133 đoạn. Kiểm đúng 15.848.112 giá trị. Từ chối đủ 15 ca sai ở mỗi cỡ. Không chạm nguồn xác nhận, không CI hay điểm hiệu năng.

- [R32](SELF_REVIEW_R32_DESIGN.md) · [Giao thức](../../artifacts/10_extension/v5/post_c3b/r32/protocol.json). Kiểm tác động của một bước pha trên cùng độ lớn với free29. Val đã chạm 80 bản và 560 đoạn, một ứng viên, 204 đối chứng, chưa có kết quả hoặc CI. Không học thêm hoặc mở nguồn xác nhận.

- [Kiểm tiêu đề SMD](SELF_REVIEW_SMD_REPERTOIRE.md) · [Biên nhận](smd_repertoire.json). 13 tên SMD và tám mục MAESTRO có chung dấu hiệu văn bản. 19 cặp, chưa xác nhận trùng bản thu. Không có phép đo âm thanh hoặc lựa chọn R3.

- [R33](SELF_REVIEW_R33_DESIGN.md) · [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r33/protocol.json). Chẩn đoán hồi cứu D, F, E, M trên đúng 189 hệ R23. Không thêm biến thể, không sửa quyết định và chưa có kết quả.

- [R33 r1](SELF_REVIEW_R33_REPAIR.md) · [Lỗi](../../artifacts/10_extension/v5/post_c3b/r33/failure.json) sau ước lượng, không tệp. [Sửa](../../artifacts/10_extension/v5/post_c3b/r33/repair.json) chỉ thay một chỉ số khi kiểm PQ. Giữ cùng bảng, không tăng số hệ.

- [R33 đã kiểm](SELF_REVIEW_R33.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/r33/result.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r33/receipt.json), [khoảng](../../artifacts/10_extension/v5/post_c3b/r33/gap_intervals.csv), [phân nhóm](../../artifacts/10_extension/v5/post_c3b/r33/gap_partition.csv). Trong 2.284 lần M không dương có 2.224 lần F dương. Trong đó 2.208 lần mất miền E. R23 không được mở lại.

[Kiểm R33 trong bản thảo](SELF_REVIEW_REMATCH_DRAFT.md) dùng [bảng khoảng](../../artifacts/10_extension/v5/post_c3b/r33/gap_intervals.csv) và [bảng phân nhóm](../../artifacts/10_extension/v5/post_c3b/r33/gap_partition.csv) tại 85aa0fb. Val 80 bản, 560 đoạn. Cận phân vị SSIM là +0,000024 khi giữ hỗn hợp và −0,000212 khi ghép lại đủ hệ. Chỉ phép thứ hai luôn ghép cùng PQ. Chẩn đoán trên dữ liệu đã xem. Không thay quyết định. [Sổ](run_index.csv) đã kiểm 230 phiên, giữ r1 thất bại.

## R29 · Đã tính trên Val và giữ nguyên mọi bản

| Câu hỏi | Nguồn và phạm vi | Kết quả, CI95 | Quyết định |
|---|---|---|---|
| Chiếu công suất có giúp vượt biên? | [Giao thức](../../artifacts/10_extension/v5/post_c3b/r29/protocol.json), 80/560 Val đã chạm, 192 đối chứng | ΔSSIM cùng PQ +0,001639 [+0,000311, +0,002902], clip +0,189428 [−0,038500, +0,217440] trên 63/96 | Không đề cử. [Kết quả](../../artifacts/10_extension/v5/post_c3b/r29/result.json), [biên nhận](../../artifacts/10_extension/v5/post_c3b/r29/receipts.json), [phản biện](SELF_REVIEW_R29.md). |
| Bỏ từng bản có thay đổi kết luận? | [80 lần](../../artifacts/10_extension/v5/post_c3b/r29/omissions.csv) cùng Val | 79 lần còn trượt điểm, một lần qua. Đây là kiểm độ nhạy, không gán CI. | [Hai thuộc tính đổi phía](../../artifacts/10_extension/v5/post_c3b/r29/guard_changes.json). Không loại nguồn. |

[R31](SELF_REVIEW_R31_DESIGN.md) đã chấm cả hai nhánh trên cùng Val, chờ tổng hợp theo thứ tự đã đăng ký. [Western](SELF_REVIEW_SMD_WESTERN.md) và [FMA](SELF_REVIEW_FMA_CC0.md) chỉ kiểm danh mục. Không truy cập âm thanh mới, không có ứng viên R3.

## Sau khi đủ 198 hệ

[R30](SELF_REVIEW_R30.md) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r30/projection.csv) · Trên Val đã dùng, 80 nguồn và 560 đoạn, hệ số 4,224399 cho 42 ứng viên qua 16 vòng. Khi so với 197 hệ khác, h100k5 −0,001233 [−0,004445, −0,000345], n100k5 −0,002426 [−0,006399, +0,001371]. Miền chiếu đồng thời, không thay các CI gốc. Không còn cận dương có bảo đảm ghép. Không có biến thể mới hay lượt xác nhận.

[R31](SELF_REVIEW_R31.md) · [Bảng](../../artifacts/10_extension/v5/post_c3b/r31/review_tables.md) · 420 bản học, 80 bản Val đã dùng và 560 đoạn. joint31 có chênh SSIM −0,001817 [−0,002783, −0,001111] ở cùng PQ, 201 đối chứng. clip +0,376946 [−0,038918, +0,429507]. Hai điều kiện trượt. [Bỏ từng nguồn](../../artifacts/10_extension/v5/post_c3b/r31/omissions.csv) không thay dấu chênh SSIM. Không đề cử. Không có dữ liệu xác nhận mới.

[screen20](SELF_REVIEW_SCREEN20.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen20/result.json) và [biên nhận](../../artifacts/10_extension/v5/post_c3b/screen20/receipt.json). Kiểm năng lượng và Gram theo thời gian trên 12 tín hiệu dựng, ba phép chiếu, năm kiểm riêng. Qua 36/36 ô. Không có bản thu, điểm khôi phục, KTC hoặc đề cử. Ca quá tải vẫn làm đổi Gram sau ghi. Không dùng tín hiệu dựng cho R3.

[Đăng ký R34](../../artifacts/10_extension/v5/post_c3b/r34/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_R34_DESIGN.md). Cùng 80 bản Val đã dùng, 560 đoạn, ba hệ mới, 207 đối chứng cho một ứng viên. Chưa có kết quả hay KTC. R32 ưu tiên trước. Không dùng làm xác nhận.

## R32 · Kết quả đã đối chiếu, Val đã chạm

| Câu hỏi | Nguồn | Kết quả, khoảng 95% | Quyết định |
|---|---|---|---|
| Xoay pha chung khi cố định độ lớn có giúp chọn hệ? | [R32](../../artifacts/10_extension/v5/post_c3b/r32/result.json), 80 bản, 560 đoạn | ΔSSIM cùng PQ −0,000014 [−0,000523, +0,000014] so với 204 đối chứng. clip +0,323812 [−0,039357, +0,369435] trên 63 bản, 96 đoạn | [Không đề cử](SELF_REVIEW_R32.md) |
| Lợi ích pha có còn sau xuất? | [Chi phí tương đối với bản sạch](../../artifacts/10_extension/v5/post_c3b/r32/review_tables.md), 80/560 | So với free29, −0,0001993 [−0,0002324, −0,0001707], không có đoạn mất trọng số | Đạt điều kiện mô tả, không dùng để chọn |
| Một bản có thể giải thích cả hai lỗi? | [80 lần bỏ](../../artifacts/10_extension/v5/post_c3b/r32/omissions.csv) | 79 chênh âm. Hai lần đổi phía theo điểm và chênh thuộc hai bản khác nhau. Không gán khoảng cho số lần bỏ | [Giữ mọi bản](../../artifacts/10_extension/v5/post_c3b/r32/guard_changes.json) |

[AlbumDB và ChoraleBricks](SELF_REVIEW_ALBUM_CATALOG.md) chỉ kiểm siêu dữ liệu. Chưa đọc bản thu, chưa xác nhận quyền, chưa có số đo R3.

## R34 · Val đã dùng để phát triển, không dùng cho R3

| Câu hỏi | Nguồn | Kết quả, khoảng 95% | Quyết định |
|---|---|---|---|
| Lợi thế ở cùng PQ có còn khi so đủ? | [R34](../../artifacts/10_extension/v5/post_c3b/r34/result.json), 80 bản, 560 đoạn | ΔSSIM +0,000259 [−0,000470, +0,000834] với 205 hệ, −0,000255 [−0,000483, −0,000152] với 207 hệ | [Không đề cử](SELF_REVIEW_R34.md) |
| Mômen sau xuất có gần bản sạch hơn free29? | [Phép so ghép](../../artifacts/10_extension/v5/post_c3b/r34/review_tables.md), 80/560 | Bản sạch +0,0016489 [+0,0002423, +0,0032547], nền −0,0520914 [−0,0567136, −0,0476600] | Hai chiều trái dấu |
| Chỉ một nguồn làm trượt cả hai cổng? | [80 lần bỏ](../../artifacts/10_extension/v5/post_c3b/r34/omissions.csv), [cờ đổi](../../artifacts/10_extension/v5/post_c3b/r34/guard_changes.json) | clip +0,108033 [−0,039311, +0,125513], 96 đoạn từ 63 bản, chỉ một cờ đảo. Chênh cùng PQ luôn âm | Giữ mọi bản |

[MULTIVOX và LM-SSD](SELF_REVIEW_VOICE_CATALOG.md) mới kiểm metadata, chưa chọn nguồn, chưa đọc âm thanh hoặc tính điểm.

## R35 trước khi đo

[Đăng ký](../../artifacts/10_extension/v5/post_c3b/r35/protocol.json) · [Phản biện thiết kế](SELF_REVIEW_R35_DESIGN.md). Cân bằng theo mức có giúp vượt cả hai cổng khi giữ tổng công suất từng ô phổ? Dữ liệu phát triển đã dùng từ trước, 420 bản học với 2.940 đoạn và 80 bản đánh giá với 560 đoạn. Một ứng viên và hai đối chứng bổ sung. Chưa có số đo hay CI. Chưa chạm dữ liệu ngoài cho vòng này.

## R35 · Kiểm phép học

| Câu hỏi | Dữ liệu đã dùng | Kết quả | Suy luận và phạm vi |
|---|---|---|---|
| Có giải đúng hai hệ ridge từ cùng thống kê không? | Chỉ phần học SonicMaster, 420 bản, 2.940 cặp năm giây, 431 khung mỗi cặp | [Sai số phương trình](../../artifacts/10_extension/v5/post_c3b/r35/training.json) lần lượt 6.245e-17 và 9.0206e-17. Nạp lại trùng trên lô cuối | [Đạt kỹ thuật](SELF_REVIEW_R35_FIT.md), CI không áp dụng. Chưa có kết luận trên 80 bản phát triển đã chạm từ các vòng trước |
| Sáu tập Sousa có bao nhiêu bản độc lập? | Metadata của 210 tệp, không sử dụng âm thanh | [114 tên bỏ đuôi, 106 khóa tên bài](sousa_catalog.json), 96 cặp tên cùng gốc | [Chưa xác định](SELF_REVIEW_SOUSA_CATALOG.md). Không có điểm hoặc CI, chưa ghi danh R3 |

[Musopen](SELF_REVIEW_MUSOPEN_EDITIONS.md) · Bốn hồ sơ và ba mục lục. Có thể đếm các bản phát hành là nguồn độc lập không? Hai gói 2012 cùng mục lục, 145 tên M4A khớp 145 tên FLAC sau chuẩn hóa. Chưa xác minh dạng sóng hay quyền từng bản. Không có điểm, CI hoặc lựa chọn cho R3.

## R36 · Đăng ký trước khi có kết quả R35

| Câu hỏi | Phạm vi | Tình trạng |
|---|---|---|
| Dùng đồng thuận theo thời gian có vượt đối chứng hằng cùng năng lượng cập nhật và biên cùng PQ không? | Val phát triển 80 nguồn × 7, 560 đoạn mỗi phương án. Dùng lại bốn dự đoán float cùng checkpoint và free29. | [Giao thức](../../artifacts/10_extension/v5/post_c3b/r36/protocol.json) · [Phản biện](SELF_REVIEW_R36_DESIGN.md). Hai phiên CPU đã cấp. Chưa có điểm, KTC hoặc đề cử. Chỉ agree36 đủ tư cách được xét. Val tiếp tục là dữ liệu đã chạm. |

[Đối chiếu tên Chopin](SELF_REVIEW_CHOPIN_CATALOG.md) chỉ đọc metadata và sách. Không đo, mở âm thanh hoặc lập tập R3.

## Kiểm kỹ thuật và danh mục sau đăng ký R36

| Câu hỏi | Phạm vi | Kết luận và dữ liệu đã chạm |
|---|---|---|
| Có thể giải lệnh dB với các tam giác chồng lấn và đối chiếu nghiệm dày không? | [Thiết kế](SELF_REVIEW_SCREEN21_DESIGN.md) và [kiểm trước chạy](SELF_REVIEW_SCREEN21_PREFLIGHT.md), 12 tín hiệu dựng × 2 phép giải, năm phép thử riêng. | [Đã kiểm](SELF_REVIEW_SCREEN21.md) 24/24 trường hợp, năm phép thử, chênh nghiệm dày tối đa 6,66134 × 10⁻¹⁶. Không có bản nhạc, phiên nguồn, kho dữ liệu hoặc KTC. Không thêm ứng viên và không tính vào các vòng phát triển. |
| Có thể coi từng lượt của 76 bài JazzSAMBA là một nguồn xác nhận khác nhau không? | [Đối chiếu danh mục](ensemble_catalog.json), hai cách thu, sáu đội hình. Chỉ đọc gói metadata và tài liệu. | Hai nhạc công chung ở mọi bài. Chưa xác nhận quyền từng bản hoặc tính độc lập. Không có số đo âm thanh hoặc KTC, chưa tuyển R3. |

### Đơn vị xác nhận và cơ chế ghép

[Netlabels](SELF_REVIEW_NETLABELS.md) có hai mục trùng tệp WAVE dù MP3 khác mã băm. Chỉ đối chiếu danh mục, chưa xét chọn bản thu. [Screen22](SELF_REVIEW_SCREEN22.md) kiểm danh sách 211 và 213 hệ trên 11 và 40 nguồn dựng mỗi danh sách. Đủ 480 phép kiểm thống kê, sai lệch lớn nhất bằng 0. Mỗi ca từ chối đủ 11 kiểu lỗi. Không có bản nhạc, điểm hệ thống hoặc xác nhận độc lập.

### Từ dự báo tỷ lệ công suất đến hiệu quả sau xuất

| Câu hỏi | Dữ liệu đã chạm | Kết quả và giới hạn |
|---|---|---|
| [R35](SELF_REVIEW_R35.md) có đưa share35 qua cả hai điều kiện? | [Học](../../artifacts/10_extension/v5/post_c3b/r35/training.json) trên 420 bản, 2.940 cặp SonicMaster. [Đo](../../artifacts/10_extension/v5/post_c3b/r35/result.json) lại Val 80 bản, 560 đoạn. | Âm. ΔPQ −0,032609 [−0,066200, −0,002911], ΔSSIM +0,203893 [+0,190789, +0,216905] so với A0. Clip 0,160777 và stereo 0,095228. [Cận cùng PQ](../../artifacts/10_extension/v5/post_c3b/r35/review_tables.md) với 210 đối chứng âm, hiệu −0,000033 [−0,000292, +0,000027]. Không đủ điều kiện R3. |
| [Dự báo có giúp cân bằng?](../../artifacts/10_extension/v5/post_c3b/r35/receipts.json) | Cùng 560 đoạn sau PCM24, đo với bản sạch. | Dương cho đích phụ với linear35, hiệu sai số −0,010992 dB [−0,013761, −0,008873]. Với free29, sai số độ rộng tăng 0,004404 [0,002308, 0,006996]. [Một lần đổi cờ clip](../../artifacts/10_extension/v5/post_c3b/r35/guard_changes.json), không thay kết luận. |
| [Screen23](SELF_REVIEW_SCREEN23.md) có bảo toàn ràng buộc của lệnh và tách được hai nghiệm? | [12 ca dựng](../../artifacts/10_extension/v5/post_c3b/screen23/result.json), năm phép thử. Không bản thu. | Đạt kiểm kỹ thuật. Sai khác giữa hai phép chiếu dưới 9,44 × 10⁻¹⁶ dB ở 36 khung kiểm. Chênh lệch hai bộ giải trên nhiễu dài sau xuất 0,00363115 dB trung bình tuyệt đối. Không CI hoặc chọn phương pháp. |

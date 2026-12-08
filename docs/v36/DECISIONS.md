# Quyết định
- Ngày 07/12/2026, origin/main trùng mốc nhóm `1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374`. Nhánh V36 bắt đầu từ mốc đó.
- Checkout chọn tệp để đọc protocol được chỉ định mà tránh tải dữ liệu Locked Confirm và audio official test ngoài Dev 280. Mã và kết quả mới dùng các đường dẫn V36.

- Bootstrap ghép theo nguồn lấy seed 20261119 từ protocol. So guard theo A0 tương ứng cho mỗi chế độ prompt và báo thêm đối chứng cùng A0_gt. AUROC dùng u_loc trung bình mỗi clip trước deadzone.
- Audit val chép riêng logic format_row của scripts/generate_manifests.py để chỉ xuất val, giữ các trường và bổ sung chỉ số shard theo nguồn. R1 bị ngắt khi tải metadata sau khoảng 67 MB. R2 tải theo khoảng 4 MiB và xác nhận SHA-256 bằng Git LFS OID trước khi đọc.

- R2 hoàn tất trên CPU Kaggle. File chỉ mục phụ có hai ký tự cuối là dấu gạch ngược và chữ n. Bản tải gốc vẫn ở output R2. Bản bàn giao thay đúng hai ký tự đó bằng xuống dòng và đã đọc lại đủ 3.780 ID. Manifest CSV và audit JSON giữ nguyên byte.
- Roster IAD lấy từ các hàng focus_union trong evaluation_c1_186.jsonl sau bước loại bản thu trùng. Bốn manifest stage trước đó chứa 279 bài nên không dùng làm số cuối.
- Checkpoint Audiobox chính thức ở revision 9b1dd8e5df9af7216e836a98974fe3b82c56ded6 có LFS OID trùng hash nguồn Dev. Scorer phải đo hash tệp thực tế bên trong worker khi chấm.

- Dev dùng API tải riêng từng WAV theo danh sách 280 ID. Mỗi clean, input và A0 đã so SHA với manifest. Các kernel hoặc dataset nguồn được đọc ở cấp tệp. W4 dùng A0_gt gốc ở đầu vào của lượt chấm mới.
- Medley Sample tái dùng nguyên CASES, hàm EQ, tạo vang, degrade, load và save_audio từ ba script a1_followup. Bản chép medley_cases.py thay duy nhất tên gọi audio.make_reverb thành make_reverb. Đã giữ cả bước chuẩn hóa 0,85 và PCM trung gian của Sample trước bước 0,65 của extended.
- gamma_one.py kế thừa V5BlindRouteNet và chép đúng phương thức _decode_blind_route. Phương thức thêm torch.ones_like(gamma_bins) ngay trước gm_eff theo arm B2. Chỉ dùng cho MedleyDB sau khi tái lập trên Dev.

- Bảo giao quyền chọn cách xử lý các khối Parquet nén chung. Ưu tiên FLAC đã tách riêng và khóa revision. Với phần còn lại, worker chỉ đọc cột ID, input và sample rate, xác minh split/ID/nguồn/prompt từ sidecar rồi đẩy bộ lọc ID val vào Arrow trước khi xuất bất kỳ waveform nào. Ghi riêng số hàng dùng khối chung.

- Sau khi soát đủ cache cũ, 1.822/3.500 đầu vào có FLAC riêng đã kiểm SHA. 1.678 đầu vào lấy từ Parquet gốc, trong đó 611 nằm ở khối có test ngoài Dev. Các stage chỉ xuất ID val trên manifest. Bản val sinh mới toàn bộ A0, không dùng output A0 cũ của IAD.
- Đã kiểm cú pháp Python và so AST decoder γ=1. Hai phương thức trùng kể cả decorator tắt autocast sau khi bỏ đúng dòng gán gamma_bins = torch.ones_like(gamma_bins).
- Tái dùng trạng thái kết thúc đã xác minh khi API trả cùng phiên bản hoặc cùng mốc last_run_time cũ. Trước mỗi submit vẫn đọc quota, danh sách kernel hiện tại và trạng thái các phiên mới, gần đây hay còn hoạt động. CANCEL_ACKNOWLEDGED là cuối phiên.

- Val input R1 cho s1 và s3 dừng khi máy chủ ngắt dải 8 MiB. Hai kernel đã xuất lần lượt 7 và 14 FLAC hợp lệ. R2 bảo toàn các tệp này, đọc mỗi dải tối đa 2 MiB và nối lại từ byte đã nhận. Các shard 0, 2, 4 đã đủ 700 clip và 100 nguồn mỗi shard.
- Mã evaluator chính thức có SHA-256 c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456 với LF. Chuyển chính nội dung này sang CRLF cho SHA 41f028cacd05e7870268ac70ffb8ca47fd335a3177f393f764d47f2bdd607613 như protocol của nhóm.

- A0-load R1 kiểm riêng việc nạp teacher trên Kaggle CPU trong khi parity GPU xếp hàng. Biên nhận ghi số lần forward là 0. Giữ nguyên một job GPU cho 10 ID.
- Tìm trên Drive đã kết nối theo thư mục và tên ba bản phối, cùng danh sách release của repo nhóm, đều chưa tìm được bộ MedleyDB extended. Sử dụng số cũ do Bảo cung cấp trong bảng tham khảo riêng.

- B2_gamma1 là phép tái lập trên A0_gt lưu trữ, độc lập với A0 tái sinh. Sau khi khớp hash 280 WAV A0 và kiểm được parity v3 trực tiếp trên CPU, chạy B2 trên hai shard Kaggle CPU theo nguồn. Chấm PQ và Mel-SSIM trên PCM16 bằng scorer đã khóa. W4 giữ nguyên năm arm đăng ký và cổng A0 GPU; không tính lại arm gamma trong W4.

- S3 R2 dừng vì Hugging Face trả HTTP 504. Đã đối soát danh mục dataset private `doanemily/sc203-v36-preserved-s3-r2` với 47 FLAC từ kernel lỗi. Cả 14 SHA từ R1 đều khớp. SHA-256 của chỉ mục phục hồi là `7633f258ac9e2e647b433ebe1174d2d9eebe85691401adb08cf6968d29475a68`. R3 thử lại lỗi HTTP tạm thời từ byte còn thiếu, thu hẹp khoảng đọc và xử lý tiếp phần Parquet khác nếu một khoảng vẫn lỗi. Receipt hoàn tất yêu cầu đủ tập ID của shard.
- Job sinh val kiểm SHA của receipt Parquet trên mount với `ready_sN.json`. Số frame A0 xuất phải nằm trong các độ dài đã đo ở parity với input 30 s. Header của cả 10 WAV input đã khóa đều ghi 1.323.000 frame.
- Dùng scorer phổ của W4 để đối chiếu input và A0 lưu trữ trên 10 clip parity với 20 hàng lịch sử trong `oracle_b2_dev280/spectral.json`. Các đại lượng đối chiếu gồm Mel-SSIM, Mel-KL×1000, Reverb MSD và từng guard hiện diện trên các clip này.

- Tối 07/12, API xác nhận parity GPU v1 vẫn QUEUED, mã trên Kaggle khớp SHA của lệnh gửi và tài khoản còn 29,42 GPU-giờ. Giữ một lượt GPU. Phép kiểm CPU riêng dùng clip đầu, toàn bộ 30 s và đường Euler fp32 đã khóa để đối chiếu waveform thực với A0 lưu trữ.
- Sau khi hai shard γ=1 đạt cổng tái lập, chấm mới PQ của 280 A0_gt đã kiểm hash trên CPU. Ghép từng ID với điểm γ=1 từ hai shard vừa chạy, dùng cùng checkpoint Audiobox và cùng khoảng frame. Báo ΔPQ với CI95 theo nguồn. Việc chọn γ vẫn thuộc Thảo Anh.
- Sau phép kiểm A0 CPU trên clip đầu, xác minh riêng backend CPU trên đủ 10 ID trước khi chạy hai bài MedleyDB trong lúc GPU xếp hàng. CPU tái dùng waveform và PQ của clip đầu theo SHA, chỉ sinh thêm chín A0. Mỗi nguồn Medley thuộc đúng một shard. Chấm PQ và CLAP cùng backend CPU cho bốn arm.
- S1 R2 đã xuất đủ 369 FLAC đã ghi tiến độ, gồm bảy tệp R1 đúng SHA. Đóng thành một TAR sau khi kết nối bị ngắt lúc Kaggle mở phiên upload cho từng tệp. Dataset private đã được đọc lại qua hai trang danh mục. Chỉ mục SHA-256 `54c18d1420e55620e8528317e9e9829e14e7184c5a22b9e77f08cba9a2a05cc9`. S1 R3 cần lấy bảy variant của nguồn 781886.
- W4 có thể dùng cùng đường CPU sau khi đối chiếu đủ mười A0 tái sinh và chunk v3 với ngưỡng đã đăng ký. Phương án này xử lý hàng đợi GPU kéo dài. Tất cả 280 clip dùng cùng backend, prompt chung và năm arm. Ba shard CPU giữ nguyên cả nguồn, lần lượt 98/91/91 clip. Cả hai scorer đối chiếu SHA của các receipt suy luận trước khi gộp điểm. C1 vẫn sinh trên GPU.

- Đã chọn CPU cho toàn bộ W4 và hai bài MedleyDB sau khi xác minh đủ 10 clip. Cả 10 đạt |ΔPQ| ≤ 0,01, sai khác tuyệt đối trung bình 0,00002756 và chunk v3 có max abs 0. Hai clip vượt mốc kiểm nhanh 0,00005 đã được đo lại trên waveform, có độ trễ 0 mẫu và cùng mốc căn teacher. Sai khác Mel-SSIM lớn nhất 0,00000237. Khi chọn backend, GPU parity v1 vẫn QUEUED và chưa có ref suy luận nào cho hai panel. Giữ năm shard A0 val cho GPU sau khi backend đó đạt parity.
- Kaggle trả HTTP 429 khi kiểm lại các kernel đã kết thúc trước shard Medley cuối. Controller dùng danh sách tài khoản mới nhất và đối chiếu chính xác mốc run của các slug V36 đã có receipt kết thúc. Các job còn hoạt động, thay đổi phiên, chưa rõ trạng thái hoặc thuộc lane khác gần đây vẫn được hỏi qua API, cùng quota thật trước từng lần gửi. Sau khi đối soát, chỉ shard Medley còn thiếu được gửi.

- Rạng sáng 08/12, hai shard MedleyDB đã xuất đúng 24 FLAC mỗi shard. Tập ID, frame, SHA manifest, parity CPU và bằng chứng tái lập γ=1 trùng giữa hai shard. Hai scorer dùng đúng các ref này. Summary ghi ref từng scorer, SHA manifest và SHA bảng theo clip để đối soát khi đưa số vào báo cáo.
- Kiểm riêng GPU đang xếp hàng. Kaggle xác nhận mã parity v1 khớp biên nhận, accelerator `NvidiaTeslaT4` trùng với đợt bootstrap GPU đã COMPLETE trên chính maitvng. Quota còn 29,42 GPU-giờ, trạng thái vẫn QUEUED và API chưa ghi lỗi. Giữ phiên đang xếp hàng.

- MedleyDB Sample dùng cùng 1.320.960 frame ở bốn arm trên từng clip. Hai scorer và summary đã hoàn tất. 64 hàng CSV khớp manifest, điểm phổ, PQ và radar. CI95 mô tả hai bài. A0 tái sinh có PQ 8,0076, nên bảng mới mang nhãn “regenerated, không so trực tiếp với số cũ”.
- Đã kiểm quyền đọc bộ trọng số qua cả ba tài khoản lease cho C1. Từng tài khoản lấy được SC203_ASSETS.json của dataset đóng băng với SHA-256 `db7ec26647a678a0d1b7a757bedc81500765514fd0548ba39f740b8208bc22e1`, đúng tệp runner kiểm trước khi nạp teacher.
- Kiểm trên manifest val thật cho thấy bộ đóng gói cũ đổi 3.501 dấu xuống dòng CRLF thành LF, khiến SHA-256 trên worker thành `cbd1285700a252d3742dc30fb58d29b57c66007080005168ba00469ee17f0c3b`. Đã sửa đường đóng/mở gói để bảo toàn byte. Phép thử bằng chính bộ mở gói và CSV gốc khôi phục đúng 996.957 byte với SHA-256 `ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b` trước khi gửi bất kỳ shard A0 val nào.
- Chọn shard val 3 để thử bước chuẩn bị PCM của chính runner trên Kaggle CPU sau khi sửa đóng gói. Shard dùng cả 372 FLAC riêng và 328 FLAC từ stage Parquet R3. Phép thử chỉ đọc input, độc lập với parity GPU và dùng cùng hàm chuẩn bị PCM như khi sinh A0. Lượt này đã COMPLETE với 700 đầu vào stereo 44,1 kHz, 1.323.000 frame/clip, 0 lượt forward A0 và SHA manifest trùng bản đã khóa. Receipt `artifacts/v36/val/mount_s3.json` có SHA-256 `0ad260ef9d41d25ec80629cbe3d2527873773319fe51eaa27ba215db25b58e7f`.
- GPU parity R1 trên Tesla T4 tái tạo 10/10 WAV A0 cùng SHA với bản lưu, sai khác PCM và chunk v3 bằng 0. Giữ runner fp32, Euler 10 bước, seed 0 và guidance 1 để sinh A0 prompt gốc cho val. [Biên nhận parity](../../artifacts/v36/parity/result.json)
- Đã xác nhận từng stage private và gửi năm shard A0 prompt gốc trên ba tài khoản đã lease. API Kaggle trả đúng phiên bản 1, mã nguồn, hai dataset và kernel input cho từng job. Khi thu kết quả, đối chiếu SHA của từng input, cấu hình A0 và số frame với cổng GPU. Khi đọc lại dataset, so định dạng FLAC, SHA PCM và đỉnh PCM của từng clip. [Danh sách job đã gửi](../../artifacts/v36/val/gt_generation_jobs.json)

- Ghi biên nhận tải theo shard sau khi đối chiếu từng SHA FLAC với worker và kiểm lại toàn bộ danh sách tệp. Khi đóng gói dataset, kiểm SHA biên nhận cục bộ trước khi tạo TAR và mang theo SHA biên nhận gốc của từng kernel. Khi nhận manifest bàn giao, đối chiếu thêm SHA với metadata gói đã chuẩn bị trên Mac.

- W4 đã đối chiếu config và SHA biên nhận trên cả ba shard với parity CPU. Sáu phép đối chiếu chunk ở đầu các shard cho `v3_gt` và `v3_blind` đều có max abs 0. Hai scorer CPU private phiên bản 1 dùng cùng ba ref suy luận, cùng hai dataset Dev. Scorer PQ/CLAP gắn thêm bộ trọng số đã khóa. SHA-256 mã scorer phổ là `df94dcc54514ef3575a8a6999234a3a2f96be0adc043de62ce7e00779c1c7f73`, scorer PQ/CLAP là `8154c9c9e7843a8145b0555259a4658efebe2473100939d5c81101a7833b3253`.

- Lưu nguyên byte ba đầu ra JSON của scorer phổ W4 R1 để truy ngược lỗi guard và radar cho từng clip. Lượt gộp ghi SHA-256 của bảng phổ, radar, PQ và kho embedding CLAP. Khi ghi báo cáo, đối chiếu các SHA này với output của đúng hai scorer và với bản đã lưu cho ref tương ứng.

- Kaggle summary R1 của W4 dùng B=2.000, seed 20261119, ghép theo 40 nguồn. Đã xác minh 1.400 điểm PQ, sáu ma trận CLAP 280 × 512 hữu hạn, ba trọng số scorer, bốn SHA file đầu vào và từng hàng CSV. Cảnh báo đăng ký kích hoạt ở số guard trượt với A0 cùng prompt. Cả ba cổng PQ, Mel-SSIM và AUROC ở dưới mức kích hoạt. Quyết định γ thuộc Thảo Anh.

- Ngày 08/12, sau khi verifier xác minh đủ SHA FLAC và PCM của 3.500 clip từ dataset gốc v1, Bảo đã cho phép cấp riêng quyền đọc cho Thảo Anh trên các bộ A0 val đã hoàn tất. Account chủ maitvng đã cấp Reader cho aajayagh. Đọc lại bằng account người nhận xác minh được manifest và một FLAC. Ba tài khoản đã lease đều còn GPU rảnh, nên triển khai bản prompt chung tùy chọn trên đúng năm shard cũ. [Quyền đọc bộ gốc](../../artifacts/v36/val/gt_reader_access.json) · [Biên nhận gửi GPU](../../artifacts/v36/val/blind_generation_jobs.json)

- Hai lượt đọc lại từ dataset private v1 xác nhận SHA FLAC và PCM cho cả 3.500 clip của mỗi bản prompt. Hai CSV do Kaggle cấp ghép đủ 3.500 ID, khớp nguồn, shard, SHA input và số frame. Sau biên nhận nội dung, chủ sở hữu đã cấp Reader cho Thảo Anh và kiểm lại bằng tài khoản người nhận trên từng dataset. [Đối chiếu hai manifest](../../artifacts/v36/val/prompt_input_pairing.json) · [Kiểm quyền đọc bản gốc](../../artifacts/v36/val/gt_reader_access.json) · [Kiểm quyền đọc bản chung](../../artifacts/v36/val/blind_reader_access.json)

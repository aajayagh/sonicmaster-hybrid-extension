# SC203 · Nhóm 8 · SonicMaster

## Bản tích hợp từ f0f2335

[Mở PDF](output/pdf/sc203-paper.pdf) · [Nguồn LNCS](main.tex) · [Số liệu bổ sung](analysis/README.md)

Nhật có thể điền trực tiếp vào hai file sau. Cả hai đã được nạp trong bản ghép, chỉ cần viết sau tiêu đề. Dùng tiếng Anh và thêm nguồn vào `references.bib`. Giữ các nhãn tham chiếu hiện tại.

| Mục | File | Phạm vi |
|---|---|---|
| 3.2 | [Learned Signal Correction](sections/nhat-method.tex) | Động cơ và phương pháp độc lập của Nhật, cách học và chọn cấu hình trước khi ghép |
| 5.1 | [Standalone Signal Correction](sections/nhat-results.tex) | Kết quả riêng theo đúng dữ liệu, tập chia và giao thức của Nhật |

Phần V1–V4 nằm ở [hybrid.tex](sections/hybrid.tex), V5 ở [v5.tex](sections/v5.tex). Phần ghép của Bảo dùng [composition.tex](sections/composition.tex), [results.tex](sections/results.tex) và [final_test.tex](sections/final_test.tex). Phụ lục A giữ bảng 19 loại và 30 dòng ablation. Phụ lục B giữ thí nghiệm Dev. Sau khi Nhật hoàn thành, cập nhật tóm tắt, mục 4 và kết luận theo kết quả độc lập. Số bảng và hình bên dưới ứng với bản hiện tại.

Trên Overleaf chọn `main.tex` và pdfLaTeX. Khi biên dịch tại thư mục này, chạy lần lượt `pdflatex main.tex`, `bibtex main`, rồi `pdflatex main.tex` hai lần. Xuất bản xem trước ở `output/pdf/sc203-paper.pdf`.

## Sáu tổ hợp V5 B trên 280 đoạn Dev

[Mục B.5](sections/v5_dev.tex) và [Bảng 12](tables/v5_dev.tex) đối chiếu V3, V4, V5 B gốc và sáu cách xử lý riêng trên cùng 280 đoạn. Ba mức EQ32 nhân hệ số chỉnh dB với 0,25, 0,50 và 1,00. EQ_M2_HALF dùng nửa mức hiệu chỉnh EQ và M2. D032 C và B dùng đệm phản chiếu, bỏ EQ/M2. Cùng với 280 kết quả V5 B gốc, [1.680 kết quả ghép](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/d7311a2dbaddecea41cc78799d1e08d305d7cd05/docs/integration/v5b_dev) nâng tổng Dev từ 47 lên 54 điều kiện, tương ứng 15.120 điểm theo đoạn.

D032 B dẫn sáu bản ghép về Mel-SSIM và Mel-KL. Cả ba khoảng tin cậy 95% so với V5 B gốc đều chứa 0 ở cả D032 B và C. D032 B có 201/280 đoạn float vượt ±1, V5 B gốc có 0. Sau khi xuất PCM24, chênh lệch Mel-SSIM giữa D032 B và V5 B gốc chỉ còn +0,000003. Bốn cấu hình dùng EQ đều kém V5 B gốc về cả ba trung bình. Sáu bản ghép này chưa được chấm PQ, FAD hay Final Test. Trên Final Test, hai hệ có D032 đều dùng V4.

Từ gốc kho mã, chạy `python -m scripts.hybrid_bridge.v5b_report --out output/v5b-dev` để dựng lại Bảng 12. Chạy `python -m pytest -q scripts/hybrid_bridge/test_v5b_report.py` để kiểm tra dữ liệu và bảng in. Hai lệnh chỉ dùng bảng điểm, không cần audio hay trọng số.

## Final Test trên 50 bài MUSDB18-HQ

[Mục 5.5](sections/final_test.tex), [Bảng 1](tables/final_test.tex), [Bảng 3](tables/final_contrasts.tex) và [Hình 5](figures/final_test.pdf) trình bày bảy hệ trên 1.700 đoạn, gồm 950 Single, 500 Double và 250 Triple. Có 11.900 kết quả Kaggle T4. [Bảng điểm gốc và biên bản kiểm tra](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/d71a9592f58d254ace9d4a65f6d4b4f7b83c05c6/docs/integration/final_test) được lưu riêng theo phiên bản. Phần Dev trên 280 đoạn và số liệu lịch sử vẫn có phạm vi riêng.

Bảng 1 đánh dấu điểm cao nhất hoặc thấp nhất theo chiều tốt của từng cột và điểm đứng thứ hai trong sáu hệ phục hồi. Đầu vào suy hao là đối chứng. FAD-CLAP được tính trên phân phối từng nhóm và toàn tập. Hình 5 lấy V5 B trừ V4, với khoảng 95% từ 10.000 lần lấy mẫu lại theo bài. Kết quả không được dùng để chọn lại trọng số.

Bảng 3 lấy điểm chưa làm tròn của V5 B gốc trừ V4 hoặc A0, kèm khoảng tin cậy 95% và số bài có điểm trung bình tốt hơn. FAD chỉ tính trên phân phối nên hai hàng FAD không có số bài thắng. V5 B dẫn FAD, V4 dẫn Mel-SSIM trong các hệ phục hồi, A0 dẫn Mel-KL và PQ. Phần phân tích giải thích vì sao PQ của V5 B so với V4 đổi chiều giữa Single và Triple.

[Phân tích bổ sung](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/7c907b0777995188bb8266604b5f0fdea2850584/docs/integration/final_test) kiểm tra chênh lệch PQ giữa hai nhóm, FAD của V5 B so với từng hệ và độ ổn định khi lần lượt bỏ một bài. V4 và V5 B đồng hạng 2,75 nếu cho bốn thứ hạng trọng số bằng nhau. Nhóm chưa quy định trước một điểm tổng hợp.

Trong kho mã nhóm, chạy `python -m scripts.hybrid_bridge.final_report --out output/final-test` và `python -m pytest -q scripts/hybrid_bridge/test_final_report.py scripts/hybrid_bridge/test_final_contrasts.py` để dựng và kiểm tra hai bảng cùng Hình 5. Phần [V5 B](sections/v5.tex) mô tả bản gốc của Thảo Anh. Giữ nguyên V5 B và hai nhánh D032 sau V4 như ba hệ riêng biệt.

## Các đợt phát triển

Bảng 11 và Hình 9 ở mục B.4 trình bày ba bộ trọng số D032 (C, A, B) chạy riêng trên V3-Blind E1-tight và V4-8 A1. Sáu tổ hợp mới bỏ EQ/M2 và dùng đệm phản chiếu bên ngoài lưới 30 giây. Hình 9 so sánh riêng với D032 cũ có EQ/M2 và lặp mẫu biên, rồi với V3/V4 gốc. Hai đợt D032 thêm 3.360 quan sát vào 9.800 quan sát trước đó, thành 13.160 quan sát trên 47 điều kiện. Đối chứng giữ nguyên cách đệm chỉ có 40 đoạn, được phân tích riêng.

Bảng 10 và Hình 8 đối chiếu năm chuỗi xử lý EQ32, EQ_BLEND, EQ100_LEVEL_DYN, EQ_M2 và WRP_EQ_M2 với từng bản V3-Blind E1-tight và V4-8 A1 trước xử lý. Mỗi tổ hợp WRP_EQ_M2 có 280 đầu ra. Thêm 560 kết quả này vào 9.240 quan sát trước đó cho 9.800 quan sát trong 35 điều kiện trên cùng 40 bài Dev. Hai bản gốc và hai hàng EQ_M2 xuất hiện ở cả Bảng 1 và Bảng 10.

Hai cặp chính của lần chạy trước là V3 trước và sau EQ_M2, V4 trước và sau EQ_M2. Mỗi cặp có đủ 280 đoạn. Mức một nửa và xử lý trực tiếp đầu vào là các đối chứng riêng. Báo cáo còn trình bày V4-7c, V4-8 Local, V4-8 Global và đối chứng A0. Hai cấu hình bổ sung V2 PA1 và V3-C dùng nhãn suy hao. Mỗi cấu hình chạy độc lập trên cùng 280 đoạn. Bảng 9 và Hình 7 dựa trên bảng ghép đủ 27 điều kiện của mỗi đoạn. Xem `sections/extension.tex` và `sections/extra_findings.tex`.

Chọn tệp chính `main.tex` và trình biên dịch pdfLaTeX. Overleaf tự gọi BibTeX. Khi biên dịch trên máy, chạy `pdflatex main.tex`, `bibtex main`, rồi `pdflatex main.tex` hai lần.

- `team.tex` lưu tên, email, MSSV theo đúng thứ tự báo cáo tuần 5. Danh sách đăng ký tháng 10 ghi một đề tài khác nên tên người hướng dẫn chưa xuất hiện trên bản in.
- Các tệp trong `sections/` chia theo phần của báo cáo. Phần V5 B trên Dev mô tả bản gốc và gọi bảng sáu tổ hợp. Phần Final Test có hai bảng riêng cho bảy hệ đã chấm.
- `measurements.tex` chứa số liệu và nhận xét tóm tắt. `tables/paired.tex` và `figures/paired.pdf` xuất từ 2.800 quan sát của đợt đầu. Bảng 9 và Hình 7 dựng từ số liệu trong `docs/integration/expanded/summary.json` bằng `scripts.hybrid_bridge.extra_figures`. Đối chiếu `docs/integration/paired.csv` và `effects.json` trong gói mã trước khi cập nhật. Không xếp hạng chéo với các tập trong `tables/archive.tex`.
- `sections/four.tex` mô tả cách chọn năm cấu hình. `sections/composition.tex` mô tả cách ghép. `sections/four_findings.tex` diễn giải kết quả. Tên tệp `four` được giữ để bảo toàn các tham chiếu. Trong kho mã, chạy `python -m scripts.hybrid_bridge.wrp_report --out output/wrp` rồi dùng `scripts.hybrid_bridge.cross_paper` với `--summary output/wrp/summary.json` để dựng `tables/four.tex` và `figures/four.pdf`. Kiểm tra lại phần diễn giải, tóm tắt và kết luận khi đổi số liệu.
- `sections/d032.tex` giải thích quy trình và hai đối chứng. Từ gốc kho mã, chạy `python -m scripts.hybrid_bridge.d032_report --out output/d032` để dựng lại `tables/d032.tex` và `figures/d032.pdf`. Xem phương pháp và điểm toàn đoạn trong `docs/integration/d032/`.
- `figures/architecture.tex` sửa trực tiếp bằng TikZ. `figures/signals.pdf` là phổ và chênh lệch phổ trước và sau EQ_M2 từ ví dụ 1027669_deg1 của replay V4-8 A1. Mẫu do AMAAI Lab phát hành trong SonicMasterDataset, trích từ [Тянется нить](https://www.jamendo.com/track/1027669), CC BY 2.0. Đây là hình phân tích tín hiệu sau xử lý.
- `references.bib` chứa nguồn tài liệu. Lớp llncs và kiểu splncs04 do Springer phát hành theo CC BY 4.0. Xem LNCS-license.md.

Điểm chính trên Final Test dùng đầu ra float sau các bước giới hạn biên độ sẵn có của mỗi hệ. Các bảng cũ có quy trình xuất riêng. Chưa có đánh giá nghe mù cho bản ghép.

## Bản đối chiếu trích dẫn

Bản ghép đã biên dịch bằng pdfLaTeX và BibTeX. Chạy lại BibTeX khi sửa danh mục tài liệu tham khảo.

Nguồn [SonicMaster Dataset](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset) phát hành năm 2025. Mã phiên bản `04cc0dd5` ở mục 4.1 chỉ lần sửa README ngày 16/09/2026. [Kỷ yếu ICML 2026](https://proceedings.mlr.press/v306/melechovsky26a.html) ghi bốn tác giả, gồm Abhinaba Roy, tại tập 306, trang 87512–87540. Mẫu BibTeX trong thẻ dữ liệu thiếu tác giả này. Tập Restoration64 của D028 được xây dựng từ Song Describer Dataset phiên bản 1.0.0. Mã MD5 của audio.zip trong worker D028A khớp với Zenodo.

Năm tài liệu kỹ thuật của nhóm giúp truy nguồn các đối chứng và số liệu cũ. Bảng 1, 3, 7 và 9–12 tính Mel-KL với tham chiếu sạch ở đối số thứ nhất, đầu ra ở đối số thứ hai (A0 trên Dev là 1,1033). Đảo thứ tự như đợt Dev cũ cho 1,1064. Tránh so sánh hai kết quả khác quy ước. Chênh lệch PQ cũ của V4 tính theo từng bài hát trong mỗi nhóm có hoặc không có hiệu ứng vang. Không gộp các phép đo thuộc những tập dữ liệu khác nhau.

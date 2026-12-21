# SC203 · Nhóm 8 · SonicMaster

Bảng 5 và Hình 6 ở mục 4.7 trình bày ba bộ trọng số D032 (C, A, B) chạy riêng trên V3-Blind E1-tight và V4-8 A1. Sáu tổ hợp mới bỏ EQ/M2 và dùng đệm phản chiếu bên ngoài lưới 30 giây. Hình 6 so sánh riêng với D032 cũ có EQ/M2 và lặp mẫu biên, rồi với V3/V4 gốc. Hai đợt D032 thêm 3.360 quan sát vào 9.800 quan sát trước đó, thành 13.160 quan sát trên 47 điều kiện. Đối chứng giữ nguyên cách đệm chỉ có 40 đoạn, được phân tích riêng.

Bảng 4 và Hình 5 đối chiếu năm chuỗi xử lý EQ32, EQ_BLEND, EQ100_LEVEL_DYN, EQ_M2 và WRP_EQ_M2 với từng bản V3-Blind E1-tight và V4-8 A1 trước xử lý. Mỗi tổ hợp WRP_EQ_M2 có 280 đầu ra. Thêm 560 kết quả này vào 9.240 quan sát trước đó cho 9.800 quan sát trong 35 điều kiện trên cùng 40 bài Dev. Hai bản gốc và hai hàng EQ_M2 xuất hiện ở cả Bảng 1 và Bảng 4.

Hai cặp chính của lần chạy trước là V3 trước và sau EQ_M2, V4 trước và sau EQ_M2. Mỗi cặp có đủ 280 đoạn. Mức một nửa và xử lý trực tiếp đầu vào là các đối chứng riêng. Báo cáo còn trình bày V4-7c, V4-8 Local, V4-8 Global và đối chứng A0. Hai cấu hình bổ sung V2 PA1 và V3-C dùng nhãn suy hao. Mỗi cấu hình chạy độc lập trên cùng 280 đoạn. Bảng 3 và Hình 4 dựa trên bảng ghép đủ 27 điều kiện của mỗi đoạn. Xem `sections/extension.tex` và `sections/extra_findings.tex`.

Chọn tệp chính `main.tex` và trình biên dịch pdfLaTeX. Overleaf tự gọi BibTeX. Khi biên dịch trên máy, chạy `pdflatex main.tex`, `bibtex main`, rồi `pdflatex main.tex` hai lần.

- `team.tex` lưu tên, email, MSSV theo đúng thứ tự báo cáo tuần 5. Danh sách đăng ký tháng 10 ghi một đề tài khác nên tên người hướng dẫn chưa xuất hiện trên bản in.
- `sections/` tách từng phần văn bản. Trong `sections/v5.tex`, Thảo Anh có thể điền phương pháp và dùng ví dụ bảng, hình trong chú thích. Đổi `\includevfivefalse` thành `\includevfivetrue` ở main để hiện phương pháp. Viết đối chứng tương ứng trong `sections/results.tex` sau khi chốt số liệu.
- `measurements.tex` chứa số liệu và nhận xét tóm tắt. `tables/paired.tex` và `figures/paired.pdf` xuất từ 2.800 quan sát của đợt đầu. Bảng 3 và Hình 4 dựng từ số liệu trong `docs/integration/expanded/summary.json` bằng `scripts.hybrid_bridge.extra_figures`. Đối chiếu `docs/integration/paired.csv` và `effects.json` trong gói mã trước khi cập nhật. Không xếp hạng chéo với các tập trong `tables/archive.tex`.
- `sections/four.tex` mô tả cách chọn và ghép riêng năm cấu hình. `sections/four_findings.tex` diễn giải kết quả. Tên tệp `four` được giữ để bảo toàn các tham chiếu. Trong kho mã, chạy `python -m scripts.hybrid_bridge.wrp_report --out output/wrp` rồi dùng `scripts.hybrid_bridge.cross_paper` với `--summary output/wrp/summary.json` để dựng `tables/four.tex` và `figures/four.pdf`. Kiểm tra lại phần diễn giải, tóm tắt và kết luận khi đổi số liệu.
- `sections/d032.tex` giải thích quy trình và hai đối chứng. Từ gốc kho mã, chạy `python -m scripts.hybrid_bridge.d032_report --out output/d032` để dựng lại `tables/d032.tex` và `figures/d032.pdf`. Xem phương pháp và điểm toàn đoạn trong `docs/integration/d032/`.
- `figures/architecture.tex` sửa trực tiếp bằng TikZ. `figures/signals.pdf` là phổ và chênh lệch phổ trước và sau EQ_M2 từ ví dụ 1027669_deg1 của replay V4-8 A1. Mẫu do AMAAI Lab phát hành trong SonicMasterDataset, trích từ [Тянется нить](https://www.jamendo.com/track/1027669), CC BY 2.0. Đây là hình phân tích tín hiệu sau xử lý.
- `references.bib` chứa nguồn tài liệu. Lớp llncs và kiểu splncs04 do Springer phát hành theo CC BY 4.0. Xem LNCS-license.md.

Bản thảo chỉ mô tả thí nghiệm phát triển. Biên bản chấm mới dùng float trước khi giới hạn đỉnh. Các bảng cũ có quy trình xuất riêng. Chưa có đánh giá nghe mù cho bản ghép.

## Bản đối chiếu trích dẫn

Danh mục gồm 15 nguồn, kể cả bản bàn giao D032, bản mô tả PA1 và bài báo về BS-RoFormer. Thư mục dự án có 32 tệp. Bản đối chiếu đã biên dịch bằng pdfLaTeX và BibTeX trên TeX Live 2026 ở máy cục bộ. Dự án Overleaf đã kiểm tra dùng TeX Live 2024 cho bản cũ. Chạy lại BibTeX khi sửa danh mục tài liệu tham khảo. Số thứ tự trích dẫn tự cập nhật theo danh sách tác giả.

Nguồn [SonicMaster Dataset](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset) phát hành năm 2025. Mã phiên bản `04cc0dd5` ở mục 4.1 chỉ lần sửa README ngày 16/09/2026. [Kỷ yếu ICML 2026](https://proceedings.mlr.press/v306/melechovsky26a.html) ghi bốn tác giả, gồm Abhinaba Roy, tại tập 306, trang 87512–87540. Mẫu BibTeX trong thẻ dữ liệu thiếu tác giả này. Tập Restoration64 của D028 được xây dựng từ Song Describer Dataset phiên bản 1.0.0. Mã MD5 của audio.zip trong worker D028A khớp với Zenodo.

Năm tài liệu kỹ thuật của nhóm giúp truy nguồn các đối chứng và số liệu cũ. Bảng 1, 3, 4 và 5 tính Mel-KL với tham chiếu sạch ở đối số thứ nhất, đầu ra ở đối số thứ hai (A0 là 1,1033). Đảo thứ tự như đợt Dev cũ cho 1,1064. Tránh so sánh hai kết quả khác quy ước. Chênh lệch PQ cũ của V4 tính theo từng bài hát trong mỗi nhóm có hoặc không có hiệu ứng vang. Để nguyên nhãn tài liệu nội bộ khi bổ sung V5. Không gộp các phép đo thuộc những tập dữ liệu khác nhau.

# SC203 · Nhóm 8 · SonicMaster

Chọn tệp chính `main.tex` và trình biên dịch pdfLaTeX. Overleaf tự gọi BibTeX. Khi biên dịch trên máy, chạy `pdflatex main.tex`, `bibtex main`, rồi `pdflatex main.tex` hai lần.

- `team.tex` lưu tên, email, MSSV theo đúng thứ tự báo cáo tuần 5. Danh sách đăng ký tháng 10 ghi một đề tài khác nên tên người hướng dẫn chưa xuất hiện trên bản in.
- `sections/` tách từng phần văn bản. Trong `sections/v5.tex`, Thảo Anh có thể điền phương pháp và dùng ví dụ bảng, hình trong chú thích. Đổi `\includevfivefalse` thành `\includevfivetrue` ở main để hiện phương pháp. Viết đối chứng tương ứng trong `sections/results.tex` sau khi chốt số liệu.
- `measurements.tex` chứa số liệu và nhận xét tóm tắt. `tables/paired.tex` và `figures/paired.pdf` xuất từ 280 cặp của lần chạy mới. Đối chiếu `docs/integration/paired.csv` và `effects.json` trong gói mã trước khi cập nhật. Không xếp hạng chéo với các tập trong `tables/archive.tex`.
- `figures/architecture.tex` sửa trực tiếp bằng TikZ. `figures/signals.pdf` là phổ từ ví dụ 1027669_deg1 của replay V4-8 A1. Mẫu do AMAAI Lab phát hành trong SonicMasterDataset, trích từ [Тянется нить](https://www.jamendo.com/track/1027669), CC BY 2.0. Đây là hình phân tích tín hiệu sau xử lý.
- `references.bib` chứa nguồn tài liệu. Lớp llncs và kiểu splncs04 do Springer phát hành theo CC BY 4.0. Xem LNCS-license.md.

Bản thảo chỉ mô tả thí nghiệm phát triển. Biên bản chấm mới dùng float trước khi giới hạn đỉnh. Các bảng cũ có quy trình xuất riêng. Chưa có đánh giá nghe mù cho bản ghép.

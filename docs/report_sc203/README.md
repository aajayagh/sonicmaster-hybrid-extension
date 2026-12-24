# SC203 · Nhóm 8 · SonicMaster

## Bản rút gọn trên nhánh sc203-report

[Mở PDF](output/pdf/sc203-paper.pdf) · [Nguồn LNCS](main.tex) · [Số liệu bổ sung](analysis/README.md)

Nhật có thể điền trực tiếp vào hai file sau. Cả hai đã được nạp trong bản ghép, chỉ cần viết sau tiêu đề. Dùng tiếng Anh và thêm nguồn vào `references.bib`. Giữ các nhãn tham chiếu hiện tại.

| Mục | File | Phạm vi |
|---|---|---|
| 3.2 | [Learned Signal Correction](sections/nhat-method.tex) | Động cơ và phương pháp độc lập của Nhật, cách học và chọn cấu hình trước khi ghép |
| 5.1 | [Standalone Signal Correction](sections/nhat-results.tex) | Kết quả riêng theo đúng dữ liệu, tập chia và giao thức của Nhật |

Phần V1–V4 nằm ở [hybrid.tex](sections/hybrid.tex), V5 ở [v5.tex](sections/v5.tex). Phần ghép dùng [composition.tex](sections/composition.tex) và [results.tex](sections/results.tex). Sau khi Nhật hoàn thành, cập nhật tóm tắt, mục 4 và kết luận theo kết quả độc lập.

## Bố cục và dữ liệu

| Bảng | Nguồn | Phạm vi |
|---|---|---|
| 1 | [Final](tables/final_test.tex) | Hai đối chứng và sáu hệ phục hồi trên 1.700 mẫu. VAE được bổ sung sau lượt chấm chính. |
| 2 | [Reverb](tables/reverb.tex) | Chênh lệch PQ trong hai nhóm có vang và không vang, lấy mẫu lại theo bài |
| 3 | [Sai số theo thuộc tính](tables/attributes.tex) | Đặt tại mục 5.4 Degradation Count and Reverberation. So sánh đầu vào, VAE, SonicMaster, V4 và V5 trên 19 loại suy hao. |
| 4 | [Ablation](tables/ablation.tex) | 15 biến thể và hai bản gốc, chọn từ [30 dòng dữ liệu](analysis/table4.csv) |
| 5 | [Dev](tables/dev-summary.tex) | 18 cấu hình trên 280 mẫu từ 40 bài, bao gồm cả sáu phép xử lý sau V5 B |

Bảng 1 dùng KL(sạch ‖ đầu ra). Bảy hàng gốc chấm trên float32, hàng VAE chấm sau khi xuất PCM16. Bảng 4 dùng PCM và KL(đầu ra ‖ sạch). Không so sánh trực tiếp hai cột KL này. [Ghi chú phân tích](analysis/README.md) giải thích cách tái lập. Xem thêm [dữ liệu Final](../integration/final_test/README.md), [D032](../integration/d032/README.md) và [V5 B trên Dev](../integration/v5b_dev/README.md).

Bản dài được lưu tại [commit 074323e](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/074323ef9901f01a4095174c2fa5f0c4dd777015/docs/report_sc203). Repo vẫn giữ bảng chi tiết và các file LaTeX cũ để đối chiếu kết quả. Chỉ các file được nạp từ `main.tex` mới xuất hiện trong PDF hiện tại. Nội dung mục 5, gồm so sánh Final và phân tích độ vang, nằm trong `sections/results.tex`.

## Biên dịch

Trên Overleaf chọn `main.tex` và pdfLaTeX. Khi biên dịch tại thư mục này, chạy `pdflatex main.tex`, `bibtex main` rồi `pdflatex main.tex` hai lần. PDF xem trước trên GitHub ở `output/pdf/sc203-paper.pdf`.

Lớp llncs và kiểu splncs04 do Springer phát hành theo CC BY 4.0. Xem [giấy phép](LNCS-license.md).

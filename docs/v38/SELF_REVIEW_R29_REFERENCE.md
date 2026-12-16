# R29 · Kiểm độc lập mốc FAD của tín hiệu đầu vào

**Chấp nhận sửa bước ghép trước phiên tổng hợp.** Giữ nguyên [đăng ký](../../artifacts/10_extension/v5/post_c3b/r29/protocol.json), chương trình trên Kaggle và phép chọn. [Biên nhận bổ sung](../../artifacts/10_extension/v5/post_c3b/r29/x_reference.json) lưu mã chương trình cũ, mã mới, hai mã băm của bảng và SHA của phiên dựng đã cấp.

## Có chọn mốc sau khi biết kết quả không?

Khi phát hiện lỗi, phiên dựng vẫn chạy. Chưa có gói số, phiên tổng hợp hoặc kết quả gộp R29. Mốc X được đăng ký từ trước. [Bảng R26](../../artifacts/10_extension/v5/post_c3b/r26/result.json) chỉ chứa PQ, SSIM, KL×1000 cho X. [Bảng R25](../../artifacts/10_extension/v5/post_c3b/r25/result.json) đã có thêm FAD gộp và đã được khóa cùng [biên nhận](../../artifacts/10_extension/v5/post_c3b/r25/receipt.json) trong R29. Hai bảng trùng tuyệt đối ba giá trị chung. Không đọc điểm riêng của các hệ mới.

## Có thể suy ra FAD từ ba điểm khác không?

Không. [Phép ghép](../../scripts/v38/x_reference29.py) kiểm nguyên bảng 190 hệ theo mã băm đã khóa, nguồn R25, biên nhận và trọng số, sau đó tạo bản sao có thêm duy nhất giá trị FAD của X từ R25. Bỏ trường này phải khôi phục SHA bảng gốc. Dữ liệu gửi đi vẫn có mốc lịch sử ban đầu kèm SHA riêng của tệp đã ghép. [Chương trình tổng hợp](../../scripts/v38/summary29.py) vẫn tính lại FAD từ embedding gộp cho từng lượt và kiểm sai số với mốc. Bản kiểm sau phiên dùng cùng biên nhận. Không dùng điểm mốc thay cho phép đo.

## Có thể vô tình bỏ kiểm hoặc đổi đối chứng không?

[Kiểm thử](../../scripts/v38/test_x_reference29.py) bác sai SHA, sai trọng số, thay đổi dù nhỏ ở một trường chung, giá trị không hữu hạn, thêm trường hay ghi đè giá trị cũ. Đã đối chiếu đủ bốn chỉ số tại A0, M0, X, b100k5 và h100k5 về sự có mặt. Còn phải đối chiếu giá trị thật sau tổng hợp. R31 dùng cùng bước ghép có kiểm tra. Không đổi dữ liệu đã lưu, tiêu chí thất bại, ngân sách hay việc ưu tiên R23.

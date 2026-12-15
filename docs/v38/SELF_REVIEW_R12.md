# R12 · Phản biện riêng sau lượt sửa cuối

**Giữ R12 ở trạng thái chưa kết luận vì lỗi kỹ thuật.** Kiểm trực tiếp [bảy biên nhận](../../artifacts/10_extension/v5/post_c3b/r12/parity.json) so với [đăng ký](../../artifacts/10_extension/v5/post_c3b/r12/protocol.json) và [phạm vi sửa](../../artifacts/10_extension/v5/post_c3b/r12/repair.json). Không dùng kết quả chất lượng để chọn phương án khắc phục.

## Phép kiểm nào trượt?

Đủ 560 ID từ 80 nguồn ở cả bốn đầu ra. Sai số cực đại của phép đồng nhất trong tám ca mẫu mỗi nhánh là 9,537 × 10⁻⁷, trong giới hạn 10⁻⁵. Phép kiểm chuẩn thay đổi trong từng đầu ra cũng đạt. Rủi ro nằm ở chuẩn đích khi so chéo giữa các máy. Bảy ID thuộc sáu nguồn ở mỗi nhánh oriented và uniform vượt 10⁻⁶ so với chuẩn joint đã khóa. Không được đổi chuẩn vì một cặp khác tự khớp.

Đã đối chiếu lại từng khóa, giá trị và SHA trong ba tệp technical.json. Tại cả 14 vị trí, mỗi lượt cho đúng sai lệch ban đầu. Sai lệch tương đối lớn nhất là 0,09888661. Cả ba tệp có SHA-256 a1a7f9c59d9bc023a5418ce3fc64741a156b77fe743c9ef5f951fd0854fbbf84. Chưa cô lập được nguyên nhân. Đại lượng này có mẫu số rất nhỏ ở một số đoạn và không quy đổi được sang thay đổi PQ hoặc SSIM. Không áp dụng ngoại lệ cho sai số nhỏ hơn biên khoa học.

## Có thể cứu phép so bằng cách bỏ vài dòng hay chỉ báo hai nhánh đạt?

Không. Đối chứng cần so cùng mức thay đổi ở tất cả hàng đã định trước. Loại sáu nguồn hoặc thu hẹp họ đối chứng đều thay đổi phép so. Đã giữ nguyên 2.240 đầu ra gốc qua biên nhận, trong đó 2.226 hàng hợp lệ. Cả ba lần sửa chỉ dựng lại phần đã định, không chấm hàng nào, không thay đầu ra gốc. Đã kiểm không có yêu cầu tải embedding lên, quyền tạm, lệnh FAD hoặc bộ gộp. Phải gọi đúng là không có kết quả so cặp. Không gọi bốn ứng viên là thua.

## Hệ quả đối với bài

Sáu vòng trước có 104 biến thể đã phân tích. R12 là vòng thứ bảy đã khởi động, đăng ký thêm 20 biến thể. Đã dựng và chấm riêng bốn đầu ra nền trên Val, chưa thực hiện 16 luật theo ngưỡng, chưa có CI mới và chưa xét chọn. Công bố cả phần đã thử dở để tránh đánh giá thấp mức độ khám phá. Không đưa R12 vào nhóm so sánh chính hoặc tái dùng dữ liệu cho R3.

## Quyết định

Đóng quy trình sửa và họ mặt nạ thủ công này. Dùng R11 làm tập đối chứng có kết quả hợp lệ gần nhất. Chuyển hướng sang [học phần dư](../../learn/v38_16_crossfit_filter.md) có đối chứng riêng về thời gian và thông tin đầu vào, tách huấn luyện và đánh giá theo nguồn. Chỉ cho phép đo sau đăng ký mới.

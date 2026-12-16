# Xếp hạng khi chia lô đối chứng

**Mục đích của [screen17](../../artifacts/10_extension/v5/post_c3b/screen17/protocol.json) là kiểm việc gắn từng quyết định với đúng đoạn nhạc.** Chưa có số đo chất lượng hoặc đề cử. Đây là lượt rà thiết kế riêng của tác vụ chính.

## Sai ở đâu nếu chia một tập mới thành nhiều phần?

R1_matched_k0 và R1_matched_k5 giữ một số đoạn bằng số lần utility nhỏ hơn 0,5 trong toàn bộ tập. Khi mức rủi ro bằng nhau, [hàm sắp xếp](../../scripts/v38/frozen_routes.py) dùng mã đã cố định để phá hòa. Nếu tính riêng từng lô thì số lần giữ cộng lại có thể vẫn đúng dù mọi đoạn đều nhận nhầm quyết định. Sự cố này có thể xảy ra ngay cả khi bảng kết quả cuối có đủ mã và đúng thứ tự. [screen14](SELF_REVIEW_SCREEN14.md) kiểm ghép hai nhánh với các quyết định cũ do hàm bên ngoài truyền vào. Nó chưa kiểm tình huống này.

## Có thể phát hiện bằng phép thử nào?

[Dữ liệu dựng](../../scripts/v38/screen17_worker.py) có 12, 80 hoặc 114 nguồn, bảy dòng mỗi nguồn. Toàn bộ điểm R1 bằng nhau. Utility ở nửa đầu từ 0,5 trở lên, ở nửa sau dưới 0,5. Xếp hạng đúng phải giữ nửa đầu. Cách sai cố ý giữ nửa sau. So từng mã của cả hai luật với nghiệm đó và kiểm mọi luật cục bộ trên hai phần. R29 còn có hai luật theo dấu điều biến. Mô tả reverse28 bằng đổi thứ tự hai đầu ra tương đương đảo mặt nạ khi thứ tự đầu ra giữ nguyên. Kiểm cả khi thay đổi điều biến bằng không.

[Bộ ghép](../../scripts/v38/fresh_panel.py) xử lý toàn bộ bảng đặc trưng theo mã, sau đó mới cho phép tách các bảng số. Không cung cấp đối số nhận mặt nạ, điểm hoặc nhãn. Kiểm đầu vào đổi thứ tự có biên nhận mới, cột kết quả đảo độc lập, sai mã băm và các ca thiếu trường. Quyết định của R23 chỉ xét 189 hệ, trong đó X làm mẫu số riêng. R29 có 193 hệ và X cũng là đối chứng. Không gộp hai danh sách.

## Giới hạn

Có thể kiểm đường đi của mã với mô hình dựng nhưng chưa thể kiểm tính hợp lệ của một đặc trưng trên âm thanh thật. Cần lấy mã băm từ biên nhận độc lập, khóa mã phá hòa và toàn bộ danh sách trước khi áp dụng. Phép thử không phát hiện mọi lỗi trong các hàm dùng chung. Không ngoại suy tần suất của ví dụ cực đoan sang Val. Không có bằng chứng cho thấy các phiên Val trước đã chia sai. Không mở nguồn xác nhận, không sinh suy hao và không dùng kết quả để chọn ứng viên.

[Điều phối](../../scripts/v38/screen17_dispatch.py) dùng một CPU riêng tư, tối đa một giờ, không Internet, không gắn dữ liệu, không quyền tạm. [Kiểm sau khi thu](../../scripts/v38/screen17_audit.py) yêu cầu đủ sáu trường hợp và bác 14 lỗi ở mỗi trường hợp. Ưu tiên R23 và R29 đã được cấp.

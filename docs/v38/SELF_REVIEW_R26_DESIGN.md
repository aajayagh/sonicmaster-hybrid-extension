# R26 · Phản biện trước khi huấn luyện mạng phục hồi từ dạng sóng

**Chỉ blend26 có thể được xét.** [Đăng ký](../../artifacts/10_extension/v5/post_c3b/r26/protocol.json) · [Tiền lệ](../../learn/v38_34_waveform_comparator.md) · [Mạng](../../scripts/v38/method26.py) · [Tập học](../../scripts/v38/train26.py) · [Kết xuất và chấm](../../scripts/v38/render26.py) · [Phân tích](../../scripts/v38/summary26.py).

## Phép thử này phân biệt điều gì?

Hệ direct26 dự báo phần dư trên hai kênh từ X. Nó không dùng đầu ra của Hybrid, teacher, nhãn suy hao, điểm PQ hoặc trọng số ngoài SonicMaster. Đây là một đối chứng học khác họ. Với đầu ra của direct26, blend26 phối đều với teacher sau khi cân mức. linear26 dùng cùng phép phối và cân mức với X. Tách hai đối chứng này giúp kiểm tra lợi ích có đến từ dự báo học được hay từ phép phối. Cả hai hệ phối đều dùng teacher có prompt theo suy hao. Không gọi toàn bộ chuỗi là không nhãn.

So riêng ba đầu ra với 179 hệ cũ và X, đồng thời báo so với các mức cố định M1. Quyết định chỉ xét blend26 với đủ 182 đối chứng, gồm direct26 và linear26. Cần đồng thời đạt các cổng và có lợi thế ở cùng PQ với cận dương. Không đề cử các đối chứng. Giữ thứ tự ưu tiên P rồi hướng có điều kiện R23 trước khi xem xét đề cử từ R26. Nếu bị từ chối cấp phiên thì bảo toàn ý định. Tuyệt đối không chuyển hai yêu cầu P sang chủ khác.

## Câu hỏi của phản biện

1. **Có thực sự độc lập?** Kiến trúc học từ đầu và không đọc S trong tập học. Mạng gọn có 57.568 tham số. Tránh suy luận về toàn bộ họ Wave-U-Net hoặc Demucs từ triển khai này. Mọi hệ vẫn dùng cùng tập huấn luyện, lập đoạn, quy trình chấm và cùng Val đã xem.
2. **Mức nào được kiểm soát?** Hai phép phối dùng cùng quy tắc RMS stereo. Cân mức có thể che chênh lệch được học. Giữ cả mức đầu ra trực tiếp, không tối ưu hệ số sau khi xem Val. Lưu số liệu thời gian theo ba đầu ra cùng lúc. Chi phí sinh teacher không nằm trong thời gian mạng.
3. **Có bị lệch mẫu?** Việc đặt đoạn dựa trên bản sạch trong bộ train cũ, có thể thiên về đoạn lớn tiếng. Kho hiện có một đoạn 5 giây cho mỗi nguồn và bảy phiên bản. Mạng dùng toàn đoạn lúc suy luận, nên biên và tỷ lệ chuẩn hóa có thể khác. Kiểm mức đầu ra ban đầu bằng chính X trước khi học, nạp lại đúng từng hệ số và đối chiếu đổi kênh trên tám trường hợp đã khóa. Không căn thời gian bằng đích sạch trong suy luận. Không chọn thời điểm dừng bằng Val.
4. **Có rò rỉ thông tin?** SHA từng cặp và từng đích sạch được khóa. Xác nhận tập học 420 nguồn tách khỏi 80 nguồn Val. Dùng các chỉ số cũ và nhãn cho gộp sau khi xuất đủ. Không dùng thời gian chạy hay sai lệch kỹ thuật để bù cho một tiêu chí trượt.
5. **Xử lý nhiều phép thử?** Biên được tối ưu lại ở mỗi lượt trong 10.000 lượt, seed 42, giữ lượt thiếu trong cận bảo thủ. Không diễn giải cận phát triển thành độ phủ đồng thời qua cả quá trình tìm kiếm. Nếu qua vẫn phải có phản biện riêng, xác nhận duy nhất trên tập mới, kiểm ngoài miền và bản dài. Chưa có bằng chứng cho việc nghe hay triển khai thực tế.

## Quyền và tài nguyên

Đã kiểm kho crop của chủ gốc vẫn riêng tư, không có cộng tác viên. Hồ sơ huấn luyện đã bị từ chối 403 trước khi mở lại. [Quyền tạm](../../scripts/v38/share26.py) chỉ đủ cho một lượt train, phải thu hồi và xác minh từ hai phía ngay khi xong. [Điều phối](../../scripts/v38/round26.py) phải kiểm Git và API, ghi LEASE một lần cho từng vai trò. Một GPU tối đa sáu giờ, hai CPU tổng tối đa mười giờ. [Gói phân tích](../../scripts/v38/stage26.py) chỉ có số không chứa tên bản và embedding, riêng tư cùng chủ với bảng cũ của R25. Không phát hành nhạc, log hay trọng số.

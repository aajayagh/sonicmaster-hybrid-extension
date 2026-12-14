# Nghe mù · hướng dẫn điều phối

**Đã chuẩn bị một gói nghe mù nội bộ từ Val 560.** [Biên nhận Kaggle](../../artifacts/10_extension/v5/post_c3b/r05/listening-job0/receipt.json) xác nhận 40 câu từ 40 nguồn, mỗi nhóm reverb, EQ, dynamics và đa suy hao có 10 câu. Theo dấu chênh lệch SSIM giữa ứng viên và A0, có 12 câu chọn từ nhóm thắng, 6 câu từ nhóm thua và 22 câu lấy ngẫu nhiên. Các nhãn này chỉ phục vụ chọn mẫu, không phải đánh giá của người nghe.

Đầu ra riêng tư nằm trong `maitvng/sc203-v37-listening-job0-r1`. Thư mục `listening/SC203P01/` chứa `index.html` và 240 tệp WAV. Đã đối chiếu mỗi mã câu có đúng R, A, B, C, D, E, không trùng tên. Sai lệch lớn nhất so với mục tiêu âm lượng riêng của mỗi câu dưới 0,000001 LU. Khóa đối chiếu nằm ngoài thư mục giao diện. Chưa phát gói và chưa nhận phiếu. Khi được phép phân phối, chỉ giao thư mục của đúng mã nghe. Không tải hoặc chia sẻ toàn bộ đầu ra notebook.

## Quy trình cho các mã nghe bổ sung

Hiện có [trình đóng gói](../../scripts/v37/listening.py), [giao diện](../../scripts/v37/listener.html) và [phiếu trống](ballot.csv). Chỉ tạo gói âm thanh sau khi chốt cấu hình và quyền sử dụng từng nguồn. Giữ nội bộ, không đưa audio, khóa hay phiếu cá nhân vào Git. Không lấy mẫu mới từ tập khóa.

1. Trên Kaggle riêng tư, tạo bản sao từ nguồn độc lập đã chấm. Nếu chỉ có Val thì dán nhãn phát triển. Mỗi đoạn 1.320.960 mẫu stereo ở 44,1 kHz. Lấy tối đa 40 đoạn từ nguồn khác nhau. Mỗi nhóm reverb, EQ, dynamics và đa suy hao có tối đa ba ca thắng, ba ca thua theo dấu ΔSSIM và bốn ca ngẫu nhiên. Bù nhóm thiếu bằng lấy ngẫu nhiên cùng nhóm. Seed 42. Không chọn theo PQ.
2. Với mỗi đoạn, chuẩn bị Input, A0, Base-CTF, ứng viên và clean ẩn. Đo LUFS tích hợp, khớp về −16 LUFS hoặc hạ đồng loạt để giữ peak mẫu dưới −1 dBFS. Không nén. Kiểm lại sai số dưới 0,1 LU. Ghi gain, nguồn, thứ tự, các mức đo vào khóa riêng.
3. Người giữ khóa đóng gói riêng từng người với mã không định danh. Chép listener.html cạnh script trên worker. Manifest cần cohort, frozen_candidate và rows, mỗi dòng có id, source_id, tags, ssim_delta, paths và sha256 theo năm arm. Chạy listening.py với manifest và mã người nghe. Thứ tự câu, thứ tự A–E và tên file được tráo mỗi gói. Người coi buổi nghe và người nghe không nhận khóa. Chỉ mở index.html cục bộ khi có phép của nhóm.
4. Người nghe so R với A–E, ghi điểm chất lượng và độ sát R từ 1 đến 7, thêm nhận xét. Không bắt buộc điền điểm đoán cho câu bỏ trống. Chỉ phân tích phiếu thật sau khi kiểm ẩn danh, số thiếu và tiêu chí tham chiếu ẩn. Báo MOS, CI95 theo người và nguồn, đối chiếu theo cặp và hiệu chỉnh Holm.

## Phiếu cục bộ

Gói hiện tại dùng Val 560, là dữ liệu phát triển. Mỗi mã nghe có thứ tự riêng. R là bản tham chiếu hiện, chỉ A–E được chấm. Sau mỗi thay đổi, trang lưu tạm trên thiết bị khi trình duyệt cho phép. Xuất CSV ở cuối buổi, có thể lưu thêm JSON. Các ô bỏ qua để trống. Tệp CSV theo đúng [mẫu phiếu](ballot.csv) với 5 dòng mỗi câu, tách nhận xét âm cao, méo tiếng, tiếng nền và chuyển đoạn. Mọi nhận xét đều tùy chọn. Không nhập tên thật hay địa chỉ liên hệ. Trước khi gửi cho người nghe cần có sự đồng ý của Bảo và không gửi khóa đối chiếu cùng gói.

# WRP_EQ_M2 sau V3-Blind E1-tight và V4-8 A1

Mỗi phiên bản dùng 280 đoạn Dev từ 40 bài, bảy đoạn mỗi bài. Mỗi đoạn có 1.320.960 khung stereo ở 44,1 kHz. Chỉ dùng tham chiếu sạch sau suy luận. [Bảng xếp hạng](selection.csv) rút từ D028A–D trên Restoration64 dùng để chọn cấu hình. Các tệp còn lại chỉ ghi kết quả SonicMaster Dev.

## Tín hiệu

Bắt đầu từ bản V3 hoặc V4 riêng đã đối chiếu mã PCM với [đợt trước](../four/paired.csv). Đầu ra A0 lưu sẵn chỉ tham gia tạo hai bản này. Chạy lại flow của SonicMaster cho từng cửa sổ bằng 10 bước Euler, guidance 1, seed 0 và câu lệnh “Master this track for me, please.” Dùng hai [adapter đã khóa phiên bản](https://github.com/aajayagh/sonicmaster-hybrid-extension/tree/28f7b1dd93b426d57a91625b97adf9aef08e6e09/hyb_Dbranch_handoff/weights). Lấy hiệu giữa tín hiệu giải mã từ mỗi adapter và đầu ra của bộ giải mã KVAE gốc theo [D028A](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/28f7b1dd93b426d57a91625b97adf9aef08e6e09/hyb_Dbranch_handoff/workers/D028A_worker.py#L2450-L2474).

D028A dùng 10 giây. Áp dụng [cách chia cửa sổ D014A](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/28f7b1dd93b426d57a91625b97adf9aef08e6e09/hyb_Dbranch_handoff/notebooks/training_and_prior/SonicMaster_D014A_WRP_Full90s.ipynb) cho toàn đoạn Dev. Thêm 2.040 khung 0 bên phải để được 14 cửa sổ 4 giây, bước 2 giây. Ghép các phần hiệu chỉnh bằng chuyển tiếp cosine rồi cắt bỏ phần đệm trước khi chia dải.

- Với R3_WAVE, chia phần hiệu chỉnh tại 250 và 4.000 Hz, nhân ba dải lần lượt với 1,3991335751, 0,9329967085 và 0,0739767123 rồi cộng lại thành r_f.
- Với KVAE_ONLY_ADAPTER, nhân phần hiệu chỉnh với 1,25 để được r_k.
- Theo [công thức tích hợp](https://github.com/aajayagh/sonicmaster-hybrid-extension/blob/28f7b1dd93b426d57a91625b97adf9aef08e6e09/hyb_Dbranch_handoff/workers/D028A_worker.py#L2669-L2681), cộng 0,50 × r_f và 0,25 × r_k vào bản gốc cùng phiên bản. Trên toàn đoạn, giảm các hệ số EQ xuống 75% trước tổng hợp, lấy trung bình hai đầu ra EQ rồi áp dụng bảy điều khiển M2 ở 75%.

Dùng [SonicMaster](https://huggingface.co/amaai-lab/SonicMaster/tree/93c7fa73c4dd446c9e656af34524b5f6a416afda), [FLAN-T5](https://huggingface.co/google/flan-t5-large/tree/0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a), [Oobleck](https://huggingface.co/stabilityai/stable-audio-open-1.0/tree/f21265c1e2710b3bd2386596943f0007f55f802e/vae) và [KVAE](https://huggingface.co/kandinskylab/KVAE-Audio-Stereo/tree/a2de4a60e777e88896d6bab2069ad53b584e0abe/diffusers) với PyTorch 2.11, MPS, float32, mỗi lô hai cửa sổ cùng đoạn. Dùng PyTorch 2.6 trên CPU để tạo bản gốc, chạy EQ và M2 rồi chấm điểm. Chưa so sánh với CUDA.

## Tái lập bảng kết quả

Theo [hướng dẫn ở thư mục gốc](../../../SC203.md), chạy wrp_report để ghép [560 dòng mới](scores.csv) sau 9.240 dòng cũ, đối chiếu mã băm, tính lại [35 trung bình theo điều kiện](means.csv) và [10 phép so sánh](comparisons.csv). Lấy chênh lệch trên từng đoạn trước khi làm tròn, tính trung bình theo bài rồi lấy mẫu lại 40 bài có hoàn lại 10.000 lần, seed 203. Dùng phân vị 2,5% và 97,5%, chưa hiệu chỉnh cho nhiều phép so sánh.

[Đối chiếu bổ sung](contrasts.csv) lấy WRP_EQ_M2 trừ từng mốc cùng phiên bản, gồm bản gốc và bốn cấu hình trước đó. Mỗi mốc có ba chỉ số. Bài kiểm thử test_wrp_report tính lại cả 30 dòng, các khoảng 95%, độ nhạy khi bỏ một bài và số đoạn chuyển trạng thái vượt toàn thang.

[Nhật ký kiểm tra](checks.csv) liên kết từng đầu ra bằng mã PCM. Tổng cộng có 7.840 cửa sổ. Cả 560 đầu ra dựng lại từ phần hiệu chỉnh đã lưu đều khớp từng mẫu. Sáu trường hợp có giá trị ở cột repeat_max_error được chạy lại toàn bộ mô hình. Các ô trống ở cột này chỉ các trường hợp không chạy lại toàn bộ. Sáu số đo cho mỗi đầu ra được chấm lại trên WAV float trước khi giới hạn đỉnh, sai khác lớn nhất bằng 0. Kho mã cho phép tái lập thống kê từ bảng số đo. Âm thanh Dev, phần hiệu chỉnh và trọng số nền không đi kèm.

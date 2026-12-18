# Quyết định của SC203 sau C3b

Bảo làm tiếp phần của Thảo Anh cùng Nhật. A0 là SonicMaster đóng băng. Hybrid-V5 dùng radar từ input X và A0 đã căn S để phối hợp biên độ, pha và residual với nhánh lọc STFT P. M0 dùng learned và ghi đè γ=1 khi suy luận. Cần kiểm tra liệu lượng tử hóa và đường bao phổ giải thích phần mất lợi ích từ A0 hay không.

Val 80 nguồn × 7 là tập phát triển. Chỉ đo trên Kaggle. Không dùng PQ trong loss, không cấp nhãn cho mô hình. Không bỏ ngoại lai khỏi điểm chính. Kiểm lại biên PQ, 15 guard, KL, SSIM, rồi xác nhận độc lập. Official Test và Locked Confirm đóng. Bảo duyệt dùng SHA của bản phát hành cho learned và radar ngày 14/12.

[Plan](../docs/methods/v5/PLAN_HYBRID_V5_POST_C3B.md) · [C3b](../docs/methods/v5/PLAN_HYBRID_V5_FINAL.md) · [Bản phát hành](../artifacts/10_extension/v5/clean_retrain/public_release.json)

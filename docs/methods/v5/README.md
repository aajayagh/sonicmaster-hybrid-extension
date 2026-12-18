# V5 · Phân biệt các lần đánh giá

| Cấu hình | Tập và bằng chứng |
|---|---|
| V5-BlindRoute v3 | [Confirm 1.960](../../../artifacts/10_extension/v5/confirm_1960/summary.json) · [Guard gốc](../../../artifacts/10_extension/v5/confirm_1960/guard_audit.json) |
| B0 | Clean retrain, `c4_v3_learned`, epoch 20, γ = 1 khi suy luận. Val 560 đạt 13/15 guard. |
| B0 → EnvA0 κ = 0,5 → BP1 | Val 560 đạt 15/15 guard. Điểm Clip nhạy với mẫu 1458848_deg7. Xem [nhật ký](../../../SONICMASTER_DIARY.md) ngày 16/12/2026. |

Không dùng kết quả Confirm của bản đầu để kết luận cho hai bản sau. Trên máy nhóm, xem `artifacts/10_extension/v5_3/bp1/summary.json` và `artifacts/10_extension/v5_3/envbp/summary.json` để đối chiếu Val.

## Đọc tiếp

- [Báo cáo](Report-v5.md) và [tổng quan kỹ thuật](HYBRID_V5_REPORT.md)
- [Tái lập checkpoint](../../V5_C3_REPRODUCE.md) và [kế hoạch sau C3b](PLAN_HYBRID_V5_POST_C3B.md)
- [Huấn luyện Radar](../../../scripts/extension/v5_kaggle_train_stage1_u.py), [mạng phục hồi](../../../scripts/extension/v5_kaggle_train_blind_route.py) và [chấm Confirm](../../../scripts/extension/v5_confirm_score.py)

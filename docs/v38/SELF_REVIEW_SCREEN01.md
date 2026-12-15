# Phản biện kiểm nguồn screen01

**Đạt mục tiêu kỹ thuật đã khóa nhưng không đủ để loại trừ trùng bản ghi.** Phản biện lại sau thu, tách khỏi quyết định R12. Giao thức tại 7934d6a, sớm hơn thời điểm gửi 2026-12-15T15:40:21+07:00. Kiểm 27 hàng, 80 nguồn truy vấn mỗi phép, đúng 500 ID tra cứu và 499 mã khác trên mỗi truy vấn. Toàn bộ là crop của phần phát triển. Không có bản ngoài.

[Giao thức](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen01/protocol.json) · [Bảng](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen01/summary.csv) · [Kết quả](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen01/result.json) · [Biên nhận](../..//Users/bao/.codex/worktrees/v5-plan/sonicmaster-hybrid-extension/artifacts/10_extension/v5/post_c3b/screen01/receipt.json)

| Biến đổi | Tâm 78 | Lưới 78 | Hợp thêm 40 | Δ tỷ lệ lưới so tâm [KTC 95%] |
|---|---:|---:|---:|---:|
| Bản gốc | 80 | 80 | 80 | 0,0000 [0,0000 … 0,0000] |
| Dời thời gian | 44 | 80 | 80 | 0,4500 [0,3375 … 0,5625] |
| Đổi kênh và mức | 44 | 80 | 80 | 0,4500 [0,3375 … 0,5625] |
| Mã hóa Vorbis | 26 | 80 | 80 | 0,6750 [0,5750 … 0,7750] |
| Tốc độ thấp đúng lưới | 0 | 80 | 80 | 1,0000 [1,0000 … 1,0000] |
| Tốc độ cao đúng lưới | 0 | 80 | 80 | 1,0000 [1,0000 … 1,0000] |
| Tốc độ ngoài lưới | 0 | 3 | 52 | 0,0375 [0,0000 … 0,0875] |
| Trùng ba giây giữa | 0 | 0 | 80 | 0,0000 [0,0000 … 0,0000] |
| Im lặng | 0 | 0 | 0 | 0,0000 [0,0000 … 0,0000] |

- Sáu biến đổi bắt buộc đều có đủ 80 trúng và 0 lần khớp khác mã với grid78. Mỗi hàng có cận nhị thức một phía dưới 0,9632 và cận trên 0,0368 tương ứng, theo giả thiết nguồn độc lập. Khoảng ghép theo nguồn không cung cấp bằng chứng độ chắc chắn tuyệt đối khi mọi nguồn cho cùng kết quả. Không xem 480 phép trên 80 nguồn là 480 mẫu độc lập.
- Hai biến đổi tốc độ bắt buộc được khớp chính xác bởi lưới nghịch đảo. Đây là ca thuận lợi. Khi hệ số tốc độ nằm giữa các nút, tỷ lệ thực là 3/80. Khi chỉ giữ ba giây giữa, không trúng nguồn nào. Phép hợp cửa sổ ngắn khôi phục 80/80 ở đoạn giữa nhưng chỉ 52/80 ở tốc độ ngoài lưới. Đây là chẩn đoán, không đề bạt phương án sau khi xem điểm.
- Không thấy cờ khớp khác ID trong các phép thử. Không suy ra tỷ lệ dương giả bằng không, nhất là khi tra nhiều cửa sổ hơn hoặc có bản phối khác. Các ca khác mã là cảnh báo cần rà soát. Không gây ảnh hưởng kết quả phục hồi, không loại bản nhạc.
- Bước kế tiếp hợp lý là kiểm một lưới dày hơn, nhiều vị trí mẫu, đoạn trùng không nằm giữa, tốc độ ngoài các nút mới và tổ hợp biến đổi. Khóa trước và dùng truy vấn phát triển khác. Chưa chạm R3. Không tuyên bố tách theo nghệ sĩ hay theo toàn bộ bản gốc.

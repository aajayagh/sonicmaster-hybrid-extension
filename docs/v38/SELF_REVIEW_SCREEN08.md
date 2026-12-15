# Kiểm riêng R21 trên các mảng dựng

**Đạt trong phạm vi kỹ thuật đã khóa.** [Đăng ký trước](SELF_REVIEW_SCREEN08_DESIGN.md) ở 71f080f. [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen08/receipt.json) và [kết quả](../../artifacts/10_extension/v5/post_c3b/screen08/result.json) SHA-256 b399b8d3f75226bda0f22bd70f2e19d8f0bc7d0373cb96362dd526b16084ba6e. Worker riêng trên CPU trong 28,722 giây, không gắn kho, không Internet, không cấp quyền tạm.

Hai lô 12 và 40 nguồn có 184 hệ, 45 đầu ra trực tiếp và 139 luật ghép. Không mất hoặc đổi hàng. Bác bỏ đủ 14 trường hợp sai trong từng lô. Độ lệch lớn nhất giữa công thức FAD nén và triển khai trải hàng là 1,954 × 10⁻¹⁴, dưới 10⁻⁷. Chỉ đo chênh công thức cho cặp đã chỉ định.

## Có đúng nghiệm không?

Trong trường hợp có công thức giải tích, sai lệch L1 tương đối với nghiệm là 1,98935 × 10⁻⁷ sau tám bước. Bộ giải ngừng đúng quy định khi ví dụ gần tách rời không đạt dung sai trong 1.024 bước. Đây là ca từ chối có chủ đích. Nếu một đoạn nhạc thật cũng gặp hiện tượng này thì toàn bộ bước tương ứng phải được giữ ở cổng kỹ thuật.

| Mảng | Số bước khi giữ cả hai biên | L1 lớn nhất trên hai biên sau phép nhân float32 |
|---|---:|---:|
| Hai khối, có hàng và cột im lặng | 5 | 1,45012 × 10⁻⁷ |
| Dải động rộng | 12 | 7,81298 × 10⁻⁸ |
| Đủ 1.025 × 2.581 ô | 3 | 2,18455 × 10⁻⁹ |

Cả chín tổ hợp đều giữ tập ô dương. Mỗi đối chứng một trục chỉ cần một bước. Sai số tích chéo hai kênh tối đa dưới 5,80 × 10⁻⁸. Đối chứng một trục có thể thay tổng bên kia. L1 chuẩn hóa không khống chế sai số từng ô và không đo được ảnh hưởng của đảo STFT. Đây không phải kết quả R21 trên nhạc hay xác nhận R3. Giữ nguyên lịch ưu tiên.

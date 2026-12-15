# Tại sao hai tỷ lệ tương đương lại cho khoảng khác nhau?

**Chia sớm làm mất các lượt hòa ở một cặp phụ. Kết quả chính R22 giữ nguyên ở độ chính xác báo cáo.** [Đăng ký](SELF_REVIEW_SCREEN11_DESIGN.md) · [Kết quả](../../artifacts/10_extension/v5/post_c3b/screen11/result.json) · [Biên nhận](../../artifacts/10_extension/v5/post_c3b/screen11/receipt.json) · [Mã đối chiếu](../../scripts/v38/screen11_worker.py).

## Kiểm riêng

Một phiên CPU riêng v1 lúc 05:39:32, đăng ký ở 394b514, 0,715 giây trong worker, không gắn kho và không mở quyền. SHA-256 bc477d7441c8b54c061c1def00542c15348b6386c84d401ecac29b47994f5f5b. Đối chiếu tám bảng chín ô, mỗi bảng có hai cách lấy trung bình, các mã băm lượt lấy mẫu, ước lượng và cực trị khi bỏ nguồn. Cách chia sớm tái lập mọi khoảng đã công bố. Sau khi quy đồng, dấu của từng hiệu trùng dấu tích chéo số nguyên. Trên toàn tập, hai cách gộp cho cùng điểm, cùng xếp hạng và cùng cận ở cả ba cặp.

## Phát hiện và đính chính

Cặp b100k5 trừ teacher17 trên 560 đoạn có 78 trường hợp đồng thời. Tỷ lệ 0,139286. Khi tính tỷ lệ từng bản rồi cộng bằng số thực, có 4.883 lượt dưới điểm và chỉ 12 lượt bằng. Sau khi quy đồng, vẫn có 4.883 lượt dưới điểm nhưng có 473 lượt bằng. Sai lệch tối đa trước hiệu chỉnh phân vị chỉ 5,56 × 10⁻¹⁷. BCa dùng nửa số lượt hòa để hiệu chỉnh độ chệch nên khoảng thay đổi.

| Cách tính cho cặp phụ trên toàn tập | Khoảng BCa 95% |
|---|---|
| [R22](../../artifacts/10_extension/v5/post_c3b/r22/result.json) trung bình các tỷ lệ chia sớm | [0,108929, 0,169643] |
| Tích chéo nguyên, đồng trọng số theo bản thu | [0,110714, 0,171429] |
| Tích chéo nguyên, đồng trọng số theo đoạn | [0,110714, 0,171429] |

Dùng hàng quy đồng khi cần trích khoảng cặp này. Bảo toàn tệp gốc. Không lấy trường hợp đặc biệt bảy đoạn mỗi bản để đồng nhất hai cách tính ở tập con gắn nhãn.

## Kết luận có phụ thuộc sai số này không?

Không ở phép so chính đã đăng ký. Tỷ lệ đồng trọng số theo bản thu của e100k5 trừ power17 trên nhóm stereo có KTC [0,515957, 0,758865]. Cả hai đầu dưới chính vẫn vượt một nửa. Khi yêu cầu hai thay đổi vượt 0,00001, khoảng đồng trọng số theo bản thu là [0,487589, 0,732270]. Không được nói đa số với mọi biên thay đổi. Các số chỉ để mô tả. Kiểm số học này không kiểm độc lập tính hợp lệ của các thước đo, giả định thống kê hoặc dữ liệu mới.

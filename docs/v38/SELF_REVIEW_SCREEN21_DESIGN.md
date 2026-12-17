# Phản biện thiết kế · Đáp ứng các dải Mel chồng lấn

**Chỉ cho phép kiểm kỹ thuật trên tín hiệu dựng.** [Suy dẫn](../../learn/v38_60_band_response.md) · [Phép giải](../../scripts/v38/mel_step.py) · [Phép kiểm](../../scripts/v38/screen21_worker.py) · [Kiểm biên nhận](../../scripts/v38/screen21_audit.py)

## Câu hỏi của phản biện

**Tại sao không dùng hệ số độc lập từng dải?** Một ô tần số có thể thay đổi hai phép đo. Trong mục tiêu bình phương có trọng số, cùng một phần tử ngoài đường chéo tạo liên hệ cho cả hai. Đối chứng cộng phần tử đó vào đường chéo tương ứng từng hàng nên giữ tác dụng của một lời giải hằng. Không có lý do toán học để kỳ vọng chênh lệch lớn với đường hiệu chỉnh trơn. Yêu cầu thấy thay đổi vượt dung sai ít nhất một khung ở cả ca nhiễu ngắn và dài. Không dùng kết quả đó như cải thiện âm thanh.

**Bằng chứng tối ưu có vòng tròn không?** Cùng đại lượng mục tiêu được dùng để xây dựng và kiểm nghiệm lời giải. Đây chỉ là kiểm thuật toán. Đối chiếu với nghiệm dày dùng toàn bộ tích ma trận tại ba khung mỗi trường hợp, kiểm phần dư ở tất cả khung và đối chiếu trực tiếp giá trị mục tiêu trong không gian ô tần số. Kiểm thêm các tam giác bằng nội suy theo công thức riêng. Cả hai cách vẫn dùng cùng quy ước tần số. So lại với phép tính thực của bộ chấm chỉ có ý nghĩa sau khi đã tổng hợp và ghi tệp.

**Chặn lúc im lặng có bảo vệ thuộc tính clip không?** Chưa biết. Độ phẳng ở mức thấp có thể tăng chỉ vì sàn tuyệt đối của phép tính. Dùng tín hiệu cùng hình dạng phổ với hai mức để kiểm phản ví dụ. Quy chiếu PCM16 chỉ đặt thang đo cho phép phạt, xuất vẫn là PCM24. Kiểm hệ số từng khung khi co biên độ xuống 2⁻³². Hệ số thay đổi rất nhỏ trong miền đó chưa đủ chứng minh giữ được tỷ số ở các mức trung gian hoặc sau chồng lấn. Khi hai kênh ngược pha, mono bằng 0. Nếu chỉ một ô bị triệt tiêu, hệ số nội suy từ ô lân cận vẫn có thể thay đổi kênh hiệu.

**Có đủ điều kiện chuyển sang huấn luyện không?** Chưa. Dùng 12 tín hiệu và lệnh cố định từ [screen16](../../artifacts/10_extension/v5/post_c3b/screen16/protocol.json), seed 42. Mỗi trường hợp chạy hai phương án. Kiểm năm phép thử riêng, sai số số học 10⁻¹⁰, đổi kênh và đồng nhất 10⁻⁵, PCM24 so với tín hiệu đã chặn 2⁻²². Ghi cả ca trượt. Không xếp hạng theo PQ, không có dữ liệu nghiên cứu, không dùng hai tập khóa. Một phiên CPU riêng tư trên chủ chính, không gắn kho hay phiên nguồn, tối đa một giờ. Không chiếm chỗ tổng hợp R35 hoặc R36. Chỉ sau khi đạt kỹ thuật mới cân nhắc đăng ký phát triển riêng với đối chứng đầy đủ. Nếu trượt về bản chất thì đóng phép giải. Không đổi thứ tự xét hai vòng trước.

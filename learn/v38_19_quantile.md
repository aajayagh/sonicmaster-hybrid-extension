# R16 · Ước lượng mức phổ sạch trước khi sửa

Bộ chỉnh tuyến tính R13 có lợi khi giữ quyết định theo đoạn cố định. Đối chứng dùng cùng bộ chỉnh trên mọi đoạn đã đủ mạnh để chặn kết luận về bộ chọn. Hướng khác là kiểm trực tiếp phép sửa trên mọi đoạn. Mục tiêu là tránh sửa mạnh ở vùng có nhiều mức phổ sạch cùng phù hợp với X và S.

- [Koenker và Bassett, Econometrica 1978, Regression Quantiles](https://doi.org/10.2307/1913643) đưa ra hồi quy phân vị. Dùng mất mát tuyến tính bất đối xứng để phân biệt tâm và hai phía. Không dùng PQ làm đích.
- [Romano, Patterson và Candès, 2019, tóm tắt](https://arxiv.org/abs/1905.03222) kết hợp dự đoán phân vị và hiệu chỉnh conformal để thay đổi độ rộng theo đầu vào. R16 chỉ dùng bước đầu. Không có đảm bảo bao phủ hữu hạn mẫu.
- [Angelopoulos và cộng sự, 2022, tóm tắt](https://arxiv.org/abs/2202.05265) xử lý bất định tại từng điểm ảnh trong bài toán phục hồi. Các ô thời gian và tần số trong một bản nhạc phụ thuộc nhau. Không coi các ô này là nguồn độc lập.
- [Fang và Gerkmann, ICASSP 2023, tóm tắt](https://arxiv.org/abs/2212.04831) ước lượng bất định cho phổ tiếng nói bằng hỗn hợp Gauss phức. Việc đưa bất định vào phục hồi âm thanh đã có tiền lệ. Nhạc stereo và mức dải tương đối đặt câu hỏi khác.
- [Li và cộng sự, 2020, tóm tắt](https://arxiv.org/abs/2008.02027) dùng mạng tích chập trên phổ phức để khử nhiễu bản nhạc cũ. Không suy rộng từ bài toán đó sang teacher có điều kiện văn bản.
- [Wisdom và cộng sự, ICASSP 2019, tóm tắt](https://arxiv.org/abs/1811.08521) phân biệt yêu cầu nhất quán của STFT với yêu cầu bảo toàn hỗn hợp. Việc chiếu một mức dải vào khoảng chỉ tác động tới lệnh chỉnh. Sau phép biến đổi ngược, ghép khung, khớp mức và lượng tử hóa, không khẳng định phổ thực nằm trong khoảng đó.

## Phép thử có thể bác bỏ

Huấn luyện trực tiếp trên cặp X và S từ train với đích mức log công suất tương đối của bản sạch. Không lấy dự đoán M0 hay sai số Val làm dữ liệu học. So với hai mạng có cùng số tham số, chỉ đưa thông tin X hoặc chỉ S vào bộ dự báo. Cả hai vẫn dùng đầu ra nền chung khi tổng hợp. Phép kiểm về đầu vào chỉ áp dụng cho mạng mới.

Giữ nguyên dạng sóng paired đã đăng ký. So hai cách dùng mạng trên từng ô. Cách thứ nhất chỉnh về trung vị. Cách thứ hai chỉ chỉnh khi mức hiện tại vượt ra ngoài hai phân vị. Thêm đối chứng lấy độ rộng trung bình theo thời gian của từng phía trong cùng dải. Giữ cả median và khoảng là hai ứng viên định trước, cùng hiệu chỉnh đa so sánh. Muốn nói độ rộng thích nghi có ích phải so trực tiếp với đối chứng tâm và độ rộng cố định. Không suy từ kết quả dương của một phép so sang phép so khác.

Giới hạn là dự báo ở crop ngắn, cường độ gắn với cửa sổ cục bộ, lệch thời gian của teacher, tác động lên nền im lặng và độ trôi ở biên khung. Đo trực tiếp cả năm đầu ra bằng cùng bộ chấm trên Val, chỉ khi đã có giao thức trên origin. Một cải thiện bất kỳ ở cùng PQ vẫn phải qua tất cả cổng và xác nhận hoàn toàn mới.

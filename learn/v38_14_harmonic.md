# Phân biệt nơi can thiệp với mức can thiệp

Khi bỏ thêm chi tiết của hybrid và quay về teacher, một hệ có thể đơn giản là thay đổi mức can thiệp. Đối chứng cần cùng độ lớn thay đổi trước tổng hợp rồi so thêm với biên cùng PQ. Không có số của giả thuyết mới. Việc đọc tài liệu và chuẩn bị phương án dự phòng độc lập với kết quả R11.

- [FitzGerald, DAFx 2010, phần tóm tắt của tác giả](https://arrow.tudublin.ie/argcon/67/) dùng trung vị dọc thời gian và tần số nhằm phân biệt vùng có cấu trúc hài và gõ. [Hồ sơ thư mục](https://www.audiolabs-erlangen.de/resources/MIR/FMP/data/bibtex/FMP_bibtex_Fitzgerald10_HarmPercSep_DAFX.txt). Không giả định thành phần âm nhạc giữ nguyên sau khi giải mã neural.
- [Driedger, Müller và Disch, ISMIR 2014, §2, §3.1–3.2](https://archives.ismir.net/ismir2014/paper/000127.pdf) đặt hệ số phân tách lớn hơn một và giữ một phần dư. Phần dư có thể là nhạc, tiếng thở hoặc âm trống chồng hài. Mức mơ hồ không phải xác suất lỗi.
- [Müller, FMP 2015, §8.1.1 và notebook C8S1](https://www.audiolabs-erlangen.de/resources/MIR/FMP/C8/C8S1_HPS.html) phân biệt mặt nạ nhị phân, mềm, ý nghĩa độ dài bộ lọc theo thời gian và tần số. [librosa 0.11, trang hpss, đọc 2026](https://librosa.org/doc/0.11.0/generated/librosa.decompose.hpss.html) mô tả tùy chọn power và margin. Hai ví dụ dùng làm tiền lệ, không chuyển kết quả của họ sang tập đang xét.

## Phép thử có thể bác bỏ

Một hướng độc lập với việc đổi năng lượng theo từng dải là thay một phần hệ số phức của hybrid bằng hệ số của teacher ở những ô X thiếu hướng phổ nhưng S có hướng. Dùng cùng trọng số cho hai kênh. Giữ X, S, kết quả tĩnh E và phép căn thời gian. Hướng phổ ở đây là ưu thế của một trong hai trung vị so với trung vị kia. Bộ lọc không đọc nhãn suy hao hay bản sạch. Phép trộn có thể triệt tiêu do lệch pha, sao chép chi tiết giả hoặc mất nhạc cụ yếu.

Trên các ô có cả hai tín hiệu vượt sàn hoạt động, gọi u và v là mức mơ hồ của X và mức rõ hướng của S, trong [0,1]. Mọi mặt nạ đều bằng 0 ngoài vùng này. Ký hiệu u ở đây chỉ mức mơ hồ theo ô, khác utility của bộ chọn theo đoạn. Chọn mặt nạ m bằng nửa tích u v. So với nửa u, nửa v và hằng 1/2. Với D là S trừ E ở miền phức và b là mặt nạ đối chứng, nhân b với ||mD||₂/||bD||₂ tính trên cả hai kênh của chính đoạn đó. Do m không vượt từng b tại mọi ô, hệ số trong [0,1] nếu mẫu khác 0. Khi mẫu bằng 0, tử cũng bằng 0 và dùng E. Như vậy các nhánh có cùng chuẩn thay đổi trước phép nghịch đảo trong từng đoạn. Không tạo ra bảo đảm về chuẩn sau tổng hợp, PQ hoặc SSIM. Kiểm độc lập những đại lượng đó trên âm thanh xuất cuối và so ở cùng PQ như các vòng cũ. Đây là cách kiểm đóng góp của vị trí sau khi giữ cố định độ lớn, không phải tuyên bố mới về bộ lọc trung vị.

Chỉ cân nhắc sau khi kết thúc R11. Nếu mở vòng, khóa cửa sổ, sàn năng lượng, cách ghép, đối chứng, sai số số học, chi phí và tiêu chí dừng trước khi đo. Không đưa bộ lọc hoặc luật nào vào xác nhận từ ghi chép này.

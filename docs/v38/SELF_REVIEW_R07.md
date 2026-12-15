# R07 · Phản biện riêng sau kiểm biên nhận

**Bác đề nghị chuyển sang R3.** Tác vụ chính thực hiện một lượt rà soát riêng theo các tiêu chí kỹ thuật và thực nghiệm của [ICME 2026](https://2026.ieeeicme.org/icme-2026-reviewer-guidelines/). Đây không phải điểm phản biện cuối của bài.

- Điểm tăng so M1 có thể phản ánh đối chứng yếu. p200k5 chỉ được M1 bao ở 7.563 lượt, thấp hơn mức tối thiểu. p25k5 và p50k5 có khoảng dương so với M1, nhưng ước lượng điểm so 49 đối chứng đầy đủ đều âm. Không dùng kết quả M1 làm cổng thay thế.
- t40k5 và t75k5 là hai đầu mút trên biên cho ba ngưỡng nhỏ. Hai đầu mút này qua mọi cổng tuyệt đối cả khi bỏ từng nguồn. Phản bác rằng kết luận chỉ do đối chứng trượt guard không giải thích được ba điểm này. Với p200k5, đầu mút t20k0 có chín lần đảo bright. Không tuyên bố hỗn hợp thực thi chắc chắn đạt ngưỡng.
- Khi bỏ nguồn 1041500, hiệu p25k5 chuyển từ −0,000159 sang +0,000020. Chỉ một lần trong 80 lần bỏ nguồn có dấu dương. Chính hai đầu mút và p25k5 vẫn qua ngưỡng. Các ngưỡng còn lại có hiệu âm khi bỏ cùng nguồn. Đây là độ nhạy của khoảng cách rất gần 0. Không đủ để quy lỗi cho bản nhạc hay để loại nó khỏi phân tích. Không có thông tin về cặp đầu mút riêng của lượt bỏ nguồn.
- Bốn pZk0 cùng trượt bright, bốn pZk5 qua ngưỡng. Tuy nhiên cả bốn dZk5 cũng qua. Không có bằng chứng rằng nhân thêm 1−u là cần thiết. Chưa đánh giá sở thích nghe.
- Tái kiểm 13 bản nguồn kernel qua API, SHA gói riêng tư, mẫu ghép, phiên bản thư viện và 17 đối chứng cũ kể cả guard. Sai lệch điểm r06 bằng 0. Sau kiểm hồ sơ đúng, tám bản sao sai trong bộ nhớ bị từ chối gồm chọn sai, sai số lượt, trạng thái kỹ thuật, tỷ lệ, cờ guard, hash bootstrap, thiếu lượt bỏ nguồn và trọng số vượt miền. Chưa có chạy lại độc lập.
- Ước lượng cực đại trên các đoạn thẳng có điểm gãy. Điều chỉnh qua số biến thể trong một vòng không triệt tiêu sự thích ứng qua các vòng. Chưa chứng minh tương đương và không khẳng định kiểm định có độ phủ chính xác. Cần dữ liệu mới trước mọi kết luận xác nhận.

Dừng khảo sát thêm ngưỡng trên P. Hướng khác cần có dấu hiệu về nguy cơ giảm chất lượng thay vì chỉ đo cấu trúc giữ lại, đồng thời giữ mọi đối chứng mạnh đã chạm.

# Kiểm chéo lịch sử bản nhạc trong DEAM

- [Đại học Geneva, DEAM, 2016, mục Download](https://cvml.unige.ch/databases/DEAM/) tách [danh mục](https://cvml.unige.ch/databases/DEAM/metadata.zip) khỏi nhạc, đặc trưng và nhãn. Đọc đúng ba bảng danh mục. Mỗi năm có tên và thứ tự trường khác nhau. Một số hàng có phần nhãn dài hơn tiêu đề cột.
- [Soleymani, Aljanaki và Yang, 2018, hướng dẫn §§1 và 3](https://cvml.unige.ch/databases/DEAM/manual.pdf) mô tả nguồn FMA, Jamendo, MedleyDB cùng các đoạn MP3 mã hóa lại và các bài nguyên vẹn. Tài liệu ghi BY-NC cho việc dùng bộ dữ liệu và yêu cầu ghi công. Không suy ra quyền đối với từng bản từ nhãn chung.
- [Danh mục SigSep](https://raw.githubusercontent.com/sigsep/website/9c258a903c5bebe54d21c376cd96042003c0fcba/content/datasets/assets/tracklist.csv), các cột nguồn, bài và giấy phép, đối chiếu [bản MUSDB18-HQ của Rafii và cộng sự, 2019](https://zenodo.org/records/3338373). Có thể truy ngược những tên trùng với [biên nhận EXT](../docs/v38/SELF_REVIEW_MUSDB_HISTORY.md) mà không mở bản nhạc.

## Áp dụng cho xác nhận độc lập

Đơn vị so là cặp trường nghệ sĩ và bài. Ghép chuỗi rồi xóa mọi dấu phân cách có thể đồng nhất hai cặp khác nhau. Cần giữ biên trường và tính số bản ở cả hai phía. Tên tệp dạng số không xác định một mã Jamendo hay FMA khi chưa biết không gian định danh. Với tên có chữ, so hai trường tách từ tên tệp với thông tin bài, sau đó mới đối chiếu tổ hợp này với lịch sử. Tên tệp và trường ghi công có thể cùng nguồn nên không phải hai xác minh độc lập về âm thanh.

[Kết quả](../docs/v38/SELF_REVIEW_DEAM.md) phát hiện trùng danh tính văn bản với các bản đã dùng. Không coi việc tải bộ dữ liệu dưới tên khác hay dùng đoạn cắt khác như một lần xác nhận mới. Không dùng phép kiểm này để đề cử các hàng còn lại.

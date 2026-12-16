# Có thể dự báo chênh lệch giữa các ô phổ thay vì suy ra từ hai mức đã dự báo?

## Bốn căn cứ và giới hạn

- [Fourier Analysis of the 2D Screened Poisson Equation for Gradient Domain Problems, ECCV 2008, tóm tắt](https://www.microsoft.com/en-us/research/publication/fourier-analysis-of-the-2d-screened-poisson-equation-for-gradient-domain-problems/) kết hợp một hạng bám dữ liệu với các đạo hàm mong muốn khi khôi phục hàm hai chiều. Có thể dùng cùng nguyên lý cho một lưới mức hiệu chỉnh.
- [Di Martino, Facciolo và Meinhardt-Llopis, IPOL 2016, tóm tắt](https://www.ipol.im/pub/art/2016/163/) thảo luận tích phân trường đạo hàm và các cách cài đặt số trong xử lý ảnh. Điều kiện biên và toán tử sai phân phải được chỉ rõ khi chuyển bài toán sang lưới hữu hạn.
- [Mathieu, Couprie và LeCun, ICLR 2016, §2.3, công thức 6](https://arxiv.org/pdf/1511.05440) so độ lớn sai phân của dự đoán ảnh với ảnh đích. Trong đề xuất dưới đây dấu tăng giảm của từng cạnh thuộc về đại lượng dự đoán. Đảo thứ tự hai ô giữ nguyên độ lớn nhưng đảo dấu mục tiêu.
- [Průša, Balazs và Søndergaard, TASLP 2017, tóm tắt](https://arxiv.org/abs/1609.00291) khai thác quan hệ đạo hàm cho pha và log biên độ STFT với cửa sổ Gaussian. Ở đây giữ nguyên pha của hệ số nền và học từ mức tương đối theo dải. Không viện dẫn quan hệ trên để bảo đảm tính nhất quán STFT của đầu ra.

Đã kiểm nguồn trong [sổ SHA](../docs/v38/source_checks.csv), bốn dòng có tiền tố r31-. Hai nguồn đầu là tiền lệ cho phép giải, hai nguồn sau giúp phân biệt mục tiêu dự báo. Chưa thấy căn cứ từ bốn nguồn này để dự đoán mức tăng chất lượng nhạc.

## Vì sao cần một đầu ra riêng?

Ở [R16](../docs/v38/SELF_REVIEW_R16.md), cả hai hệ qua cận ở cùng PQ nhưng trượt điều kiện điểm. Phân vị của một hiệu phụ thuộc phân bố chung của hai mức. Ví dụ ba cặp mức $(0,0),(1,2),(2,1)$ và $(0,1),(1,2),(2,0)$ có cùng hai phân bố biên. Trung vị hiệu phải trừ trái lần lượt bằng 0 và 1. Chỉ biết ba phân vị mỗi ô không đủ để suy ra hướng thay đổi điển hình. Điều này gợi ý học riêng phân vị các hiệu có dấu trên dữ liệu train. Nó chưa chứng minh các hiệu sẽ sửa được lỗi độ phẳng phổ.

## Cách kiểm dự kiến

Gọi $b$ là chỉnh mức về điểm gần nhất trong khoảng phân vị và $f,t$ là các thay đổi mong muốn của sai phân theo dải và thời gian, đều tính từ cùng một nền. Dùng sai phân tiến giữa các ô liền kề, bỏ cạnh đi ra ngoài lưới. Đề xuất tìm $u$ tối thiểu hóa

$$\|u-b\|^2+\|D_f u-f\|^2+\|D_t u-t\|^2.$$

Hệ có ma trận $I+D_f^T D_f+D_t^T D_t$ xác định dương. Trên trục dài $n$, toán tử sai phân cho ma trận ba đường chéo với hai phần tử biên bằng 1 thay vì 2. Các vectơ cosine tại nửa ô có trị riêng $4\sin^2(\pi k/(2n))$. Biến đổi cosine loại II theo hai trục cho phép chia theo từng hệ số sau khi cộng 1. Kiểm nghiệm bằng bình phương tối thiểu trực tiếp trên lưới bé và kiểm phần dư trên từng lưới thật.

Cần bốn đầu ra từ cùng một mạng. Giữ $b$ nguyên để kiểm ảnh hưởng của phép tích hợp. Giải với $f=t=0$ để đo riêng tác động làm trơn. Giải với $b=0$ để cô lập hai trường sai phân. Chỉ xét đề cử hệ dùng cả ba. Hai nghiệm riêng cộng thành nghiệm chung trước khi giới hạn, làm trơn và chuẩn hóa. Kiểm đẳng thức trước những thao tác đó. Các phân vị cạnh có thể mâu thuẫn trên chu trình. Mỗi bước dải cũng không ứng với cùng số Hz. Phép giải điều hòa các đề xuất theo chỉ số ô, không bảo đảm mức đo được sau khi tổng hợp.

Nếu không hơn các đối chứng ở cùng PQ hoặc trượt một ngưỡng tuyệt đối, đóng hướng. Kiểm ở cùng mạng chỉ tách ảnh hưởng tại suy luận. Chưa tách được ảnh hưởng huấn luyện đa nhiệm, độ nhạy với khởi tạo hoặc việc dùng teacher có prompt. Không chọn theo điểm từng phiên R23 hay R29 và không chỉnh theo một bản thu. Đây là ghi chú trước đăng ký.

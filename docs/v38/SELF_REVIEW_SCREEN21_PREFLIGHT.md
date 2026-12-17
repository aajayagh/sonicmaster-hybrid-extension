# Screen21 · Rà soát trước khi đóng gói

**Giữ nguyên phép thử, sửa thứ tự cộng khi kiểm tổng hàng.** Đã rà tĩnh trước phiên đầu tiên. [Bản ban đầu](../../artifacts/10_extension/v5/post_c3b/screen21/protocol.json) được giữ nguyên. [Bản dùng để chạy](../../artifacts/10_extension/v5/post_c3b/screen21/preflight.json) ràng buộc SHA của bản đầu. [Kiểm so sánh](../../scripts/v38/screen21_audit.py) chỉ cho phép thay mã băm của mel_step.py, thời điểm và ghi chú nguồn gốc. Không thay điều kiện trong [phản biện thiết kế](SELF_REVIEW_SCREEN21_DESIGN.md).

## Nguy cơ báo sai

Với $M=B\,\mathrm{diag}(p)B^\top$, cần kiểm $\sum_k M_{jk}\le m_j$ với cùng dung sai tương đối $10^{-12}$. Bản đầu cộng $2D_{jj}$ vào đường chéo trước, rồi mới cộng tối đa hai phần tử ngoài đường chéo. Khi $m_j$ rất nhỏ so với mức tham chiếu, sai số làm tròn trong từng phép cộng mang thang của $2D_{jj}$. Ví dụ ở trong cùng một khoảng có bước biểu diễn đều, cộng hai số đều bằng 5/8 bước vào một số biểu diễn được sẽ làm tròn lên hai lần nếu cộng tuần tự, chỉ lên một bước nếu gộp hai số nhỏ trước. Độ lệch có thể lớn hơn dung sai tương đối tính theo phần nhỏ. Chưa có phép đo trên Kaggle cho trường hợp này.

[Phép giải](../../scripts/v38/mel_step.py) hiện cộng hàng Gram trước và kiểm ngay trên thang $m_j$, sau đó cộng phần đường chéo để tính mẫu số cho đối chứng. Vẫn kiểm trội chéo nghiêm ngặt trên hệ hoàn chỉnh. Hai cách cài đặt có thể khác chữ số cuối của kết quả đối chứng. Phép kiểm nghiệm dày ở ba khung của từng trường hợp tính lại tích ma trận đầy đủ, dùng tổng hàng sau khi thêm đường chéo. Phần dư của hệ ghép được kiểm trên mọi khung. Với đối chứng chéo, nhân ngược chỉ kiểm sai số số học trên cùng mẫu số. Vì thế giữ kiểm nghiệm dày tách biệt và kiểm mục tiêu trên từng khung.

## Kiểm chặn mức rất nhỏ trước khi chạy

Từ [tín hiệu dựng](../../scripts/v38/screen16_worker.py), biên độ mono tuyệt đối không quá 1,7 kể cả khi phản xạ biên. Tổng cửa sổ Hann tuần hoàn là 1.024. Mỗi công suất trước co không quá $(1{,}7\cdot1024)^2$. Với $q_j=2^{-24}\sum_i B_{ji}$, sau co công suất $2^{-64}$ ta có

$$4\max_j\frac{m'_j}{m'_j+2q_j}\le 4(1{,}7\cdot1024)^2\,2^{-64+23}<5{,}52\cdot10^{-6}\ {\rm dB}.$$

Đây là chặn suy ra bằng đại số, chưa phải giá trị đo. Trường hợp ngược pha toàn phần có công suất mono bằng 0. Cả hai nghiệm phải bằng 0, đồng thời kiểm sai lệch dạng sóng sau tổng hợp. Không có bảo đảm tương tự cho một ô bị triệt tiêu khi ô lân cận còn năng lượng. Chưa có căn cứ để tính phép thử này là một vòng chọn trên nhạc.

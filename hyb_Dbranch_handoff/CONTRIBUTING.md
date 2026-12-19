# Cộng tác

- Bắt đầu với README, báo cáo chính và docs/INTEGRATION_GUIDE.md.
- Dùng branch riêng và pull request; không sửa báo cáo đã khóa để khớp kết quả mới.
- Đánh dấu kết quả: technical QA / pilot / fit / calibration / validation / locked independent test. Không dùng oracle/proxy như bằng chứng blind restoration.
- Mỗi phương án mới có source, config/seed, hash trọng số, dependency version, input contract, cohort và metric direction. Tái lập đúng baseline, giữ dữ liệu cùng split.
- Với benchmark GPU mới: tận dụng thực tế T4×2, kiểm tra import/dataset trước, ghi kết quả atomic và resume theo identity. Không tự động commit dịch vụ ngoài.
- Không commit dữ liệu nhạc, token, key, tài khoản hoặc gated weights. Chỉ phát hành khi owner và license bên thứ ba cho phép.
- Không ghi nhận thắng lợi từ missing cases, invalid outputs, COPY selection hoặc listening một người như nghiên cứu người nghe độc lập.
- Khi đề xuất merge: ghi tác dụng bổ sung, nhóm lỗi thoái hóa, rủi ro, kiểm nghiệm tiếp và evidence gắn link.

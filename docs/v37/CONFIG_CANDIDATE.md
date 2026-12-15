# Hybrid-V5 · một ứng viên nghiên cứu, C4 đóng

**M0-PCM24, κ=0 là ứng viên nghiên cứu duy nhất. Xác nhận độc lập không đạt.** Luật C3b trên A1 trả null, cả ba cấu hình trượt guard. Không mức EnvA0 nào đạt đồng thời các điều kiện đã đăng ký. Áp dụng phương án dự phòng, giữ nguyên seed trước khi chấm tập độc lập. Ứng viên trượt cả hard gate Val và [tiêu chí độc lập](../../artifacts/10_extension/v5/post_c3b/r05/confirm/decision.json), nên không chạy C4.

M0 là c4_v3_learned epoch 20, seed 20261201, ghi đè γ=1 khi suy luận, F111. Trích metadata không chạy mô hình trên Mac. Hai checkpoint Stage 2 và [biên nhận C3b](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json) cùng ghi p50 = 0.2557595819234848, p85 = 0.5646280527114867. Chunk 8 s, overlap 50%, Hann, chuẩn hóa cả bài, 44.100 Hz, căn S tối đa 512 mẫu, RMS theo S đã căn, kẹp [−1,1]. PCM16 gốc theo WAV rồi FLAC, A1 FLAC PCM24. κ=0, không áp EnvA0. Không dither. Giữ teacher nguyên bản PCM16.

Mã gốc 15dcbfc791a89f2fdec7f8cec17091adc91f9a40. [Quy tắc và hash](../../artifacts/10_extension/v5/post_c3b/r05/protocol_A1.json). SHA-256 đã kiểm lại với bản phát hành và receipt, Bảo xác nhận thay hai SHA trong prompt ngày 14/12.

| Tệp | SHA-256 |
|---|---|
| base/out/v5_base_ctf/best.pt | `0698936e374a96d8881319fb2693758b2a0477066c749fdabed68f649c7d655c` |
| fixed/out/c4_gamma1_fixed/best.pt | `b56b527b823b4db07dda431c91200589a29d7c55f26a21a3ac45cede9871c230` |
| learned/out/c4_v3_learned/best.pt | `452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50` |
| radar/out/v5_stage1_u/standalone_u.pt | `91c7a769e27d51ff12e65715f0ee163c641369796c7956d4fd4eefa611a6ce09` |
| split_sha256 | `3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669` |
| crop_manifest_sha256 | `f8eed7fae9d79554a1b1a8c624749d347b6e33d292d73e399e418db184a1f607` |
| val_manifest | `ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b` |
| a0_manifest | `19cd3eeea62e10835ca0520e6e88c4e9186d513c1a8f53dba637f0dfb40728ff` |
| evaluator | `c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456` |
| audiobox_checkpoint.pt | `a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32` |
| 630k-audioset-best.pt | `8053c9775516af2f4902e1e8281e356cc1bf7a85e8b761908170767b77c3f037` |
| roberta_config.json | `ef0185e2aae6e06c5f105a285006952c340e20c7dbf43c86ec82601b13fc45e9` |


## Bằng chứng chốt ngày 14/12/2026

[Xác định ứng viên](../../artifacts/10_extension/v5/post_c3b/r05/candidate.json) tại commit mã `e7cb596f3cc5dc812f8ace53fe2c7f2bd855a135`. [Bảng A1](../../artifacts/10_extension/v5/post_c3b/r05/c3b_A1_selection.json) và [so khớp M1](../../artifacts/10_extension/v5/post_c3b/r05/env_result.json) cùng xác nhận M0 đạt PQ theo điểm, KL, SSIM, trượt clip +0,08409 và bright +0,06282. Ngưỡng của mỗi guard là +0,05. Không có tệp khóa C4. [Lý do dừng trước C4](NO_C4_REPORT.md).

| Biên nhận | SHA-256 |
|---|---|
| candidate.json | `f0ef01c93de63b920f3bcd8849e5a775113ac7a8dc1a09ccfce049dcb0ac1c40` |
| protocol_A1.json | `b97df699ea8bd4884d2cc7be4a1d6533eab9468fb42ffa5178d9c3ed8c9f7be7` |
| protocol_envA0.json | `9cf23158b7284314dad0a4675e519fcca04794f58cf8140c0519ec947c806a12` |
| confirm_protocol.json | `35ea21faaed814e90c0da4d757bbc4c232aa9a7a96dac9d562821eeafd400ef1` |
| c3b_A1_selection.json | `4ef73a09f28e62a8a1675fe7d1d581ffa514a934280f223df849af49569add9a` |
| env_result.json | `eb04a3a1d04944ae86cd7afe2950944631b2fa9365cae990812493bdbb4b8eb1` |
| teacher/receipt.json | `b157ffb48a4bd402907a883a269338723e4e3cbf5a0a9e248b164378013afd2e` |
| parity0.json | `ca6a4ab2515820dd3c86ba2a14608a4a60a54b02c6cdd79a206a828c285694f2` |
| export0/receipt.json | `cffcaa7ecb070cf45843c155de397d31677f4de3c1888f96d02284f99a2cd9aa` |

[M3](../../artifacts/10_extension/v5/post_c3b/r05/m31/result.json) không giảm loss đủ 5% và trượt bright. [C3d.6](../../artifacts/10_extension/v5/post_c3b/r05/codec0/codec_paired.json) làm MR-STFT tăng 22,78%, nên giữ nguyên đầu vào từ A0. T5 đã khép lại. Hai seed lặp lại chỉ đo độ ổn định. Giữ nguyên ứng viên này bất kể điểm blind, OOD và xác nhận độc lập.

## Kết quả xác nhận ngày 15/12/2026

[Trên 60 nguồn MAESTRO](../../artifacts/10_extension/v5/post_c3b/r05/independent/result.json), ΔPQ so A0 là −0,19290 và punch +0,19929. M0 vượt yêu cầu SSIM và đạt giới hạn KL. [C4 đóng](NO_C4_REPORT.md). Các lần lặp lại đo độ ổn định, không chọn lại seed. SHA của candidate.json giữ nguyên sau khi biết kết quả.

## Kiểm tra ba seed

[Trên cùng 80 nguồn Val](../../artifacts/10_extension/v5/post_c3b/r05/seeds_stability.csv), PQ trung bình là 7,59914 và độ lệch chuẩn mẫu là 0,00172. [Cả ba lần đều trượt clip và bright](../../artifacts/10_extension/v5/post_c3b/r05/seeds_guards.csv). Seed 20261202 còn trượt airy. Giữ seed gốc 20261201 theo quy tắc đặt trước. Hai lần lặp không thay đổi quyết định đóng C4.

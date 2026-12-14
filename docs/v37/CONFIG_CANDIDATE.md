# Cấu hình đối chiếu M0 · chưa khóa

C3b chọn null. M0 là c4_v3_learned epoch 20, seed 20261201, ghi đè γ=1 khi suy luận, F111. Trích metadata không chạy mô hình trên Mac. Hai checkpoint Stage 2 và [biên nhận C3b](../../artifacts/10_extension/v5/post_c3b/r05/c3b/summary.json) cùng ghi p50 = 0.2557595819234848, p85 = 0.5646280527114867. Chunk 8 s, overlap 50%, Hann, chuẩn hóa cả bài, 44.100 Hz, căn S tối đa 512 mẫu, RMS theo S đã căn, kẹp [−1,1]. PCM16 gốc theo WAV rồi FLAC, A1 FLAC PCM24. κ=0 ở mốc, chưa chọn κ cuối.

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

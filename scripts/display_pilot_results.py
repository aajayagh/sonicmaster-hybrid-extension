import json

with open('artifacts/04_pilot/pilot_benchmark_report.json', 'r', encoding='utf-8') as f:
    rep = json.load(f)

print('=== HARDWARE & RUNTIME ===')
print(f"GPU Device: {rep['gpu_device']} ({rep['total_vram_gb']:.2f} GB)")
print(f"Init time : {rep['init_time_sec']:.2f}s")
print(f"Warmup    : {rep['warmup_time_sec']:.2f}s")
print(f"Avg steady: {rep['avg_steady_time_sec']:.2f}s / 30s chunk")
print(f"Total batch: {rep['total_batch_time_sec']:.2f}s ({rep['total_batch_time_sec']/60:.2f} min)")
print(f"Peak VRAM : {rep['peak_vram_mb']:.1f} MB ({rep['peak_vram_mb']/1024:.2f} GB)")
print(f"Projected 7,000 GPU hours: {rep['projected_7000_gpu_hours']:.2f} hours")
print(f"Recommended shards: {rep['recommended_shards']} shards")
print(f"Projected output storage: {rep['projected_7000_output_gb']:.2f} GB")

print('\n=== TABLE COMPARISON ===')
for t in rep['summary_tables']:
    print(f"--- {t['subset']} (N={t['n_samples']}) ---")
    print(f"  SSIM       : Input={t['ssim_input']:.4f} | VAE={t['ssim_vae']:.4f} | SonicMaster={t['ssim_sonicmaster']:.4f}")
    print(f"  KL x 1000  : Input={t['kl1000_input']:.4f} | VAE={t['kl1000_vae']:.4f} | SonicMaster={t['kl1000_sonicmaster']:.4f}")
    print(f"  EQ Dist    : Input={t['eq_dist_input']:.4f} | VAE={t['eq_dist_vae']:.4f} | SonicMaster={t['eq_dist_sonicmaster']:.4f}")
    print(f"  Reverb Dist: Input={t['reverb_dist_input']:.4f} | VAE={t['reverb_dist_vae']:.4f} | SonicMaster={t['reverb_dist_sonicmaster']:.4f}")
    print(f"  Comp Err   : Input={t['comp_err_input']:.4f} | VAE={t['comp_err_vae']:.4f} | SonicMaster={t['comp_err_sonicmaster']:.4f}")
    print(f"  SER Err    : Input={t['ser_err_input']:.4f} | VAE={t['ser_err_vae']:.4f} | SonicMaster={t['ser_err_sonicmaster']:.4f}")
    print(f"  RMS Energy : Clean={t['avg_rms_clean']:.4f} | Input={t['avg_rms_input']:.4f} | VAE={t['avg_rms_vae']:.4f} | SonicMaster={t['avg_rms_sonicmaster']:.4f}")

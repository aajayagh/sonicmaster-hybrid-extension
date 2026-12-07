import wave
import numpy as np
import csv
import math
import os

manifest_path = r'data\manifests\pilot_manifest.csv'
wav_dir = r'artifacts\04_pilot\pilot_outputs'
out_csv_path = r'artifacts\04_pilot\pilot_paired_rms_analysis.csv'

def read_wav(path):
    with wave.open(path, 'rb') as w:
        n_channels = w.getnchannels()
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        n_frames = w.getnframes()
        raw = w.readframes(n_frames)
        if sampwidth == 2:
            data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sampwidth == 4:
            data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            raise ValueError(f"Unsupported sampwidth: {sampwidth}")
        data = data.reshape(-1, n_channels)
        return data, framerate

with open(manifest_path, 'r', encoding='utf-8') as f:
    manifest_rows = {r['sample_id']: r for r in csv.DictReader(f)}

print(f"Loaded {len(manifest_rows)} manifest entries.")

results = []

for sid, meta in manifest_rows.items():
    clean_path = os.path.join(wav_dir, f"{sid}_clean.wav")
    input_path = os.path.join(wav_dir, f"{sid}_input.wav")
    vae_path = os.path.join(wav_dir, f"{sid}_vae.wav")
    sm_path = os.path.join(wav_dir, f"{sid}_sonicmaster.wav")
    
    d_clean, sr_c = read_wav(clean_path)
    d_input, sr_i = read_wav(input_path)
    d_vae, sr_v = read_wav(vae_path)
    d_sm, sr_s = read_wav(sm_path)
    
    # Trim to common length
    min_len = min(len(d_clean), len(d_input), len(d_vae), len(d_sm))
    c = d_clean[:min_len]
    inp = d_input[:min_len]
    vae = d_vae[:min_len]
    sm = d_sm[:min_len]
    
    # Stereo RMS
    rms_c = math.sqrt(np.mean(c**2))
    rms_i = math.sqrt(np.mean(inp**2))
    rms_v = math.sqrt(np.mean(vae**2))
    rms_s = math.sqrt(np.mean(sm**2))
    
    # Mono RMS
    mono_c = math.sqrt(np.mean(np.mean(c, axis=1)**2))
    mono_i = math.sqrt(np.mean(np.mean(inp, axis=1)**2))
    mono_v = math.sqrt(np.mean(np.mean(vae, axis=1)**2))
    mono_s = math.sqrt(np.mean(np.mean(sm, axis=1)**2))
    
    # Linear errors (Stereo)
    err_lin_i = abs(rms_i - rms_c)
    err_lin_v = abs(rms_v - rms_c)
    err_lin_s = abs(rms_s - rms_c)
    
    diff_lin_i = rms_i - rms_c
    diff_lin_v = rms_v - rms_c
    diff_lin_s = rms_s - rms_c
    
    # dB errors
    db_i = 20 * math.log10(rms_i / rms_c) if rms_i > 0 and rms_c > 0 else 0.0
    db_v = 20 * math.log10(rms_v / rms_c) if rms_v > 0 and rms_c > 0 else 0.0
    db_s = 20 * math.log10(rms_s / rms_c) if rms_s > 0 and rms_c > 0 else 0.0
    
    err_db_i = abs(db_i)
    err_db_v = abs(db_v)
    err_db_s = abs(db_s)
    
    results.append({
        "sample_id": sid,
        "source_id": meta["source_id"],
        "variant_group": meta["degradation_group"],
        "num_degradations": int(meta["num_degradations"]),
        "degradation_groups": meta["degradations"],
        "degradation_specifics": meta["degradations_specifics"],
        "hidden_clipping": meta["hidden_clipping"],
        "rms_clean_stereo": rms_c,
        "rms_clean_mono": mono_c,
        "rms_input_stereo": rms_i,
        "rms_input_mono": mono_i,
        "rms_vae_stereo": rms_v,
        "rms_vae_mono": mono_v,
        "rms_sm_stereo": rms_s,
        "rms_sm_mono": mono_s,
        "err_linear_input": err_lin_i,
        "err_linear_vae": err_lin_v,
        "err_linear_sm": err_lin_s,
        "diff_linear_input": diff_lin_i,
        "diff_linear_vae": diff_lin_v,
        "diff_linear_sm": diff_lin_s,
        "db_diff_input": db_i,
        "db_diff_vae": db_v,
        "db_diff_sm": db_s,
        "err_db_input": err_db_i,
        "err_db_vae": err_db_v,
        "err_db_sm": err_db_s
    })

# Save to CSV
fieldnames = list(results[0].keys())
with open(out_csv_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print(f"Saved paired RMS analysis to {out_csv_path}")

# Calculate descriptive stats
def stats_block(values):
    arr = np.array(values)
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr)),
        "median": float(np.median(arr)),
        "p90": float(np.percentile(arr, 90)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr))
    }

print("\n" + "="*80)
print("  PAIRED RMS ERROR STATISTICS ACROSS 28 PILOT SAMPLES")
print("="*80)

for method, col_lin, col_db, col_diff in [
    ("Input", "err_linear_input", "err_db_input", "diff_linear_input"),
    ("VAE Reconstructed", "err_linear_vae", "err_db_vae", "diff_linear_vae"),
    ("SonicMaster Restored", "err_linear_sm", "err_db_sm", "diff_linear_sm")
]:
    lin_stats = stats_block([r[col_lin] for r in results])
    db_stats = stats_block([r[col_db] for r in results])
    diff_stats = stats_block([r[col_diff] for r in results])
    
    print(f"\n>>> METHOD: {method} <<<")
    print(f"  Signed Linear Diff (Out - Clean): Mean = {diff_stats['mean']:+.5f}, Std = {diff_stats['std']:.5f}")
    print(f"  Absolute Linear Error: MAE = {lin_stats['mean']:.5f}, Median = {lin_stats['median']:.5f}, P90 = {lin_stats['p90']:.5f}, Max = {lin_stats['max']:.5f}")
    print(f"  Absolute dB Error:     MAE = {db_stats['mean']:.3f} dB, Median = {db_stats['median']:.3f} dB, P90 = {db_stats['p90']:.3f} dB, Max = {db_stats['max']:.3f} dB")

# Find top outliers for SonicMaster
print("\n" + "="*80)
print("  TOP OUTLIERS FOR SONICMASTER (LARGEST DEVIATION FROM CLEAN)")
print("="*80)
sorted_sm_db = sorted(results, key=lambda x: x["err_db_sm"], reverse=True)
for i, r in enumerate(sorted_sm_db[:5]):
    print(f"  #{i+1}: Sample {r['sample_id']} ({r['variant_group']}) | Specs: {r['degradation_specifics']} | Clean: {r['rms_clean_stereo']:.4f} | SM: {r['rms_sm_stereo']:.4f} | Diff: {r['db_diff_sm']:+.2f} dB (Linear Err: {r['err_linear_sm']:.4f})")

# Group by degradation groups
print("\n" + "="*80)
print("  GROUP-BY DEGRADATION ANALYSIS (SONICMASTER VS CLEAN)")
print("="*80)

# Check by variant group
for vg in ["Single", "Double", "Triple"]:
    sub = [r for r in results if r["variant_group"] == vg]
    mae_lin = np.mean([r["err_linear_sm"] for r in sub])
    mae_db = np.mean([r["err_db_sm"] for r in sub])
    mean_diff = np.mean([r["diff_linear_sm"] for r in sub])
    print(f"  Variant Group {vg:6} (N={len(sub):2}): Signed Diff = {mean_diff:+.5f} | MAE Linear = {mae_lin:.5f} | MAE dB = {mae_db:.3f} dB")

# Check by specific degradation presence
for grp in ["EQ", "Dynamics", "Reverb", "Amplitude", "Stereo"]:
    sub = [r for r in results if grp in r["degradation_groups"].split(";")]
    if sub:
        mae_lin = np.mean([r["err_linear_sm"] for r in sub])
        mae_db = np.mean([r["err_db_sm"] for r in sub])
        mean_diff = np.mean([r["diff_linear_sm"] for r in sub])
        print(f"  Degradation   {grp:8} (N={len(sub):2}): Signed Diff = {mean_diff:+.5f} | MAE Linear = {mae_lin:.5f} | MAE dB = {mae_db:.3f} dB")

# Overall RMS mean comparison
mean_c = np.mean([r["rms_clean_stereo"] for r in results])
mean_s = np.mean([r["rms_sm_stereo"] for r in results])
delta_mean = abs(mean_s - mean_c)
pct_rounded = 0.0024 / 0.2243 * 100
pct_exact = delta_mean / mean_c * 100
print("\n" + "="*80)
print("  GLOBAL MEAN RMS CHECK & PERCENTAGE CORRECTION")
print("="*80)
print(f"  Clean Ground Truth Mean RMS   : {mean_c:.6f}")
print(f"  SonicMaster Restored Mean RMS : {mean_s:.6f}")
print(f"  Delta Mean (|SM - Clean|)     : {delta_mean:.6f}")
print(f"  Exact Percentage Error        : {pct_exact:.4f}% ({delta_mean:.6f} / {mean_c:.6f})")
print(f"  Previously Rounded Ratio      : 0.0024 / 0.2243 = {pct_rounded:.4f}% (rounded to ~1.07%)")

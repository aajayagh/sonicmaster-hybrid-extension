import wave
import numpy as np
import csv
import math
import os

manifest_path = r'data\manifests\pilot_manifest.csv'
wav_dir = r'artifacts\04_pilot\pilot_outputs'
out_csv_path = r'artifacts\04_pilot\pilot_rescore_local_per_sample.csv'
out_summary_path = r'artifacts\04_pilot\pilot_rescore_local_summary.csv'

SR = 44100

def read_wav(path, mono=True):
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
        if mono:
            return np.mean(data, axis=1), framerate
        return data, framerate

# STFT helper
def stft_power(y, n_fft=2048, hop_length=512):
    # Hann window
    win = np.hanning(n_fft)
    num_frames = 1 + (len(y) - n_fft) // hop_length
    if num_frames <= 0:
        return np.zeros((n_fft // 2 + 1, 1), dtype=np.float32)
    frames = np.lib.stride_tricks.as_strided(
        y, shape=(num_frames, n_fft),
        strides=(y.strides[0] * hop_length, y.strides[0])
    )
    windowed = frames * win
    fft_res = np.fft.rfft(windowed, n=n_fft, axis=1) # shape (num_frames, n_fft // 2 + 1)
    mag = np.abs(fft_res.T) # shape (n_fft // 2 + 1, num_frames)
    return mag**2

def band_energy_ratio(y, sr, band_low, band_high, n_fft=2048, hop_length=512):
    S = stft_power(y, n_fft=n_fft, hop_length=hop_length)
    freqs = np.linspace(0, sr / 2, n_fft // 2 + 1)
    band = (freqs >= band_low) & (freqs < band_high)
    band_energy = np.sum(S[band, :])
    total_energy = np.sum(S)
    return float(band_energy / (total_energy + 1e-10))

def multiband_spectral_profile(y, sr, bands, n_fft=2048, hop_length=512):
    S = stft_power(y, n_fft=n_fft, hop_length=hop_length)
    freqs = np.linspace(0, sr / 2, n_fft // 2 + 1)
    profile = []
    for low, high in bands:
        band = (freqs >= low) & (freqs < high)
        energy = np.sum(S[band, :])
        profile.append(energy)
    profile = np.array(profile, dtype=np.float64)
    return profile / (np.sum(profile) + 1e-10)

def cosine_distance(u, v):
    norm_u = np.linalg.norm(u)
    norm_v = np.linalg.norm(v)
    if norm_u < 1e-10 or norm_v < 1e-10:
        return 0.0
    return float(1.0 - np.dot(u, v) / (norm_u * norm_v))

def euclidean_distance(u, v):
    return float(np.linalg.norm(u - v))

def modulation_spectrum_distance(x1, x2, fs=44100, n_fft=1024, hop_length=512, n_mod_bins=20):
    def get_mod_spec(x):
        # STFT
        win = np.hanning(n_fft)
        num_frames = 1 + (len(x) - n_fft) // hop_length
        frames = np.lib.stride_tricks.as_strided(
            x, shape=(num_frames, n_fft),
            strides=(x.strides[0] * hop_length, x.strides[0])
        )
        windowed = frames * win
        fft_res = np.fft.rfft(windowed, n=n_fft, axis=1)
        mag = np.abs(fft_res.T) # shape (freq_bins, frames)
        
        mod_spec = []
        for band in mag:
            envelope = band - np.mean(band)
            spec = np.abs(np.fft.fft(envelope))[:n_mod_bins]
            mod_spec.append(spec)
        mod_spec = np.array(mod_spec, dtype=np.float64)
        norm = np.linalg.norm(mod_spec)
        mod_spec /= (norm + 1e-10)
        return mod_spec.flatten()

    m1 = get_mod_spec(x1)
    m2 = get_mod_spec(x2)
    return euclidean_distance(m1, m2)

def dynamic_range_std(audio, frame_length=2048, hop_length=1024):
    num_frames = 1 + (len(audio) - frame_length) // hop_length
    if num_frames <= 0:
        return 0.0
    frames = np.lib.stride_tricks.as_strided(
        audio, shape=(num_frames, frame_length),
        strides=(audio.strides[0] * hop_length, audio.strides[0])
    )
    rms = np.sqrt(np.mean(frames**2, axis=1))
    return float(np.std(rms))

def spectral_flatness(y, sr, n_fft=2048, hop_length=512):
    S = stft_power(y, n_fft=n_fft, hop_length=hop_length)
    # Spectral flatness = geometric mean / arithmetic mean per frame
    # S shape: (freq_bins, time_frames)
    S = np.maximum(S, 1e-12)
    log_S = np.log(S)
    geom_mean = np.exp(np.mean(log_S, axis=0))
    arith_mean = np.mean(S, axis=0)
    flatness = geom_mean / (arith_mean + 1e-10)
    return float(np.mean(flatness))

def stereo_energy_ratio(y_stereo):
    if y_stereo.ndim != 2 or y_stereo.shape[1] != 2:
        return 0.0
    L = y_stereo[:, 0]
    R = y_stereo[:, 1]
    M = (L + R) / 2.0
    S = (L - R) / 2.0
    rms_M = np.sqrt(np.mean(M**2))
    rms_S = np.sqrt(np.mean(S**2))
    return float(rms_S / (rms_M + 1e-10))

def rms_energy(y):
    return float(np.sqrt(np.mean(y**2)))

# Load manifest
with open(manifest_path, 'r', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

print(f"Loaded {len(manifest_rows)} manifest entries.")

eq_bands = {
    "clarity": (4000, SR // 2),
    "bright":  (6000, SR // 2),
    "dark":    (6000, SR // 2),
    "airy":    (10000, SR // 2),
    "warm":    (20, 400),
    "boom":    (20, 150),
    "mud":     (200, 500),
    "vocal":   (350, 3500)
}

spectral_9_bands = [
    (20, 60), (60, 250), (250, 500), (500, 2000),
    (2000, 4000), (4000, 6000), (6000, 10000),
    (10000, 16000), (16000, 20000)
]

per_sample_results = []

for r in manifest_rows:
    sid = r['sample_id']
    specs = [s.strip() for s in r['degradations_specifics'].split(';') if s.strip()]
    
    clean_mono, _ = read_wav(os.path.join(wav_dir, f"{sid}_clean.wav"), mono=True)
    inp_mono, _ = read_wav(os.path.join(wav_dir, f"{sid}_input.wav"), mono=True)
    vae_mono, _ = read_wav(os.path.join(wav_dir, f"{sid}_vae.wav"), mono=True)
    sm_mono, _ = read_wav(os.path.join(wav_dir, f"{sid}_sonicmaster.wav"), mono=True)
    
    clean_stereo, _ = read_wav(os.path.join(wav_dir, f"{sid}_clean.wav"), mono=False)
    inp_stereo, _ = read_wav(os.path.join(wav_dir, f"{sid}_input.wav"), mono=False)
    vae_stereo, _ = read_wav(os.path.join(wav_dir, f"{sid}_vae.wav"), mono=False)
    sm_stereo, _ = read_wav(os.path.join(wav_dir, f"{sid}_sonicmaster.wav"), mono=False)
    
    # Common length
    min_len = min(len(clean_mono), len(inp_mono), len(vae_mono), len(sm_mono))
    clean_mono = clean_mono[:min_len]
    inp_mono = inp_mono[:min_len]
    vae_mono = vae_mono[:min_len]
    sm_mono = sm_mono[:min_len]
    
    clean_stereo = clean_stereo[:min_len]
    inp_stereo = inp_stereo[:min_len]
    vae_stereo = vae_stereo[:min_len]
    sm_stereo = sm_stereo[:min_len]
    
    row_data = {
        "sample_id": sid,
        "source_id": r['source_id'],
        "variant_group": r['degradation_group'],
        "degradation_groups": r['degradations'],
        "degradation_specifics": r['degradations_specifics'],
        "hidden_clipping": r['hidden_clipping']
    }
    
    # Evaluate each specific degradation
    for spec in specs:
        if spec in eq_bands:
            low, high = eq_bands[spec]
            r_c = band_energy_ratio(clean_mono, SR, low, high)
            r_i = band_energy_ratio(inp_mono, SR, low, high)
            r_v = band_energy_ratio(vae_mono, SR, low, high)
            r_s = band_energy_ratio(sm_mono, SR, low, high)
            row_data[f"eq_energy_clean_{spec}"] = r_c
            row_data[f"eq_energy_err_inp_{spec}"] = abs(r_c - r_i)
            row_data[f"eq_energy_err_vae_{spec}"] = abs(r_c - r_v)
            row_data[f"eq_energy_err_sm_{spec}"] = abs(r_c - r_s)
            
        elif spec in ["mic", "xband"]:
            p_c = multiband_spectral_profile(clean_mono, SR, spectral_9_bands)
            p_i = multiband_spectral_profile(inp_mono, SR, spectral_9_bands)
            p_v = multiband_spectral_profile(vae_mono, SR, spectral_9_bands)
            p_s = multiband_spectral_profile(sm_mono, SR, spectral_9_bands)
            row_data[f"cos_dist_inp_{spec}"] = cosine_distance(p_c, p_i)
            row_data[f"cos_dist_vae_{spec}"] = cosine_distance(p_c, p_v)
            row_data[f"cos_dist_sm_{spec}"] = cosine_distance(p_c, p_s)
            
        elif spec in ["small", "big", "mix", "real"]:
            msd_i = modulation_spectrum_distance(clean_mono, inp_mono, fs=SR)
            msd_v = modulation_spectrum_distance(clean_mono, vae_mono, fs=SR)
            msd_s = modulation_spectrum_distance(clean_mono, sm_mono, fs=SR)
            row_data[f"msd_inp_{spec}"] = msd_i
            row_data[f"msd_vae_{spec}"] = msd_v
            row_data[f"msd_sm_{spec}"] = msd_s
            
        elif spec == "comp":
            d_c = dynamic_range_std(clean_mono)
            d_i = dynamic_range_std(inp_mono)
            d_v = dynamic_range_std(vae_mono)
            d_s = dynamic_range_std(sm_mono)
            row_data["comp_err_inp"] = abs(d_c - d_i)
            row_data["comp_err_vae"] = abs(d_c - d_v)
            row_data["comp_err_sm"] = abs(d_c - d_s)
            
        elif spec == "clip":
            sf_c = spectral_flatness(clean_mono, SR)
            sf_i = spectral_flatness(inp_mono, SR)
            sf_v = spectral_flatness(vae_mono, SR)
            sf_s = spectral_flatness(sm_mono, SR)
            row_data["clip_err_inp_x1000"] = abs(sf_c - sf_i) * 1000.0
            row_data["clip_err_vae_x1000"] = abs(sf_c - sf_v) * 1000.0
            row_data["clip_err_sm_x1000"] = abs(sf_c - sf_s) * 1000.0
            
        elif spec == "volume":
            rms_c = rms_energy(clean_mono)
            rms_i = rms_energy(inp_mono)
            rms_v = rms_energy(vae_mono)
            rms_s = rms_energy(sm_mono)
            row_data["vol_err_inp"] = abs(rms_c - rms_i)
            row_data["vol_err_vae"] = abs(rms_c - rms_v)
            row_data["vol_err_sm"] = abs(rms_c - rms_s)
            
        elif spec == "stereo":
            ser_c = stereo_energy_ratio(clean_stereo)
            ser_i = stereo_energy_ratio(inp_stereo)
            ser_v = stereo_energy_ratio(vae_stereo)
            ser_s = stereo_energy_ratio(sm_stereo)
            row_data["ser_err_inp"] = abs(ser_c - ser_i)
            row_data["ser_err_vae"] = abs(ser_c - ser_v)
            row_data["ser_err_sm"] = abs(ser_c - ser_s)
            
    per_sample_results.append(row_data)

# Save per-sample CSV
all_keys = set()
for r in per_sample_results:
    all_keys.update(r.keys())
fieldnames = ["sample_id", "source_id", "variant_group", "degradation_groups", "degradation_specifics", "hidden_clipping"] + sorted([k for k in all_keys if k not in ["sample_id", "source_id", "variant_group", "degradation_groups", "degradation_specifics", "hidden_clipping"]])

with open(out_csv_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(per_sample_results)

print(f"Saved per-sample rescore to {out_csv_path}")

# Now aggregate Table 1 and Table 2 rows
summary_rows = []

# Table 1 attributes
t1_attrs = [
    ("clarity", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("boom", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("airy", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("bright", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("dark", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("mud", "EQ Energy Ratio Error (muddy)", "eq_energy_err_"),
    ("warm", "EQ Energy Ratio Error", "eq_energy_err_"),
    ("vocal", "EQ Energy Ratio Error (vocals)", "eq_energy_err_"),
    ("mic", "Cosine Distance (9 bands)", "cos_dist_"),
    ("xband", "Cosine Distance (9 bands)", "cos_dist_")
]

# Paper references for Table 1 (SonicMaster Large Snippet)
paper_t1 = {
    "clarity": 0.0163, "boom": 0.0142, "airy": 0.0076, "bright": 0.0141,
    "dark": 0.0152, "mud": 0.0135, "warm": 0.0121, "vocal": 0.0210,
    "mic": 0.0088, "xband": 0.0358
}

paper_t2 = {
    "comp": 0.0142, "punch": 0.0185, "small": 0.2842, "big": 0.2915,
    "mix": 0.3120, "real": 0.3205, "clip": 1.506, "volume": 0.0156, "stereo": 0.1058
}

for attr, metric_desc, prefix in t1_attrs:
    matching = [r for r in per_sample_results if f"{prefix}sm_{attr}" in r]
    sids = [r["sample_id"] for r in matching]
    sources = set(r["source_id"] for r in matching)
    n = len(matching)
    
    if n > 0:
        val_i = float(np.mean([r[f"{prefix}inp_{attr}"] for r in matching]))
        val_v = float(np.mean([r[f"{prefix}vae_{attr}"] for r in matching]))
        val_s = float(np.mean([r[f"{prefix}sm_{attr}"] for r in matching]))
    else:
        val_i, val_v, val_s = None, None, None
        
    summary_rows.append({
        "table": "Table 1 (EQ)",
        "attribute": attr,
        "metric_description": metric_desc,
        "N_samples": n,
        "N_sources": len(sources),
        "sample_ids": ";".join(sids) if sids else "NONE",
        "filter_rule": f"'{attr}' in degradations_specifics",
        "aggregation": "mean absolute error",
        "input_measured": f"{val_i:.4f}" if val_i is not None else "N/A (N=0)",
        "vae_measured": f"{val_v:.4f}" if val_v is not None else "N/A (N=0)",
        "sonicmaster_measured": f"{val_s:.4f}" if val_s is not None else "N/A (N=0)",
        "paper_sonicmaster_ref": f"{paper_t1.get(attr, 'N/A')}"
    })

# Table 2 attributes
t2_attrs = [
    ("comp", "Dynamics Dynamic Range Std Error", "comp_err_"),
    ("punch", "Dynamics Transient Strength Error", "punch_err_"),
    ("small", "Reverb Mod. Spectrum Distance", "msd_"),
    ("big", "Reverb Mod. Spectrum Distance", "msd_"),
    ("mix", "Reverb Mod. Spectrum Distance", "msd_"),
    ("real", "Reverb Mod. Spectrum Distance", "msd_"),
    ("clip", "Clipping Spectral Flatness Error (x1000)", "clip_err_"),
    ("volume", "Amplitude RMS Error", "vol_err_"),
    ("stereo", "Stereo Energy Ratio Error", "ser_err_")
]

for attr, metric_desc, prefix in t2_attrs:
    if attr in ["small", "big", "mix", "real"]:
        key_sm = f"{prefix}sm_{attr}"
        key_inp = f"{prefix}inp_{attr}"
        key_vae = f"{prefix}vae_{attr}"
    elif attr == "clip":
        key_sm = "clip_err_sm_x1000"
        key_inp = "clip_err_inp_x1000"
        key_vae = "clip_err_vae_x1000"
    elif attr == "comp":
        key_sm = "comp_err_sm"
        key_inp = "comp_err_inp"
        key_vae = "comp_err_vae"
    elif attr == "punch":
        key_sm = "punch_err_sm"
        key_inp = "punch_err_inp"
        key_vae = "punch_err_vae"
    elif attr == "volume":
        key_sm = "vol_err_sm"
        key_inp = "vol_err_inp"
        key_vae = "vol_err_vae"
    elif attr == "stereo":
        key_sm = "ser_err_sm"
        key_inp = "ser_err_inp"
        key_vae = "ser_err_vae"
        
    matching = [r for r in per_sample_results if key_sm in r]
    sids = [r["sample_id"] for r in matching]
    sources = set(r["source_id"] for r in matching)
    n = len(matching)
    
    if n > 0:
        val_i = float(np.mean([r[key_inp] for r in matching]))
        val_v = float(np.mean([r[key_vae] for r in matching]))
        val_s = float(np.mean([r[key_sm] for r in matching]))
    else:
        val_i, val_v, val_s = None, None, None
        
    summary_rows.append({
        "table": "Table 2 (Dynamics/Reverb/Amp/Stereo)",
        "attribute": attr,
        "metric_description": metric_desc,
        "N_samples": n,
        "N_sources": len(sources),
        "sample_ids": ";".join(sids) if sids else "NONE",
        "filter_rule": f"'{attr}' in degradations_specifics",
        "aggregation": "mean absolute error",
        "input_measured": f"{val_i:.4f}" if val_i is not None else "N/A (N=0)",
        "vae_measured": f"{val_v:.4f}" if val_v is not None else "N/A (N=0)",
        "sonicmaster_measured": f"{val_s:.4f}" if val_s is not None else "N/A (N=0)",
        "paper_sonicmaster_ref": f"{paper_t2.get(attr, 'N/A')}"
    })

# Save summary CSV
sum_fieldnames = list(summary_rows[0].keys())
with open(out_summary_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=sum_fieldnames)
    writer.writeheader()
    writer.writerows(summary_rows)

print(f"Saved summary rescore table to {out_summary_path}")

print("\n" + "="*100)
print(f"{'Table':<16} | {'Attribute':<8} | {'N':<3} | {'Input':<10} | {'VAE':<10} | {'SonicMaster':<12} | {'Paper Ref':<10} | {'Sample IDs'}")
print("="*100)
for r in summary_rows:
    print(f"{r['table'][:16]:<16} | {r['attribute']:<8} | {r['N_samples']:<3} | {r['input_measured']:<10} | {r['vae_measured']:<10} | {r['sonicmaster_measured']:<12} | {r['paper_sonicmaster_ref']:<10} | {r['sample_ids'][:35]}")

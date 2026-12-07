import wave
import numpy as np
import os
import math

samples = [
    {
        "id": "1115233_deg2",
        "clean": r"SonicMaster\samples\origs\1115233.wav",
        "degraded": r"SonicMaster\samples\inputs\1115233_deg2.wav",
        "author": r"SonicMaster\samples\infer\1115233_deg2_infer.wav",
        "repro": r"artifacts\02_smoke\smoke_outputs\1115233_deg2_repro.wav"
    },
    {
        "id": "1464612_deg1",
        "clean": r"SonicMaster\samples\origs\1464612.wav",
        "degraded": r"SonicMaster\samples\inputs\1464612_deg1.wav",
        "author": r"SonicMaster\samples\infer\1464612_deg1_infer.wav",
        "repro": r"artifacts\02_smoke\smoke_outputs\1464612_deg1_repro.wav"
    }
]

def read_wav_info(path):
    with wave.open(path, 'rb') as w:
        n_channels = w.getnchannels()
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        n_frames = w.getnframes()
        raw_bytes = w.readframes(n_frames)
        
        if sampwidth == 2:
            data = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        elif sampwidth == 4:
            data = np.frombuffer(raw_bytes, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            raise ValueError(f"Unsupported sampwidth: {sampwidth}")
            
        data = data.reshape(-1, n_channels)
        duration = n_frames / framerate
        return data, framerate, duration

print("================================================================================")
print("  IN-DEPTH AUDIO ANALYSIS: REPRO VS AUTHOR INFER VS DEGRADED VS CLEAN          ")
print("================================================================================")

for s in samples:
    sid = s["id"]
    print(f"\n>>> ANALYZING SAMPLE: {sid} <<<")
    
    d_clean, sr_c, dur_c = read_wav_info(s["clean"])
    d_deg, sr_d, dur_d = read_wav_info(s["degraded"])
    d_auth, sr_a, dur_a = read_wav_info(s["author"])
    d_rep, sr_r, dur_r = read_wav_info(s["repro"])
    
    print(f"Durations (s): Clean={dur_c:.2f}, Degraded={dur_d:.2f}, Author={dur_a:.2f}, Repro={dur_r:.2f}")
    print(f"Sample rates : Clean={sr_c}, Degraded={sr_d}, Author={sr_a}, Repro={sr_r}")
    print(f"Shapes       : Clean={d_clean.shape}, Degraded={d_deg.shape}, Author={d_auth.shape}, Repro={d_rep.shape}")
    
    # Trim to common length for direct metric comparison
    min_len = min(len(d_clean), len(d_deg), len(d_auth), len(d_rep))
    c = d_clean[:min_len]
    deg = d_deg[:min_len]
    auth = d_auth[:min_len]
    rep = d_rep[:min_len]
    
    def get_stats(arr):
        rms_l = math.sqrt(np.mean(arr[:, 0]**2))
        rms_r = math.sqrt(np.mean(arr[:, 1]**2)) if arr.shape[1] > 1 else rms_l
        rms_total = math.sqrt(np.mean(arr**2))
        peak_l = np.max(np.abs(arr[:, 0]))
        peak_r = np.max(np.abs(arr[:, 1])) if arr.shape[1] > 1 else peak_l
        peak_total = np.max(np.abs(arr))
        return {
            "rms_l": rms_l, "rms_r": rms_r, "rms": rms_total,
            "peak_l": peak_l, "peak_r": peak_r, "peak": peak_total
        }
    
    st_clean = get_stats(c)
    st_deg = get_stats(deg)
    st_auth = get_stats(auth)
    st_rep = get_stats(rep)
    
    print("\n[RMS & PEAK STATISTICS]")
    print(f"  Clean        -> RMS: {st_clean['rms']:.5f} (L:{st_clean['rms_l']:.5f}, R:{st_clean['rms_r']:.5f}) | Peak: {st_clean['peak']:.4f}")
    print(f"  Degraded     -> RMS: {st_deg['rms']:.5f} (L:{st_deg['rms_l']:.5f}, R:{st_deg['rms_r']:.5f}) | Peak: {st_deg['peak']:.4f}")
    print(f"  Author Infer -> RMS: {st_auth['rms']:.5f} (L:{st_auth['rms_l']:.5f}, R:{st_auth['rms_r']:.5f}) | Peak: {st_auth['peak']:.4f}")
    print(f"  Repro Infer  -> RMS: {st_rep['rms']:.5f} (L:{st_rep['rms_l']:.5f}, R:{st_rep['rms_r']:.5f}) | Peak: {st_rep['peak']:.4f}")
    
    ratio_auth_rep = st_auth['rms'] / st_rep['rms']
    db_diff = 20 * math.log10(ratio_auth_rep)
    print(f"\n[DISCREPANCY]")
    print(f"  Ratio RMS(Author) / RMS(Repro): {ratio_auth_rep:.4f}x ({db_diff:+.2f} dB)")
    
    # Compare with clean
    db_clean_rep = 20 * math.log10(st_rep['rms'] / st_clean['rms'])
    db_clean_auth = 20 * math.log10(st_auth['rms'] / st_clean['rms'])
    print(f"  RMS(Repro)  vs Clean: {db_clean_rep:+.2f} dB")
    print(f"  RMS(Author) vs Clean: {db_clean_auth:+.2f} dB")
    
    # Waveform correlation
    corr_l = np.corrcoef(rep[:, 0], auth[:, 0])[0, 1]
    corr_r = np.corrcoef(rep[:, 1], auth[:, 1])[0, 1]
    print(f"\n[CORRELATION REPRO VS AUTHOR]")
    print(f"  Left channel corr : {corr_l:.4f}")
    print(f"  Right channel corr: {corr_r:.4f}")
    
    # Cross correlation check for lag
    xcorr = np.correlate(rep[:44100*5, 0], auth[:44100*5, 0], mode='full')
    lag = np.argmax(xcorr) - (44100*5 - 1)
    print(f"  Estimated sample lag (first 5s): {lag} samples ({lag/sr_r*1000:.2f} ms)")

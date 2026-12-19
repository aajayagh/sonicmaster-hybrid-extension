> Historical D028-only quick start. For the expanded D01–D028 snapshot see [the main README](../README.md). All commands assume the repository root. The original D028-only inventory is retained below.

# SonicMaster research — collaborator handoff (D028)

**Private collaboration snapshot**, 2026-12-19. This is an integration research package, not a final paper or an officially released checkpoint. No third-party base model blobs, music/audio dataset, raw listening samples, tokens or account credentials are intentionally included. Verify redistribution rights/attribution before making it public or inviting collaborators.

## Quick start: strongest verified Hybrid baseline

- **EQ_M2**: the frozen EQ32 + EQ_TF32 50/50 waveform blend, then the M2 learned DSP controller. D028 short validation: mean gain 17.05%, median 13.35%, beats SM Generic on 10/19 degradation proxies.
- **EQ_M2_HALF**: pre-calibration selected D028A/B/D candidate.
- **EQ_M2_FULLTRACK**: uses the same operations over the complete input rather than per-window mastering. On D028E (48 x 90 seconds): NMSE 0.4095, MR-STFT 0.5680, LSD 5.9958, Mel-SSIM 0.8107, PQ 7.5007, FAD-CLAP 0.1301.

These are validation or diagnostic cohorts; not official-paper metric parity or independent reserved test. In particular, D028E perceptual scoring used the central 10-second excerpt. The 19 metrics implemented in the notebooks are study-defined proxies unless explicitly demonstrated otherwise. Listener judgments remain separate.

Install dependencies in a clean Python 3.11+ environment (choose PyTorch distribution suitable for CPU or CUDA). The extracted module has same function bodies and exact weights as the original D028E worker; it has NOT been executed end-to-end in the preparation environment (PyTorch unavailable). Treat it as an integration adapter; compare waveform parity against the original worker before making a new scientific claim.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
python -m pip install -r requirements-inference.txt
python verify_release.py
```

```python
import soundfile as sf
from src import eq_m2
x, sr = sf.read("input.wav", dtype="float32", always_2d=True)
# Must be actual stereo, >=1 s, 44.1 kHz. Resample explicitly outside this API.
eq_m2.configure(device="cpu") # or "cuda:0"
y = eq_m2.restore(x.T, method="EQ_M2_FULLTRACK", sample_rate=sr)
sf.write("restored.wav", y.T, sr, subtype="FLOAT")
```

Signal is not peak-normalized after inference. FLOAT WAV preserves the output without silently clipping PCM; inspect delivery true peak and loudness separately. Available methods: EQ32, EQ_TF32, EQ_BLEND, M2, EQ_M2, EQ_M2_HALF, EQ_M2_FULLTRACK, EQ_M2_HALF_FULLTRACK. In this API EQ_M2 and FULLTRACK both act on the supplied waveform; for the original windowed 90-second comparison use the D028E notebook. Large tracks may require significant CPU RAM/VRAM. The reusable module intentionally avoids requiring SM, KVAE, a ResearchBank or the paper benchmark data.

## Contents

| Directory | Purpose |
|---|---|
| src/ | Lightweight importable EQ/M2 inference adapter (same frozen equations). |
| weights/ | Exact original EQ, M2, R3_WAVE, KVAE_ONLY_ADAPTER, RESIDUAL_FLOW and R9_ONLY_MULTI; checksums and frozen WRP coefficients. |
| workers/ | Decoded D028A/B/C/D/E/F worker source, not an importable API; original notebook control flow is retained. |
| notebooks/D028A/ | Five full dual-GPU shards + merger. |
| notebooks/D028BCD/ | D028B/C/D output-resume versions, compact. |
| notebooks/D028EF/ | D028E/F stable staggered dual-GPU launch. |
| notebooks/training_and_prior/ | EQ/M2 training, specialist training, WRP training, earlier hybrid/DSP and D026 benchmark notebooks. |
| notebooks/historical/ | Other locally available D0–D025 research notebooks, stripped of execution outputs. |
| plans/, patches/ | Benchmark plans and launcher fixes. |
| reports/ | Verified D028A–F aggregate tables/status only. No raw audio, full per-case records or embeddings. |

Some historical notebooks predate the latest fixes; they are preserved for reference and do not constitute a tested current release. Use the D028 folder for the latest reproduced pipeline. B/C/D output-resume notebooks require saved outputs by default; for an intentional fresh run set REQUIRE_OUTPUT_RESUME=False. E/F use stable launch with fresh run allowed. FULL is default; notebooks expect Kaggle T4 x2 and original datasets. Do not use reserved test to select a method; validation has already been inspected.

### Exact implementation entry points (workers/D028E_worker.py and other workers)

- EQ: EQNet, eq_predict, d028_eq, eq_blend.
- M2: MasterNet, router_features (99 waveform features), dsp_controls (7 outputs), d028_master, d028_level.
- WRP: Adapter, predict, codec_candidates, bands, WRP_FROZEN.
- Room/clip: ClipExpert, RoomExpert, specialist_clip, specialist_room, blind_pool, checkpoint_bundle.
- Fusion: integrated (D028A), new_methods (D028B/C/D/F), new_long (D028E), ola90.
- Report metrics and input/output verification: profile19, errors19, measure.

M2's seven controls are overall gain, slow-envelope shaping, transient modulation, side-channel gain and low/mid/high spectral gains. EQ uses 32 log-frequency bands, FFT 4096/hop 1024. EQ_TF32 has time-varying smoothed observed features; EQ32 has global features. The name router_features is inherited; the EQ/M2 API does not select task experts.

### Missing / external dependencies (important)

**D025CL1 and D025R1 original expert_weights.pt files are NOT in this package.** Their reports and training notebooks are here, but original binary weights could not be recovered from available files. Obtain both original checkpoint folders from the Kaggle Checkpoints_2 dataset owner. Preserve each folder and all five required files (expert_weights.pt, expert_lock.json, training_protocol.json, split_protocol.json, data_identity.json). Do not use the included metadata folders as completed checkpoint bundles. D025CL1 calibration lock: MASKED_TCN alpha=1.0; D025R1: WPE_LONG alpha=0.25. Some Room paths use WPE rather than a learned network but the original benchmark loader still verifies both bundles.

For original D028 benchmarks also attach:
- Original Restoration64 dataset (manifest, metadata/evaluation case plan, audio); ResearchBank COMPLETE and pinned runtime/weights.
- Original B19 and B20 policy reports or verified extracted policy. The exact paths and identities are enforced by notebook preflight; D028 does not automatically reproduce them from this package.
- Aachen AIR measured RIR v1.4 (original archive or extracted MAT); download only where permitted.
- The WRP files from weights/ (automatically found by exact names and SHA-256; preserve all manifest checks).
- Third-party base model access: SonicMaster, Stable Audio Open, KVAE, FLAN-T5, CLAP, perceptual scoring models. Use upstream/pinned revisions from worker and bank; agree to applicable licenses/terms independently. Do not republish gated weights or a dataset without permission.

For collaboration, the preferred starting point is the standalone EQ/M2 API, then integrate donor residuals in separate modules. Preserve signed original/checksum identity, use clean/mixed/longform cohorts, compare against matched SM, and test the fixed locked method on untouched data. No automatic dataset/HF commits are required by the standalone inference module.

## GitHub handoff

This package is prepared locally; no GitHub repository was created or pushed by the assistant. Use a new, empty private repository, or a new branch after reviewing an existing repository. Review **all** code, third-party license obligations, and privacy before publishing. If you use GitHub Desktop, extract the ZIP and select the extracted directory as a local repository, then Publish repository (keep private).

CLI example for a NEW empty private GitHub repository you own (replace URL yourself; do not share a login token in chat):
```bash
git init -b main
git add .
git commit -m "Add D028 research candidate integration snapshot"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Authenticate through your usual trusted GitHub login flow. Collaborators may clone the private repo once you grant them access. This ZIP intentionally has no .git history. All files are small enough for ordinary Git; future large checkpoints may need Git LFS or approved artifact hosting.

## Validation scope

- Original six checkpoint byte hashes independently matched D028 pinned hashes; EQ/M2 also matched original D025EQ1/D025M1 report archive bytes.
- Decoded worker source checked against the embedded digest where supplied; Python sources compile.
- Original D028A–F report archives passed CRC and all declared member SHA-256 checks; only selected aggregate files were copied.
- 99-feature extraction smoke-tested on synthetic stereo and silence.
- Common literal credential pattern scan passed; this is not a comprehensive secret or license review.
- No full GPU inference / waveform parity test for the newly factored importable adapter, no Kaggle access, no GitHub push.

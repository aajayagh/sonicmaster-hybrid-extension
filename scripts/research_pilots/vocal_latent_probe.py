"""Compare flow latents with encoder latents on two labeled vocal cases."""
import hashlib
import json
import math

from vocal_bypass import *

DEST = Path("outputs/vocal_clean_vae_diagnostic")
RATE = 44100


def compare(a, b):
    a, b = a.astype("float64"), b.astype("float64")
    return float(np.linalg.norm(a - b) / np.linalg.norm(b))


@torch.inference_mode()
def probe():
    torch.set_num_threads(4)
    vae_path = Path("tmp/decoder_assets")
    vae = AutoencoderOobleck.from_pretrained(vae_path, local_files_only=True).eval()
    hop = math.prod(vae.config.downsampling_ratios)
    probes = json.loads((DEST / "manifest.json").read_text(encoding="utf8"))["records"][:2]
    inventory = {r["sample_id"]: r for r in json.loads(
        Path("artifacts/15_audio_triage_20261111/inventory.json").read_text(encoding="utf8"))}
    inputs = []
    for rec in probes:
        sample = inventory[rec["id"]]
        latents = {}
        for branch in ("clean", "input"):
            entry = sample["assets"][branch]
            with open(entry["path"], "rb") as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == entry["sha256"]
            audio, sr = sf.read(entry["path"], dtype="float32", always_2d=True)
            assert sr == RATE and audio.shape == (30 * RATE, 2)
            latents[branch] = vae.encode(torch.from_numpy(audio.T.copy())[None]).latent_dist.mode()
        inputs.append((rec, sample, latents))
        print("Encoded", rec["id"], flush=True)

    text_dir = ASSETS / "text"
    config = yaml.safe_load(Path("SonicMaster/configs/tangoflux_config.yaml").read_text())
    with init_empty_weights(), patch.object(T5EncoderModel, "from_pretrained",
            side_effect=lambda *a, **k:T5EncoderModel(T5Config.from_pretrained(text_dir))):
        model = TangoFlux(config["model"], text_encoder_dir=str(text_dir))
    weights = ASSETS / "sonicmaster.safetensors"
    with weights.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == "d6af20753f79824321b62a797780ff04ff277590804793f56bd83a2f3b7a5ed4"
    state = load_file(str(weights))
    state["text_encoder.encoder.embed_tokens.weight"] = state["text_encoder.shared.weight"]
    model.load_state_dict(state, strict=True, assign=True)
    model.eval()
    results = []
    for rec, sample, z in inputs:
        pred = model.inference_flow(z["input"].transpose(1, 2), sample["prompt"],
                                    num_inference_steps=10, guidance_scale=1.,
                                    duration=30, seed=0, solver="Euler").transpose(1, 2)
        z["flow"] = pred
        start = round(rec["start_s"] * RATE)
        stop = start + 6 * RATE
        frame_range = slice(start // hop, math.ceil(stop / hop))
        row = {"id":rec["id"], "start_s":rec["start_s"], "n_latent_frames":frame_range.stop-frame_range.start}
        for branch in ("clean", "input", "flow"):
            lat = z[branch]
            window = lat[0, :, frame_range].numpy().astype("float64")
            row[branch] = {"mean_per_channel":window.mean(1).tolist(),
                           "std_per_channel":window.std(1).tolist()}
            dec = vae.decode(lat).sample
            again = vae.decode(vae.encode(dec).latent_dist.mode()).sample
            original = dec[0, :, start:stop].T.numpy()
            roundtrip = again[0, :, start:stop].T.numpy()
            assert original.shape == roundtrip.shape == (6 * RATE, 2)
            assert np.isfinite(original).all() and np.isfinite(roundtrip).all()
            row[branch]["cycle_relative_rms_error"] = compare(roundtrip, original)
            if branch == "flow":
                entry = sample["assets"]["sonicmaster"]
                with open(entry["path"], "rb") as f:
                    assert hashlib.file_digest(f, "sha256").hexdigest() == entry["sha256"]
                saved, sr = sf.read(entry["path"], start=start, frames=stop-start, dtype="float32", always_2d=True)
                assert sr == RATE
                row[branch]["vs_archived_output_relative_rms_error"] = compare(np.clip(original,-1,1),saved)
        a = np.array(row["clean"]["std_per_channel"])
        b = np.array(row["flow"]["std_per_channel"])
        row["median_flow_over_clean_std"] = float(np.median(b / np.maximum(a, 1e-12)))
        results.append(row)
        (DEST / "latent_probe.json").write_text(json.dumps(results, indent=2), encoding="utf8")
        print(row["id"], row["median_flow_over_clean_std"],
              [row[b]["cycle_relative_rms_error"] for b in ("clean", "input", "flow")],
              row["flow"]["vs_archived_output_relative_rms_error"], flush=True)


if __name__ == "__main__":
    probe()

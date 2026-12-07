"""A fixed-latent, decoder-head-only pilot. Run from the project root."""
import argparse
import hashlib
import io
import json
import random
from pathlib import Path

import pyarrow.parquet as pq
import soundfile as sf
import torch
import torch.nn.functional as F
from diffusers import AutoencoderOobleck


ASSETS = Path("tmp/decoder_assets")
SR = 44100
HOP = 2048
SEED = 413


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match-rms-loss", action="store_true")
    parser.add_argument("--last-block", action="store_true", help="Train the final upsampling block and output convolution with RMS-matched loss.")
    args = parser.parse_args()
    match_rms = args.match_rms_loss or args.last_block
    OUT = Path("outputs/decoder_head_pilot_rms" if match_rms else "outputs/decoder_head_pilot")
    if args.last_block:
        OUT = Path("outputs/decoder_last_block_rms")
    OUT.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    provenance = json.loads((ASSETS / "provenance.json").read_text())
    for entry in provenance["assets"]:
        with (ASSETS / entry["file"]).open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == entry["sha256"]
    vae = AutoencoderOobleck.from_pretrained(ASSETS, local_files_only=True).eval()
    vae.requires_grad_(False)
    head = vae.decoder.conv2
    head.requires_grad_(True)
    tail = head
    capture_at = head
    margin = 2 * HOP
    if args.last_block:
        capture_at = vae.decoder.block[-1]
        capture_at.requires_grad_(True)
        tail = torch.nn.Sequential(capture_at, vae.decoder.snake1, head)
    train, test, manifest = [], [], []

    def example(audio, sid, offset, hops, split):
        # Encode with context and discard edges from both features and targets.
        start = int(offset * SR)
        x = torch.from_numpy(audio[start:start + hops * HOP].T.copy())[None]
        assert x.shape == (1, 2, hops * HOP)
        features = []
        hook = capture_at.register_forward_pre_hook(lambda module, args: features.append(args[0]))
        try:
            with torch.no_grad():
                z = vae.encode(x).latent_dist.mode()
                old = vae.decode(z).sample
        finally:
            hook.remove()
        with torch.no_grad():
            assert torch.equal(tail(features[0]), old)
        # Three samples on either side give the output convolution its full context.
        feature = features[0] if args.last_block else features[0][:, :, margin-3:-margin+3].clone()
        target = x[:, :, margin:-margin].contiguous()
        (train if split == "train" else test).append((sid, feature, target))
        manifest.append(dict(source=sid, split=split, start_sample=start+margin,
                             samples=target.shape[-1]))

    for path in sorted(Path("artifacts/14_run7000/local_stage_cache").glob("*.parquet")):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=1, columns=["id","meta","gt_flac"]):
            row = batch.to_pylist()[0]
            meta = json.loads(row["meta"])
            if not row["id"].endswith("_deg1") or meta["vocalinstrumental"] != "vocal":
                continue
            split = meta["split"]
            if split not in ("train", "test"):
                continue
            audio, rate = sf.read(io.BytesIO(row["gt_flac"]), dtype="float32", always_2d=True)
            assert rate == SR
            for offset in ([5, 17] if split == "train" else [8]):
                example(audio, str(meta["source_id"]), offset, 20 if split == "train" else 64, split)
    for filename in ["1283374_deg2_clean", "1283374_deg2_input"]:
        path = Path("outputs/audio_visual_review_10_20261110/audio") / (filename + ".wav")
        audio, rate = sf.read(path, dtype="float32", always_2d=True)
        assert rate == SR
        example(audio, filename, 0, 128, "diagnostic")
    assert train and test
    assert {x[0].split("_")[0] for x in train}.isdisjoint(x[0].split("_")[0] for x in test)
    (OUT/"manifest.json").write_text(json.dumps(manifest, indent=2))
    print("cached", len(train), len(test), flush=True)

    windows = {n:torch.hann_window(n) for n in (512,2048)}

    def scores(y, x):
        spectral = []
        for n, window in windows.items():
            def magnitude(a):
                return torch.stft(a[0], n, n//4, window=window, return_complex=True).abs()
            spectral.append(F.l1_loss(torch.log1p(magnitude(y)), torch.log1p(magnitude(x))))
        return torch.stack(spectral).mean(), F.l1_loss(y,x)

    def predict(feature):
        trim = margin if args.last_block else 3
        return tail(feature)[:, :, trim:-trim]

    def evaluate():
        with torch.no_grad():
            return {sid: (y, [s.item() for s in scores(y,x)]) for sid,h,x in test
                    for y in [predict(h).detach().clone()]}

    before = evaluate()
    trainable = [p for p in tail.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=0.0001, weight_decay=0)
    order = list(range(len(train)))
    rng = random.Random(SEED)
    for epoch in range(3):
        rng.shuffle(order)
        for i in order:
            _, h, x = train[i]
            predicted = predict(h)
            if match_rms:
                predicted = predicted * (x.norm() / predicted.norm().clamp_min(1e-8))
            spec, wav = scores(predicted,x)
            loss = spec + wav
            assert torch.isfinite(loss)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        print("epoch", epoch+1, flush=True)
    after = evaluate()
    results = {}
    html = ['<meta charset="utf-8"><h1>Decoder-only · nghe A/B</h1><p>Nghe cùng vị trí. Chọn bản ít tiếng kim loại hơn, hoặc ghi ngang nhau.</p>']
    keys = {}
    if match_rms:
        rng = random.Random(SEED + (2 if args.last_block else 1))
    for sid, _, x in test:
        y0, s0 = before[sid]
        y1, s1 = after[sid]
        results[sid] = dict(before=s0, after=s1)
        choices = ["original","tuned"]
        rng.shuffle(choices)
        keys[sid] = dict(zip("AB",choices))
        tracks = {"ref":x,"original":y0,"tuned":y1}
        rms = lambda a: a.square().mean().sqrt().clamp_min(1e-8)
        tracks = {k:v * (rms(x)/rms(v)) for k,v in tracks.items()}
        gain = min(0.10/rms(x).item(), 0.97/max(v.abs().max().item() for v in tracks.values()))
        html.append(f"<h2>{sid}</h2>")
        for label, k in [("ref","ref"), *keys[sid].items()]:
            name = f"{sid}_{label}.wav"
            sf.write(OUT/name,(tracks[k][0].T*gain).numpy(),SR,subtype="PCM_24")
            html.append(f'<p>{label} <audio controls src="{name}"></audio></p>')
    if args.last_block:
        torch.save({name: p.detach() for name,p in vae.decoder.named_parameters() if p.requires_grad},
                   OUT/"decoder_trainable.pt")
    else:
        torch.save(head.state_dict(),OUT/"decoder_conv2.pt")
    (OUT/"key.json").write_text(json.dumps(keys,indent=2))
    (OUT/"listen.html").write_text("\n".join(html),encoding="utf-8")
    report = dict(revision=provenance["revision"], rms_matched_loss=match_rms, seed=SEED, steps=3*len(train),
                  last_block=args.last_block, trainable=sum(p.numel() for p in trainable),
                  metrics=["mean_log1p_STFT_MAE", "waveform_MAE"], results=results)
    (OUT/"results.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)


if __name__ == "__main__":
    main()

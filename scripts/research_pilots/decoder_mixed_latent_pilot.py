"""Train and compare frozen-latent decoder variants on disjoint source tracks."""
import copy
import csv
import gc
import hashlib
import io
import json
import math
import random
from html import escape
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
import torch.nn.functional as F

from vocal_bypass import (
    ASSETS, HOP, AutoencoderOobleck, TangoFlux, T5Config, T5EncoderModel,
    init_empty_weights, load_file, patch, torch, yaml,
)

OUT = Path("outputs/decoder_mixed_latent_pilot")
CACHE = Path("tmp/decoder_mixed_latent_pilot")
RATE = 44100
STEPS = 48
SEED = 418
TRAIN = ("1075561_deg1", "1075566_deg1", "1075603_deg1",
         "1419340_deg1", "1419403_deg1", "1419659_deg1")
BENCH = Path("outputs/random_listening_190")
WINDOWS = (512, 2048, 8192)
DIGEST = "d6af20753f79824321b62a797780ff04ff277590804793f56bd83a2f3b7a5ed4"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def save_json(path, data):
    pending = path.with_suffix(".part")
    pending.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
    pending.replace(path)


def source_rows():
    train = {}
    for path in sorted(Path("artifacts/14_run7000/local_stage_cache").glob("*.parquet")):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=4):
            for row in batch.to_pylist():
                if row["id"] in TRAIN:
                    meta = json.loads(row["meta"])
                    assert meta["split"] == "train" and meta["vocalinstrumental"] == "vocal"
                    train[row["id"]] = (meta, row)
    assert set(train) == set(TRAIN), set(TRAIN) - set(train)

    prior = {r["id"].split("_")[0] for r in read_json(
        "outputs/vocal_clean_vae_diagnostic/manifest.json")["records"]}
    prior.update(("1075608", "1419764"))
    notes = []
    seen = set()
    degradations = set()
    with (BENCH / "phieu_nghe_100_da_tong_hop.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            sid = row["Mã mẫu"]
            source = sid.split("_")[0]
            deg = row["Suy hao Input theo metadata"]
            if (source in prior or source in seen or deg in degradations
                or row["Nhãn vocal nguồn"] != "vocal"
                or "Robot / Auto-Tune" not in row["Nhóm lỗi Output"]):
                continue
            seen.add(source)
            degradations.add(deg)
            notes.append(row)
            if len(notes) == 3:
                break
    assert len(notes) == 3 and seen.isdisjoint(s.split("_")[0] for s in TRAIN)
    inventory = {r["sample_id"]: r for r in read_json("artifacts/15_audio_triage_20261111/inventory.json")}
    cards = {r["id"]: r for r in read_json(BENCH / "review_data.json")["cards"]}
    for sid in TRAIN:
        meta, row = train[sid]
        yield dict(id=sid, split="train", prompt=meta["prompt"],
                   degradation=meta["degradations_specifics"], row=row)
    for row in notes:
        sid = row["Mã mẫu"]
        c = cards[sid]["segments"][int(row["Đoạn"])-1]
        inv = inventory[sid]
        yield dict(id=sid, split="test", prompt=inv["prompt"], assets=inv["assets"],
                   degradation=row["Suy hao Input theo metadata"], start=c["start_frame"])


def load_flow():
    assert sha256(ASSETS / "sonicmaster.safetensors") == DIGEST
    text = ASSETS / "text"
    config = yaml.safe_load(Path("SonicMaster/configs/tangoflux_config.yaml").read_text())
    with init_empty_weights(), patch.object(T5EncoderModel, "from_pretrained",
            side_effect=lambda *args, **kwargs:T5EncoderModel(T5Config.from_pretrained(text))):
        model = TangoFlux(config["model"], text_encoder_dir=str(text))
    state = load_file(str(ASSETS / "sonicmaster.safetensors"))
    state["text_encoder.encoder.embed_tokens.weight"] = state["text_encoder.shared.weight"]
    model.load_state_dict(state, strict=True, assign=True)
    return model.eval().requires_grad_(False)


def audio_tensor(row, branch):
    if row["split"] == "train":
        data = row["row"]["gt_flac" if branch == "clean" else "input_flac"]
        path = io.BytesIO(data)
    else:
        info = row["assets"][branch]
        assert sha256(info["path"]) == info["sha256"]
        path = info["path"]
    x, rate = sf.read(path, always_2d=True, dtype="float32")
    assert rate == RATE and x.shape == (30 * RATE, 2) and np.isfinite(x).all(), (rate, x.shape)
    return torch.from_numpy(x.T.copy()).unsqueeze(0)


@torch.no_grad()
def build_cache(vae, rows):
    paths = [CACHE / f"{r['split']}_{r['id']}.pt" for r in rows]
    if all(p.exists() for p in paths):
        return paths
    flow = load_flow()
    for row, path in zip(rows, paths):
        if path.exists():
            continue
        clean = audio_tensor(row, "clean")
        inp = audio_tensor(row, "input")
        z_clean = vae.encode(clean).latent_dist.mode()
        z_input = vae.encode(inp).latent_dist.mode()
        z_flow = flow.inference_flow(z_input.transpose(1, 2), row["prompt"],
                 num_inference_steps=10, guidance_scale=1., duration=30, seed=0,
                 solver="Euler", disable_progress=True).transpose(1, 2)
        assert z_clean.shape == z_flow.shape == (1,64,645) and torch.isfinite(z_flow).all()
        tmp = path.with_suffix(".part")
        torch.save({"clean":clean, "z_clean":z_clean.contiguous(), "z_flow":z_flow.contiguous()}, tmp)
        tmp.replace(path)
        print("Cached", row["split"], row["id"], flush=True)
    return paths


def rms(x):
    return x.square().mean().sqrt().clamp_min(1e-8)


def score(y, x, windows):
    values = []
    for n, win in windows.items():
        def magnitude(a):
            return torch.stft(a[0], n, n//4, window=win, return_complex=True).abs()
        values.append(F.l1_loss(torch.log1p(magnitude(y)), torch.log1p(magnitude(x))))
    return torch.stack(values).mean()


def fit(name, tail, original, bank, windows):
    tail.load_state_dict(original)
    tail.requires_grad_(True)
    opt = torch.optim.AdamW(tail.parameters(), lr=1e-4, weight_decay=0)
    rng = random.Random(SEED)
    order = list(range(len(bank)))
    rng.shuffle(order)
    for step in range(STEPS):
        i = order[step % len(order)]
        branch = 1 + (step // len(order)) % 2 if name == "mixed" else 1
        x, *features = bank[i]
        y = tail(features[branch-1])[:, :, 2*HOP:-2*HOP]
        assert y.shape == x.shape
        loss = score(y*(rms(x)/rms(y)), x, windows) + 0.2 * F.l1_loss(y, x)
        assert torch.isfinite(loss)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        if (step+1) % 12 == 0:
            print(name, step+1, float(loss.detach()), flush=True)
    params = copy.deepcopy(tail.state_dict())
    torch.save(params, OUT / f"{name}_decoder_tail.pt")
    return params


def main():
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    OUT.mkdir(exist_ok=True)
    (OUT / "audio").mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    rows = list(source_rows())
    manifest = [{k:v for k,v in r.items() if k not in ("row", "assets")} for r in rows]
    asset_path = Path("tmp/decoder_assets")
    provenance = read_json(asset_path / "provenance.json")
    for item in provenance["assets"]:
        assert sha256(asset_path / item["file"]) == item["sha256"]
    save_json(OUT / "manifest.json", dict(vae_revision=provenance["revision"],
                                        flow_sha256=DIGEST, steps=STEPS, sources=manifest))
    print("Selected", [(r["id"], r["split"]) for r in rows], flush=True)
    vae = AutoencoderOobleck.from_pretrained(asset_path, local_files_only=True).eval().requires_grad_(False)
    assert math.prod(vae.config.downsampling_ratios) == HOP
    paths = build_cache(vae, rows)
    gc.collect()
    block = vae.decoder.block[-1]
    tail = torch.nn.Sequential(block, vae.decoder.snake1, vae.decoder.conv2)
    original = copy.deepcopy(tail.state_dict())
    windows = {n:torch.hann_window(n) for n in WINDOWS}

    def feature(latent):
        values = []
        hook = block.register_forward_pre_hook(lambda _, args: values.append(args[0].clone()))
        try:
            with torch.no_grad():
                expected = vae.decode(latent).sample
                torch.testing.assert_close(tail(values[0]), expected, rtol=0, atol=0)
        finally:
            hook.remove()
        return values[0]

    # Four matched 1-second crops per training track, with identical positions for both branches.
    bank = []
    for row, path in zip(rows, paths):
        if row["split"] != "train":
            continue
        entry = torch.load(path, weights_only=True)
        for seconds in (4,10,16,22):
            start = seconds * RATE // HOP
            end = start + 26
            crop = slice(start, end)
            target = entry["clean"][:, :, (start+2)*HOP:(end-2)*HOP].contiguous()
            bank.append((target, *(feature(entry[k][:, :, crop]) for k in ("z_clean","z_flow"))))
    assert len(bank) == 24
    variants = {"original":original}
    for name in ("clean_only", "mixed"):
        variants[name] = fit(name, tail, original, bank, windows)
    del bank
    tail.requires_grad_(False)

    results, key = [], {}
    html = ['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">',
            '<title>Pilot decoder vocal</title><style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;background:#f1f5f7;color:#172b3e}section{border:1px solid #cfdae1;background:white;border-radius:10px;padding:1rem;margin:1rem 0}label{display:inline-block;margin:.4rem}audio{display:block}</style>',
            '<h1>Pilot decoder vocal</h1><p>Nghe Clean, rồi so A, B và C ở cùng mốc 6 giây. Các bản được cân RMS. Ghi bản nào ít giọng kim loại hơn và bản nào làm nhạc nền chìm hơn. Có thể chọn ngang nhau.</p>']
    rng = random.Random(SEED+1)
    for row, path in zip(rows, paths):
        if row["split"] != "test":
            continue
        entry = torch.load(path, weights_only=True)
        start, stop = row["start"], row["start"]+6*RATE
        ref = entry["clean"][:, :, start:stop]
        for branch, title in (("clean","Clean qua VAE"),("flow","SonicMaster")):
            sid = f"{row['id']}_{branch}"
            name = list(variants)
            rng.shuffle(name)
            key[sid] = dict(zip("ABC",name))
            # Decode with context while retaining the original latent clock.
            lo = max(0,start//HOP-32)
            hi = min(645,math.ceil(stop/HOP)+32)
            signals = {"Clean":ref}
            with torch.no_grad():
                for label, variant in key[sid].items():
                    tail.load_state_dict(variants[variant])
                    y = vae.decode(entry[f"z_{branch}"][:, :, lo:hi]).sample
                    y = y[:, :, start-lo*HOP:stop-lo*HOP].contiguous()
                    assert y.shape == ref.shape and torch.isfinite(y).all()
                    signals[label] = y
                    results.append(dict(id=row["id"], branch=branch, variant=variant,
                                        stft_mae=float(score(y,ref,windows)),
                                        rms_matched_stft_mae=float(score(y*rms(ref)/rms(y),ref,windows))))
            target = min(10**(-23/20), *(0.95*float(rms(x))/float(x.abs().max()) for x in signals.values()))
            html.append(f'<section><h2>{escape(row["id"])} · {title}</h2><p>{escape(row["degradation"])} · {start/RATE:.2f}–{stop/RATE:.2f} s</p>')
            for label, y in signals.items():
                wav = f"{sid}_{label}.wav"
                sf.write(OUT/"audio"/wav, (y[0].T*(target/rms(y))).numpy(), RATE, subtype="PCM_24")
                html.append(f'<label>{label}<audio controls preload="none" src="audio/{wav}"></audio></label>')
            html.append("</section>")
    html.append('<script>for(const a of document.querySelectorAll("audio"))a.addEventListener("play",()=>{for(const b of document.querySelectorAll("audio"))if(b!==a)b.pause()})</script>')
    save_json(OUT/"results.json", results)
    save_json(OUT/"key.json", key)
    (OUT/"index.html").write_text("".join(html),encoding="utf8")
    print("Pilot complete", len(results), "scores", flush=True)


if __name__ == "__main__":
    main()

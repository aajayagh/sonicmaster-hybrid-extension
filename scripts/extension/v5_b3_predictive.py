"""Train the x-only predictive control on the same 400/80 pilot sources as v3."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import tempfile
import shutil
import random
import time

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from scripts.extension.v4_losses import HybridV4Loss
from scripts.extension.v4_models import HybridV4Net
from scripts.extension.v5_core import MultiBandSpectralRatioLoss

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261201
SPLIT = ROOT / "artifacts/10_extension/v4/pilot_splits.json"
CONFIG = dict(variant="v4_0", embed_dim=100, n_blocks=4, hop=512)
CROP = 4 * 44100


class PilotPredictive(Dataset):
    def __init__(self, root, rows, train):
        self.root, self.train = root, train
        self.ids = [(r["sample_id"], r["source_id"]) for r in rows]

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, index):
        sid, src = self.ids[index]
        with np.load(self.root / "clips" / (sid + ".npz"), allow_pickle=False) as z:
            x = z["x"].astype(np.float32)
            track_rms = float(z["rms_x"])
        clean = np.load(
            self.root / "clean" / (src + ".npy"), allow_pickle=False
        ).astype(np.float32)
        if (
            x.shape != clean.shape
            or x.ndim != 2
            or x.shape[0] != 2
            or x.shape[-1] < CROP
            or not np.isfinite(track_rms)
            or track_rms <= 0
        ):
            raise ValueError("Invalid pilot data for " + sid)
        offset = (
            random.randint(0, x.shape[-1] - CROP)
            if self.train
            else (x.shape[-1] - CROP) // 2
        )
        window = slice(offset, offset + CROP)
        # The pilot archive stores sqrt(mean(x**2)) + 1e-8. Match the x-only
        # compute_track_norm convention sqrt(mean(x**2) + 1e-8) at inference.
        scale = np.float32(np.sqrt(max(track_rms - 1e-8, 0.0) ** 2 + 1e-8))
        stats = np.array([np.log(scale + 1e-8), 0, 0], dtype=np.float32)
        return x[:, window] / scale, clean[:, window] / scale, stats


def pilot_root(data=None):
    """Support both expanded and zipped Kaggle mounts of the locked 5 s data."""
    if data is None:
        (manifest,) = Path("/kaggle/input").rglob("pilot_meta.json")
        data = manifest.parent
    if (data / "clean").is_dir() and (data / "clips").is_dir():
        return data
    archive_root = Path(
        tempfile.mkdtemp(
            prefix="v5-pilot-",
            dir="/kaggle/temp" if Path("/kaggle/temp").is_dir() else None,
        )
    )
    shutil.copyfile(data / "pilot_meta.json", archive_root / "pilot_meta.json")
    meta = json.loads((archive_root / "pilot_meta.json").read_text())
    rows = meta["train_rows"] + meta["val_rows"]
    for kind, key, ext in (
        ("clean", "source_id", ".npy"),
        ("clips", "sample_id", ".npz"),
    ):
        dest = archive_root / kind
        dest.mkdir()
        wanted = {r[key] + ext for r in rows}
        if (data / kind).is_dir():
            dest.rmdir()
            dest.symlink_to((data / kind).resolve(), target_is_directory=True)
            continue
        with ZipFile(data / (kind + ".zip")) as z:
            for member in z.infolist():
                name = Path(member.filename).name
                if name in wanted:
                    with z.open(member) as source, (dest / name).open("xb") as target:
                        shutil.copyfileobj(source, target)
                    wanted.remove(name)
        if wanted:
            raise ValueError(f"Incomplete {kind} archive ({len(wanted)} missing)")
    return archive_root


def validate(meta, split):
    for group in ("train", "val"):
        expected = set(split[group + "_sources"])
        rows = meta[group + "_rows"]
        pairs = Counter(r["source_id"] for r in rows)
        ids = {(r["source_id"], r["sample_id"]) for r in rows}
        expected_ids = {(src, f"{src}_deg{i}") for src in expected for i in range(1, 8)}
        if pairs != dict.fromkeys(expected, 7) or ids != expected_ids:
            raise ValueError("Unexpected pilot " + group + " roster")
    sets = [
        set(split[k])
        for k in (
            "train_sources",
            "val_sources",
            "test_sources",
            "locked_confirm_sources",
        )
    ]
    if list(map(len, sets)) != [400, 80, 40, 280] or len(set.union(*sets)) != sum(
        map(len, sets)
    ):
        raise ValueError("Pilot, Dev or Confirm source overlap")


def epoch(model, loader, loss_fn, eq_fn, stage, device, optimizer=None, scaler=None):
    training = optimizer is not None
    model.train(training)
    total = Counter()
    skipped = 0
    for x, clean, stats in loader:
        x, clean, stats = (v.to(device, non_blocking=True) for v in (x, clean, stats))
        with torch.set_grad_enabled(training):
            with torch.amp.autocast(device.type, enabled=device.type == "cuda"):
                prediction, diag = model.forward_normalized(x, None, stats)
            loss, parts = loss_fn(
                prediction,
                clean,
                diag,
                stage=stage,
                lambda_ms=0.75,
                lambda_kl=0.25,
                lambda_mod=0.25,
                w_comp=0.5,
                w_wav=0.5,
            )
            eq = eq_fn(prediction.float(), clean.float())
            loss = loss + 0.25 * eq
            if not torch.isfinite(loss):
                raise ValueError("Non-finite B3 loss")
            if training:
                optimizer.zero_grad(set_to_none=True)
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                old_scale = scaler.get_scale()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                scaler.step(optimizer)
                scaler.update()
                skipped += int(scaler.get_scale() < old_scale)
            parts.update(l_eq=eq.item(), total=loss.item())
        for k, v in parts.items():
            total[k] += float(v)
    if training and skipped == len(loader):
        raise ValueError("No finite optimizer update in epoch")
    return {k: v / len(loader) for k, v in total.items()} | {
        "skipped_amp_updates": skipped
    }


def run(root, out):
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    meta_path = root / "pilot_meta.json"
    meta = json.loads(meta_path.read_text())
    validate(meta, json.loads(SPLIT.read_text())["pilot"])
    model = HybridV4Net(**CONFIG)
    parameters = sum(p.numel() for p in model.parameters())
    if model.has_teacher or parameters != 1936192:
        raise ValueError("Unexpected B3 architecture")
    device = torch.device("cuda")
    model.to(device)
    loss_fn, eq_fn = HybridV4Loss().to(device), MultiBandSpectralRatioLoss().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-4)
    lr = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=20, eta_min=1e-5)
    scaler = torch.amp.GradScaler("cuda")
    loaders = [
        DataLoader(
            PilotPredictive(root, meta[name + "_rows"], is_train),
            batch_size=12,
            shuffle=is_train,
            drop_last=is_train,
            num_workers=2,
            pin_memory=True,
        )
        for name, is_train in (("train", True), ("val", False))
    ]
    out.mkdir(parents=True, exist_ok=True)
    best, history = float("inf"), []
    for i in range(1, 21):
        tic = time.monotonic()
        stage = 1 if i < 6 else 2
        train = epoch(model, loaders[0], loss_fn, eq_fn, stage, device, opt, scaler)
        val = epoch(model, loaders[1], loss_fn, eq_fn, stage, device)
        score = (
            val["l_stft"]
            + 0.5 * val["l_kl"]
            + 0.5 * val["l_mod"]
            + 0.25 * val["l_eq"]
            + 0.25 * val.get("l_ms", 0.0)
        )
        lr.step()
        history.append(
            dict(
                epoch=i,
                stage=stage,
                train=train,
                val=val,
                selection=score,
                seconds=time.monotonic() - tic,
            )
        )
        if stage == 2 and score < best:
            best = score
            torch.save(
                dict(
                    model=model.state_dict(),
                    config=CONFIG,
                    epoch=i,
                    selection=score,
                    parameters=parameters,
                    seed=SEED,
                ),
                out / "best.pt",
            )
        (out / "history.json").write_text(
            json.dumps(
                dict(
                    history=history,
                    parameters=parameters,
                    seed=SEED,
                    train_sources=400,
                    val_sources=80,
                    train_clips=2800,
                    val_clips=560,
                    epochs=20,
                    batch_size=12,
                    stage2_epoch=6,
                    learning_rate=5e-4,
                    crop_frames=CROP,
                    train_batches=len(loaders[0]),
                    validation_batches=len(loaders[1]),
                    split_sha256=hashlib.sha256(SPLIT.read_bytes()).hexdigest(),
                    pilot_meta_sha256=hashlib.sha256(
                        meta_path.read_bytes()
                    ).hexdigest(),
                    device=torch.cuda.get_device_name(),
                    torch=str(torch.__version__),
                ),
                indent=2,
                allow_nan=False,
            )
            + "\n"
        )
        print(
            f"Epoch {i}/20, stage {stage}, val {score:.6f}, wall {history[-1]['seconds']:.1f}s",
            flush=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path)
    p.add_argument("--out", type=Path, default=Path("/kaggle/working/b3"))
    p.add_argument(
        "--eval-dev",
        action="store_true",
        help="Render all frozen Dev audio with the selected checkpoint",
    )
    args = p.parse_args()
    run(pilot_root(args.data), args.out)
    if args.eval_dev:
        from scripts.extension.v5_plan_dev_render import render

        render(args.out / "best.pt", "b3", args.out.parent)

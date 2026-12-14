"""Recover the M3 inputs on the exact M0 CUDA path, without consulting scores."""
from pathlib import Path
import hashlib
import time
from zipfile import ZipFile

import numpy as np
import torch
from scipy.special import expit

from .export import float_wave
from .worker import M0, OUT, c3, load_model, read, read_pair, save, sha, single, verify


@torch.inference_mode()
def capture(rows, ref, a0, checkpoint, records):
    model = load_model(checkpoint, M0)
    chunks = []
    output = []
    differences = []

    def observe(_module, _inputs, normalized):
        chunks.append(normalized.mean(dim=(0, 1, 2)).cpu().numpy())

    hook = model.utility_net.in_norm.register_forward_hook(observe)
    try:
        with ZipFile(single("float0.zip")) as archive:
            for row in rows:
                sid = row["sample_id"]
                x, s = read_pair(ref / (sid + "_input.flac"), a0 / row["a0_path"],
                                 row["input_sha256"], row["a0_sha256"])
                chunks.clear()
                y, diag = model.forward_track(torch.from_numpy(x)[None].cuda(),
                                              torch.from_numpy(s)[None].cuda())
                assert chunks and all(v.shape == (28,) for v in chunks)
                wave = y[0].T.contiguous().cpu().numpy()
                actual = hashlib.sha256(wave.astype("<f4", copy=False).tobytes()).hexdigest()
                delta = 0.0
                if actual != records[sid][M0]["sha256"]:
                    delta = float(np.max(np.abs(wave - float_wave(archive, records, M0, sid))))
                gap = abs(diag["u_eff_mean"] - records[sid][M0]["u"])
                if not (gap <= 1e-5 and delta <= 2e-6):
                    raise ValueError(f"M0 parity failed at {sid}, utility={gap}, waveform={delta}")
                differences.append((gap, delta))
                output.append([diag["u_loc_mean"], diag["u_eff_mean"],
                               *np.mean(chunks, axis=0, dtype=np.float64)])
                if len(output) % 40 == 0:
                    print(f"M3 capture {len(output)}/560", flush=True)
    finally:
        hook.remove()
    return np.asarray(output), np.max(differences, axis=0)


def decisions(features, utility, coefs):
    keep = {"M2": utility < .5}
    risk = {}
    for name, raw in [("R0", features[:, :2]), ("R1", features[:, 2:])]:
        coef = coefs[name]
        z = (raw - np.array(coef["mean"])) / np.array(coef["scale"])
        pred = z @ np.array(coef["coef"]) + coef["intercept"]
        risk[name] = expit(z @ np.array(coef["log_coef"]) + coef["log_bias"])
        assert np.isfinite(pred).all() and np.isfinite(risk[name]).all()
        rank = np.argsort(pred, kind="stable")
        for suffix, n in [("_80", 448), ("_matched", int(keep["M2"].sum()))]:
            keep[name + suffix] = np.isin(np.arange(560), rank[:n])
        keep[name + "_train"] = pred <= coef["score80"]
    return keep, risk


def main():
    start = time.monotonic()
    assert torch.cuda.is_available()
    torch.set_num_threads(3)
    rows, ref, a0, _, ckpts = verify()
    ids = [r["sample_id"] for r in rows]
    records = read(single("parity0.json"))["records"]
    assert ids == sorted(records) and len(ids) == 560
    fit = single("linear.json")
    assert sha(fit) == read(Path("fit_lock.json"))["sha256"]
    features, (gap, delta) = capture(rows, ref, a0, ckpts[c3.LEARNED], records)
    assert features.shape == (560, 30) and np.isfinite(features).all()
    utility = np.asarray([records[sid][M0]["u"] for sid in ids])
    keep, risk = decisions(features, utility, read(fit)["arms"])
    save(OUT / "policy.json", dict(ids=ids, u_parity=float(gap), waveform_max_abs=float(delta),
         keep={k:v.tolist() for k,v in keep.items()}, risk={k:v.tolist() for k,v in risk.items()},
         fit_sha=sha(fit), protocol_sha=sha(Path("protocol_M3.json")),
         seconds=time.monotonic()-start, build=read(Path("build.json"))))


if __name__ == "__main__":
    main()

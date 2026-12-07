"""Matched-clip Audiobox PQ and CLAP Fréchet distance for the X-band Dev run."""
import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf
if "--cuda" in sys.argv:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/extension-env/Lib/site-packages"))
    import torch
    import torchvision
    import torchaudio
    sys.path.pop(0)
else:
    import torch
from audiobox_aesthetics.infer import initialize_predictor
from transformers import RobertaConfig, RobertaModel, RobertaTokenizer, BertTokenizer, BartTokenizer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/generative_guided_eq/dev_v1"
MODELS = ROOT / "tmp/rescore_failure_segments"


def fad(ref, pred):
    a, b = ref-ref.mean(0), pred-pred.mean(0)
    trace = np.sum(a*a) + np.sum(b*b) - 2*np.linalg.svd(a@b.T, compute_uv=False).sum()
    return float(np.sum((ref.mean(0)-pred.mean(0))**2) + trace/(len(ref)-1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simple", action="store_true")
    parser.add_argument("--matched-fad", action="store_true")
    parser.add_argument("--cuda", action="store_true")
    args = parser.parse_args()
    branches = ("A1","F1","P0") if args.simple else ("A1","P1","P2")
    if args.matched_fad:
        branches = ("A1","F1","P0","P1","P2")
    tag = ("_matched_cuda" if args.cuda else "_matched") if args.matched_fad else "_simple" if args.simple else ""
    torch.set_num_threads(4)
    rows = json.loads((OUT / "manifest.json").read_text())
    paths = {}
    for row in rows:
        sid = row["id"]
        paths[sid] = {key: str(path) for key,path in {
            "clean": ROOT / row["paths"]["clean"], "A1": ROOT / row["paths"]["s"],
            **{arm: OUT / sid / f"{arm}.wav" for arm in branches if arm != "A1"},
        }.items()}
    if args.simple:
        for sid in paths:
            for arm in ("clean", *branches):
                paths[sid][arm] = str(OUT / sid / f"{arm}.wav")
    if not args.matched_fad:
        predictor = initialize_predictor(str(MODELS / "audiobox_checkpoint.pt"))
        pq = {}
        for arm in branches:
            pq[arm] = [float(predictor.forward([{"path": paths[sid][arm]}])[0]["PQ"]) for sid in paths]
        del predictor
        (OUT / f"pq{tag}.json").write_text(json.dumps({"ids": list(paths), "per_clip": pq,
                                                "means": {k: float(np.mean(v)) for k,v in pq.items()}}, indent=2))
        print("PQ complete", flush=True)
    else:
        crops = OUT / "clap_center_10s"
        crops.mkdir(exist_ok=True)
        for sid in paths:
            n = sf.info(paths[sid]["A1"]).frames
            for arm in ("clean", *branches):
                y, rate = sf.read(paths[sid][arm], always_2d=True)
                start = (n - 441000) // 2
                assert rate == 44100 and len(y) >= n and start >= 0
                path = crops / f"{sid}_{arm}.wav"
                sf.write(path, y[start:start+441000], rate, subtype="PCM_16")
                paths[sid][arm] = str(path)
    print("Preparing CLAP model", flush=True)
    config = RobertaConfig.from_json_file(str(MODELS / "roberta_config.json"))
    with patch.object(RobertaModel, "from_pretrained", side_effect=lambda *a,**k:RobertaModel(config)), \
         patch.object(RobertaTokenizer, "from_pretrained", return_value=None), \
         patch.object(BertTokenizer, "from_pretrained", return_value=None), \
         patch.object(BartTokenizer, "from_pretrained", return_value=None):
        from laion_clap import CLAP_Module
        model = CLAP_Module(enable_fusion=False, device="cuda" if args.cuda else "cpu")
    print("CLAP model instantiated. Loading weights", flush=True)
    checkpoint = MODELS / "630k-audioset-best.pt"
    with checkpoint.open("rb") as stream:
        use_mmap = stream.read(4) == b"PK\x03\x04"
    torch_load = torch.load
    with patch.object(torch, "load", side_effect=lambda *a, **k: torch_load(*a, **k, mmap=use_mmap)):
        model.load_ckpt(ckpt=str(checkpoint), verbose=False)
    print("CLAP weights loaded", flush=True)
    model.eval()
    embeddings = {}
    for arm in ("clean",*branches):
        with torch.inference_mode():
            embeddings[arm] = np.concatenate([
                model.get_audio_embedding_from_filelist(batch, use_tensor=False)
                for batch in np.array_split([paths[sid][arm] for sid in paths], 3)
            ]).astype(np.float64)
        print(f"CLAP embeddings ready for {arm}", flush=True)
    np.savez(OUT / f"clap_embeddings{tag}.npz", **embeddings)
    result = {k: fad(embeddings["clean"], v) for k,v in embeddings.items() if k != "clean"}
    (OUT / f"fad_clap{tag}.json").write_text(json.dumps({"ids": list(paths), "fad": result}, indent=2))
    print(result, flush=True)


if __name__ == "__main__":
    main()






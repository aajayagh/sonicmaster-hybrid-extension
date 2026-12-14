
"""Score each C3d clip in the local perceptual environment without retaining audio."""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from audiobox_aesthetics.infer import initialize_predictor
from scipy.signal import resample_poly

from scripts.extension.v4_clap import clap_window


def load_audio_clap(weights):
    # The CLAP audio API calls only the audio encoder and projection.
    # Leave the large text tower unloaded during local scoring.
    from transformers import BartTokenizer, BertTokenizer, RobertaModel, RobertaTokenizer

    text_stub = torch.nn.Module()
    text_stub.embeddings = torch.nn.Module()
    text_stub.embeddings.word_embeddings = torch.nn.Embedding(1, 768)
    with (
        patch.object(RobertaModel, "from_pretrained", return_value=text_stub),
        patch.object(RobertaTokenizer, "from_pretrained", return_value=None),
        patch.object(BertTokenizer, "from_pretrained", return_value=None),
        patch.object(BartTokenizer, "from_pretrained", return_value=None),
    ):
        from laion_clap import CLAP_Module
        from laion_clap.clap_module.factory import load_state_dict
        clap = CLAP_Module(enable_fusion=False, device="cpu")
    checkpoint = weights / "630k-audioset-best.pt"
    from torch._subclasses.fake_tensor import FakeTensorMode
    # A metadata-only read gives each storage position in the verified ZIP.
    # Materialize only the audio weights to avoid mapping the 1.9 GB file.
    with FakeTensorMode():
        state = load_state_dict(str(checkpoint), skip_params=True)
    with checkpoint.open("rb") as stream:
        for name in ("audio_branch", "audio_projection"):
            prefix = f"{name}."
            module = getattr(clap.model, name)
            loaded = {}
            for key, value in state.items():
                if not key.startswith(prefix):
                    continue
                offset = value.untyped_storage()._checkpoint_offset
                if offset is None:
                    raise ValueError(f"Unsupported checkpoint storage for {key}")
                if not value.numel():
                    loaded[key[len(prefix):]] = torch.empty(value.shape, dtype=value.dtype)
                    continue
                stride = value.stride()
                span = 1 + sum((length - 1) * step for length, step in zip(value.shape, stride, strict=True))
                stream.seek(offset + value.storage_offset() * value.element_size())
                expected_size = span * value.element_size()
                data = bytearray(stream.read(expected_size))
                if len(data) != expected_size:
                    raise ValueError(f"Incomplete checkpoint storage for {key}")
                storage = torch.frombuffer(data, dtype=value.dtype)
                loaded[key[len(prefix):]] = storage.as_strided(value.shape, stride).contiguous()
            module.load_state_dict(loaded, strict=True, assign=True)
    return clap.eval()


def main():
    torch.set_num_threads(2)
    weights = Path(sys.argv[1])
    output = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        predictor = initialize_predictor(str(weights / "audiobox_checkpoint.pt"))
        clap = load_audio_clap(weights)
    print("ready", file=output, flush=True)
    prior_clean = {}
    with torch.inference_mode():
        for line in sys.stdin:
            if not line.strip():
                continue
            request = json.loads(line)
            with np.load(request["path"], allow_pickle=False) as waves:
                names = list(waves)
                start, length = clap_window(len(waves[names[0]]))
                embeddings = {}
                source = request.get("source")
                if source in prior_clean:
                    names.remove("clean")
                    embeddings["clean"] = prior_clean[source]
                scores = {}
                with contextlib.redirect_stdout(sys.stderr):
                    for offset in range(0, len(names), 3):
                        batch = names[offset:offset + 3]
                        audio = [waves[name] for name in batch]
                        windows = [resample_poly(w[start:start + length].mean(axis=1), 160, 147) for w in audio]
                        print(f"CLAP {batch}", file=sys.stderr, flush=True)
                        vectors = clap.get_audio_embedding_from_data(windows, use_tensor=False)
                        embeddings.update({name: vector.tolist() for name, vector in zip(batch, vectors, strict=True)})
                        clips = [(name, data) for name, data in zip(batch, audio, strict=True) if name != "clean"]
                        if clips:
                            print(f"Audiobox {[name for name, _ in clips]}", file=sys.stderr, flush=True)
                            predictions = predictor.forward([dict(path=torch.from_numpy(data.T.copy()), sample_rate=44100)
                                                             for _, data in clips])
                            scores.update({name: float(result["PQ"]) for (name, _), result in
                                           zip(clips, predictions, strict=True)})
            if source is not None:
                prior_clean[source] = embeddings["clean"]
            print(json.dumps({"pq": scores, "embedding": embeddings}, allow_nan=False), file=output, flush=True)


if __name__ == "__main__":
    main()


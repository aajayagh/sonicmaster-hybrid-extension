"""Export matched listening files for the X-band Dev comparison."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from guided_eq_dev import OUT, ROOT, RATE, finish, rms_match, match_eq_fir, fit


def main():
    for row in json.loads((OUT / "manifest.json").read_text()):
        sid = row["id"]
        clip_dir = OUT / sid
        c, x, s = (sf.read(ROOT / row["paths"][key], always_2d=True)[0] for key in ("clean","x","s"))
        n = min(map(len, (c,x,s)))
        c,x,s = c[:n],x[:n],s[:n]
        u = rms_match(x,s)
        variants = {"clean":c, "A0":x, "A1":s}
        for name, bands, smooth in (("F0",3,True),("F1",3,False),("F2",6,False)):
            eq, _ = match_eq_fir(u,s,eq_clamp_db=18,bands_per_octave=bands,smooth=smooth)
            variants[name], _ = finish(eq,s)
        variants["P0"], _ = finish(fit(u,s).astype(np.float32),s)
        assert all(len(v)==n for v in variants.values())
        for arm, v in variants.items():
            sf.write(clip_dir / f"{arm}.wav", np.clip(v,-1,1), RATE, subtype="PCM_16")


if __name__ == "__main__":
    main()

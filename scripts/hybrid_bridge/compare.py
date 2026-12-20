"""Offline listening for the expanded public replay. No custom or Dev files."""

import argparse
import json
from pathlib import Path

from .assets import ROOT
from .engine import STRENGTHS
from .expand import PUBLIC_ID, PUBLIC_TAGS
from .listen import encode, verify_audio
from .versions import HEAD_SHA

GROUPS = {
    "v3": ("V3-Blind", "E1-tight"),
    "v4": ("V4-8 A1", "Điều khiển biên độ và pha"),
    "v4_7c": ("V4-7c", "Cổng pha gốc"),
    "v4_8_local": ("V4-8 Local", "Theo vùng thời gian và tần số"),
    "v4_8_global": ("V4-8 Global", "Một hệ số cho cả đoạn"),
    "v2_pa1": ("V2 PA1", "Có nhãn suy hao"),
    "v3_label": ("V3-C", "Có nhãn suy hao"),
    "input": ("Đầu vào", "Đối chứng"),
    "A0": ("SonicMaster A0", "Đối chứng"),
}
MODES = ("Bản gốc", "EQ_M2 đầy đủ", "EQ_M2 một nửa")


def build(folder, target):
    info = json.loads((folder / "run.json").read_text())
    if info["sample"] != PUBLIC_ID or info.get("degradations") != list(PUBLIC_TAGS):
        raise ValueError("Use the fixed public replay only")
    head = info["sha256"].get("global_head.pt")
    if head not in (None, HEAD_SHA):
        raise ValueError("Wrong Global checkpoint")
    names = [
        (key + suffix, title, mode)
        for key, (title, _) in GROUPS.items()
        if head or key != "v4_8_global"
        for suffix, mode in zip(["", *("_" + k for k in STRENGTHS)], MODES, strict=True)
    ]
    verify_audio(folder, info, [n for n, _, _ in names])
    known = json.loads((ROOT / "docs/integration/expanded/sample.json").read_text())
    for key, signal in info["signals"].items():
        if known["signals"][key]["pcm_sha256"] != signal["pcm_sha256"]:
            raise ValueError("Audio differs from verified public run: " + key)
    rows = encode(folder, info, names)
    for i, row in enumerate(rows):
        row["detail"] = GROUPS[names[i - i % 3][0]][1]
    template = Path(__file__).with_name("compare.html").read_text()
    target.write_text(
        template.replace(
            "/*DATA*/[]", json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("target", type=Path)
    a = p.parse_args()
    build(a.folder, a.target)

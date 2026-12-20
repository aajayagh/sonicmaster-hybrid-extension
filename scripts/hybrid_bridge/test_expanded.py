"""Check routing, held-out waveform parity, and all independent extra comparisons."""

import json
import numpy as np
import pytest
import soundfile as sf
import torch

from .assets import ROOT, pcm_sha
from .engine import SR, Bridge
from .evaluate import cohort
from .expand import batch, named
from .expanded_report import BASE, ARMS, PARENTS, build, read_records, validate_extra
from .versions import route, global_head, phase_versions, phase, variants, labelled
from . import versions

RESULTS = ROOT / "docs/integration/expanded"


@pytest.mark.parametrize(
    "tags,gain,expected",
    [
        (["real", "vocal"], 0, ("S", "S")),
        (["mix", "xband"], 30, ("S", "S")),
        (["vocal", "xband"], 0, ("S", "xband_crossover")),
        (["vocal"], 24, ("vocal_mask_P", "vocal_mask_P")),
        (["vocal"], 24.0001, ("S_guard", "S_guard")),
        (["mud", "vocal"], 1, ("S", "vocal_mask_P")),
        (["mud"], 1, ("S", "peq_P")),
        (["comp"], 24, ("full_mix_P", "peq_P")),
        (["clip", "xband"], 0, ("S", "S")),
    ],
)
def test_native_labels(tags, gain, expected):
    assert tuple(route(k, tags, gain) for k in versions.LABELLED) == expected


@pytest.mark.parametrize("tags", [[], ["not_in_manifest"]])
def test_no_invented_labels(tags):
    with pytest.raises(ValueError):
        route("v2_pa1", tags, 0)


def test_missing_assets(tmp_path):
    p = tmp_path / "bad.pt"
    p.write_bytes(b"untrusted")
    with pytest.raises(ValueError, match="Global"):
        global_head(p, "cpu")
    x = np.random.default_rng(5).normal(0, 0.01, (2, SR)).astype("float32")
    with pytest.raises(ValueError, match="stems"):
        labelled(x, x, ["vocal"], "private", None)


def test_independent_versions(monkeypatch):
    x = np.ones((2, SR), dtype="float32")

    def restore(wave, mode, sr):
        assert sr == SR
        wave *= 2 if mode == "EQ_M2" else 3
        return wave

    monkeypatch.setattr(versions.eq_m2, "restore", restore)
    bank = {name: (i + 1) * x for i, name in enumerate(PARENTS)}
    result = dict(variants(bank))
    assert set(result) == set(ARMS)
    for n, name in enumerate(PARENTS, 1):
        for suffix, factor in [("", 1), ("_eq_m2", 2), ("_eq_m2_half", 3)]:
            np.testing.assert_array_equal(result[name + suffix], x * n * factor)


@pytest.mark.parametrize(
    "entries",
    [
        ["bad"],
        ["bad="],
        ["../x=y"],
        ["A=x", "a=y"],
        ["ab=x", "ab_eq_m2=y"],
        ["a_eq_m2_half=x", "a=y"],
    ],
)
def test_conflicting_names(entries):
    with pytest.raises(ValueError):
        named(entries)


def test_generic_batch(tmp_path):
    torch.set_num_threads(2)
    files = []
    for key in ["first", "next"]:
        p = tmp_path / (key + ".wav")
        x = np.random.default_rng(len(key)).normal(0, 0.07, (SR, 2)).astype("float32")
        sf.write(p, x, SR, subtype="FLOAT")
        files.append(key + "=" + str(p))
    out = tmp_path / "out"
    batch(files, out)
    info = json.loads((out / "run.json").read_text())
    assert len(info["signals"]) == 6
    for key in ["first", "next"]:
        signal = sf.read(tmp_path / (key + ".wav"), dtype="float32")[0].T
        assert info["signals"][key]["pcm_sha256"] == pcm_sha(signal)
        for tail, mode in [
            ("_eq_m2", "EQ_M2_FULLTRACK"),
            ("_eq_m2_half", "EQ_M2_HALF_FULLTRACK"),
        ]:
            assert info["signals"][key + tail]["pcm_sha256"] == pcm_sha(
                versions.eq_m2.restore(signal, mode, SR)
            )


def test_phase_identity_on_short_clip():
    torch.set_num_threads(2)
    b = Bridge()
    x, s = np.random.default_rng(8).normal(0, 0.05, (2, 2, SR * 2)).astype("float32")
    ref_s = phase.align_teacher_to_input(x, s)
    out, diag = phase_versions(b, x, s)
    assert set(out) == {"v4_7c", "v4_8_local"} and "global" not in diag
    with torch.no_grad():
        ref, _ = b.net.forward_track(
            torch.from_numpy(x[None]),
            torch.from_numpy(ref_s[None]),
            chunk_sec=8.0,
            overlap_ratio=0.5,
        )
    assert np.array_equal(out["v4_7c"], ref.numpy()[0])


def test_expanded_panel(tmp_path):
    dest = tmp_path / "generated"
    result = build(RESULTS / "supplement.jsonl", dest)
    assert (result["clips"], result["songs"], result["observations"]) == (280, 40, 7560)
    assert len(result["effects"]) == 18
    for name in (
        "means.csv",
        "paired.csv",
        "diagnostics.csv",
        "summary.json",
        "supplement.jsonl",
    ):
        assert (dest / name).read_text() == (RESULTS / name).read_text()
    for name, (base, mode) in ARMS.items():
        if name != base:
            assert result["effects"][name]["parent"] == base
            assert result["effects"][name]["controller"] == mode


def test_existing_sample():
    a = json.loads((RESULTS / "sample.json").read_text())
    old = json.loads((RESULTS.parent / "sample.json").read_text())
    assert set(a["signals"]) == set(ARMS)
    for name, info in old["signals"].items():
        assert info["pcm_sha256"] == a["signals"][name]["pcm_sha256"]
    assert a["degradations"] == ["clarity"]
    assert a["v4_reference"] == old["v4_reference"]


@pytest.mark.parametrize(
    "key", ["head", "missing", "label", "stems", "teacher", "gate", "fallback", "gain", "score"]
)
def test_audit_detects_changes(key):
    rows = cohort()
    old = read_records(BASE, rows)
    curr = read_records(RESULTS / "supplement.jsonl", rows)
    idx = (
        next(i for i, r in enumerate(curr) if r["trace"]["labels"]["stems"])
        if key == "stems"
        else 0
    )
    rec = curr[idx]
    if key == "head":
        rec["assets"]["global_head.pt"] = "a" * 64
    elif key == "missing":
        del rec["scores"]["v4_8_global_eq_m2"]
    elif key == "label":
        rec["trace"]["labels"]["v2_pa1"] = "full_mix_P"
    elif key == "stems":
        rec["trace"]["labels"]["stems"] = {}
    elif key == "teacher":
        rec["pcm_sha256"]["A0"] = "1" * 64
    elif key == "gate":
        rec["trace"]["phase"]["p_rev"] = 0.12
    elif key == "fallback":
        rec["pcm_sha256"]["v3_label_eq_m2_half"] = "3" * 64
    elif key == "gain":
        rec["trace"]["labels"]["gain_db"] += 0.5
    elif key == "score":
        rec["scores"]["v4_8_local"]["ssim"] = float("nan")
    with pytest.raises(ValueError):
        validate_extra(rec, old[idx], rows[idx])

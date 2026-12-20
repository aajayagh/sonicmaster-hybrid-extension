"""Regression tests for the V3/V4 four-treatment comparison."""

import copy
import json

import numpy as np
import pytest
import torch

from hyb_Dbranch_handoff.src import eq_m2

from .assets import ROOT, pcm_sha
from .cross_audit import check_scores, features, masked_master, worker_parity
from .cross_listen import PIN, receipt, render
from .cross_report import ALL, PRIMARY, build
from .cross_score import ANCHORS, NEW, PROTOCOL, cross, previous, validate
from .cross_screen import screen
from .engine import SR, Bridge
from .evaluate import ASSETS, EXPECTED, cohort, logmel, score, stats

FOUR = ROOT / "docs/integration/four"


def test_source_contract():
    assert worker_parity() == 16
    ranked = screen()
    assert [round(row["mean_reduction_pct"], 2) for row in ranked] == [
        17.05,
        15.39,
        15.21,
        15.07,
    ]
    assert len(ALL) == 33 and len(NEW) == 6 and len(PRIMARY) == 8
    assert {p for p, _ in PRIMARY.values()} == {"v3", "v4"}
    assert not any("v5" in k or "wrp" in k for k in ALL)


def test_independent_chains():
    torch.set_num_threads(2)
    Bridge()
    rng = np.random.default_rng(203)
    bases = {
        key: rng.normal(0.0, amp, (2, SR + 109)).astype("float32")
        for key, amp in (("v3", 0.075), ("v4", 0.4))
    }
    untouched = copy.deepcopy(bases)
    signals = cross(bases)
    assert set(signals) == set(PRIMARY)
    for k, (parent, mode) in PRIMARY.items():
        x = untouched[parent]
        assert np.array_equal(x, bases[parent])
        if mode == "EQ100_LEVEL_DYN":
            y = masked_master(eq_m2.restore(x, "EQ_BLEND"))
        else:
            y = eq_m2.restore(x, mode)
        assert np.array_equal(y, signals[k])
        assert not np.shares_memory(x, signals[k])
    assert len({pcm_sha(y) for y in signals.values()}) == 8
    other = cross({"v4": -bases["v4"], "v3": bases["v3"]})
    for key in PRIMARY:
        assert np.array_equal(signals[key], other[key]) == key.startswith("v3_")


@pytest.mark.parametrize("bad", ["missing", "extra", "length", "nan"])
def test_reject_wrong_pairs(bad):
    x = np.zeros((2, SR), dtype=np.float32)
    y = x.copy()
    pair = {"v3": x, "v4": y}
    if bad == "extra":
        pair["v5"] = x
    if bad == "missing":
        pair.pop("v3")
    if bad == "nan":
        pair["v3"][0, 9] = np.nan
    if bad == "length":
        pair["v4"] = y[:, :-1]
    with pytest.raises(ValueError):
        cross(pair)


def test_replay_is_pinned(tmp_path):
    out = tmp_path / "replay"
    info = render(out)
    assert receipt(info) == json.loads(PIN.read_text())
    assert len(info["signals"]) == 12
    with pytest.raises(ValueError):
        render(out)


def test_independent_scores_and_kl_order():
    rng = np.random.default_rng(107)
    c = rng.normal(0, 0.09, (2, SR)).astype("float32")
    y = np.cumsum(c, axis=1)
    values = score(y, logmel(c.mean(0)), stats(c)["rms"])
    assert values["peak"] > 1
    assert check_scores(y, features(c), values) == 0
    values["kl1000"] = score(c, logmel(y.mean(0)), stats(y)["rms"])["kl1000"]
    with pytest.raises(ValueError, match="metric"):
        check_scores(y, features(c), values)


@pytest.fixture(scope="module")
def seed_case():
    rows = cohort()
    base = previous(rows)[0]
    obj = {k: base[k] for k in ("sample_id", "source_id", "frames")}
    obj.update(
        assets=ASSETS,
        manifest=EXPECTED,
        protocol=PROTOCOL,
        anchors={k: base["pcm_sha256"][k] for k in ANCHORS},
        scores={k: dict(base["scores"][p]) for k, (p, _) in NEW.items()},
        pcm_sha256={k: base["pcm_sha256"][p] for k, (p, _) in NEW.items()},
    )
    validate(obj, rows[0], base)
    return obj, rows[0], base


@pytest.mark.parametrize(
    "key", ["source", "digest", "swap", "missing", "range", "asset", "protocol"]
)
def test_fail_closed(seed_case, key):
    obj, row, base = copy.deepcopy(seed_case)
    if key == "source":
        obj["sample_id"] = "other"
    if key == "digest":
        obj["pcm_sha256"]["v3_eq32"] = "wrong"
    if key == "swap":
        obj["anchors"]["v4"] = obj["anchors"]["v3"]
    if key == "missing":
        del obj["scores"]["v4_eq_blend"]
    if key == "range":
        obj["scores"]["v4_eq32"]["kl1000"] = float("nan")
    if key == "asset":
        obj["assets"]["master_controller.pt"] = "wrong"
    if key == "protocol":
        obj["protocol"] = "another"
    with pytest.raises(ValueError):
        validate(obj, row, base)


def test_offline_rebuild(tmp_path):
    records = FOUR / "records.jsonl"
    dest = tmp_path / "report"
    report = build(records, dest)
    assert len(report["effects"]) == 24
    assert report["observations"] == 9240 and report["new_observations"] == 1680
    for name in ("records.jsonl", "paired.csv", "summary.json", "comparisons.csv", "means.csv"):
        assert (dest / name).read_bytes() == (FOUR / name).read_bytes().replace(b"\r\n", b"\n")
    bad = tmp_path / "wrong.jsonl"
    lines = records.read_text().splitlines()
    bad.write_text("\n".join(lines[:-1] + lines[:1]) + "\n")
    with pytest.raises(ValueError, match="duplicate"):
        build(bad, tmp_path / "bad")


def test_csv_check_and_damaged_comparison(tmp_path):
    import csv
    import shutil

    from .cross_check import check

    results = check(ROOT)
    assert results["intervals"] == results["leave_one_song_out_ranges"] == 72
    assert results["song_deltas"] == 2880
    assert results["primary_comparisons"] == 8
    assert results["comparison_fields"] == 168
    for relative in [
        "artifacts/10_extension/v4/matched_dev_recheck/manifest.json",
        "docs/integration/expanded/paired.csv",
        "docs/integration/expanded/summary.json",
    ]:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, path)
    shutil.copytree(FOUR, tmp_path / "docs/integration/four")
    path = tmp_path / "docs/integration/four/comparisons.csv"
    with path.open() as f:
        rows = list(csv.DictReader(f))
    rows[-1]["ssim_lo95"] = "0.99"
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(AssertionError):
        check(tmp_path)


def test_reject_custom_player(tmp_path):
    from .cross_listen import package

    metadata = json.loads(PIN.read_text())
    metadata["sample"] = "custom"
    metadata["sha256"] = metadata["assets"]
    metadata["signals"] = {k: {"pcm_sha256": v} for k, v in metadata["pcm_sha256"].items()}
    (tmp_path / "run.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="public replay"):
        package(tmp_path, tmp_path / "private.html")
    assert not (tmp_path / "private.html").exists()

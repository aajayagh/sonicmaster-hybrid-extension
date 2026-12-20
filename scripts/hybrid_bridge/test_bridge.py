import io
import json

import numpy as np
import pytest
import soundfile as sf
import torch

from hyb_Dbranch_handoff.src import eq_m2

from .__main__ import pcm_delta, read_wav
from .assets import Replay, controllers, pcm_sha, sha
from .engine import ARMS, SR, Bridge, accept_v3, audio
from .evaluate import cohort, score


@pytest.fixture(scope="module")
def bridge():
    torch.set_num_threads(2)
    return Bridge("cpu")


@pytest.mark.parametrize(
    "guard,kl,mod,ok",
    [
        (0, 1.0, 0.08, True),
        (0.5, 0.0, 0.0, False),
        (0.0, 1.0001, 0.0, False),
        (0, 0.0, 0.0801, False),
        (0, np.nan, 0.02, False),
    ],
)
def test_tight_gate(guard, kl, mod, ok):
    assert accept_v3(dict(guard_s=guard, d_kl=kl, d_mod=mod)) is ok


def test_audio_contract():
    x = np.zeros((2, SR), dtype="float32")
    for bad in (x.T, x[0], x[:1], x[:, :-1], x + np.nan, x + np.inf):
        with pytest.raises(ValueError):
            audio(bad)
    with pytest.raises(ValueError):
        audio(x, SR + 1)
    buf = io.BytesIO()
    sf.write(buf, x.T, 48000, format="WAV")
    with pytest.raises(ValueError):
        read_wav(buf.getvalue())


def test_assets(tmp_path):
    with pytest.raises(ValueError):
        bad = tmp_path / "bad.zip"
        bad.write_bytes(b"corrupt")
        Replay(bad)
    digests = controllers(tmp_path)
    assert set(digests) == {"eq_models.pt", "master_controller.pt"}
    with pytest.raises(FileExistsError):
        controllers(tmp_path)


def test_dev_identity():
    rows = cohort()
    assert len(rows) == 280 and len(set(r["source_id"] for r in rows)) == 40


def test_pcm_digest_ignores_container():
    x = np.random.default_rng(203).uniform(-1, 1, (2, SR)).astype("float32")
    buf = io.BytesIO()
    sf.write(buf, x.T, SR, subtype="FLOAT", format="WAV")
    wav = buf.getvalue()
    # An optional metadata chunk changes the file digest but leaves the samples intact.
    other = wav + b"JUNK\x04\x00\x00\x00test"
    other = other[:4] + (len(other) - 8).to_bytes(4, "little") + other[8:]
    assert sha(wav) != sha(other)
    assert pcm_sha(read_wav(wav)) == pcm_sha(read_wav(other)) == sha(x.T.astype("<f4").tobytes())
    assert pcm_sha(x) != pcm_sha(x[::-1])


def test_real_pair(bridge):
    kit = bridge.kit
    x, s = [
        read_wav(kit.assets["example/" + f], kit.info["frames"]) for f in ("input.wav", "A0.wav")
    ]
    backup, a0 = x.copy(), s.copy()
    arms, trace = bridge.run(x, s, verify=True)
    assert np.array_equal(backup, x) and np.array_equal(a0, s)
    assert all(y.shape == x.shape and np.isfinite(y).all() for y in arms.values())
    assert trace["v3_source"] == "DSP"
    assert "route" not in trace
    assert set(arms) == set(ARMS) - {"input", "A0"}
    for parent, base in [("v3", arms["v3"]), ("v4", arms["v4"]), ("input", x)]:
        for alias, suffix in [
            ("EQ_M2_FULLTRACK", "_eq_m2"),
            ("EQ_M2_HALF_FULLTRACK", "_eq_m2_half"),
        ]:
            expected = eq_m2.restore(base.copy(), alias, SR)
            assert np.array_equal(arms[parent + suffix], expected)
            assert not np.array_equal(expected, base)
    delta = pcm_delta(arms["v4"], kit.assets["example/A1_reference.flac"])
    # Small numerical drift across CPU / GPU FFT implementations is expected.
    assert delta["max_pcm_delta"] <= 16
    assert trace["v4"]["parity_max_abs_diff"] < 1e-4


def test_gain_guard_preserves_v3_fallback_and_both_outputs(bridge):
    t = np.arange(2 * SR, dtype="float32") / SR
    s = np.stack([0.12 * np.sin(2 * np.pi * f * t) for f in (230, 430)])
    arms, trace = bridge.run(s * 0.01, s)
    assert trace["v3_source"] == "A0"
    assert np.array_equal(arms["v3"], s)
    assert not np.array_equal(s, arms["v4"])
    for tag, mode in [("eq_m2", "EQ_M2"), ("eq_m2_half", "EQ_M2_HALF")]:
        assert np.array_equal(arms["v3_" + tag], eq_m2.restore(s, mode, SR))
        assert np.array_equal(arms["v4_" + tag], eq_m2.restore(arms["v4"], mode, SR))


@pytest.mark.parametrize("d_kl,expected", [(1.0, "DSP"), (1.001, "A0")])
def test_v3_gate_only_affects_v3(bridge, monkeypatch, d_kl, expected):
    from . import engine

    rng = np.random.default_rng(23)
    x, s, p, q = rng.uniform(-1, 1, (4, 2, SR)).astype("float32")
    monkeypatch.setattr(
        engine,
        "compute_blind_candidate",
        lambda *a, **k: (p.T, dict(guard_s=0.0, d_kl=d_kl, d_mod=0.01)),
    )
    monkeypatch.setattr(bridge, "v4", lambda x, s, verify: (q, {}))
    monkeypatch.setattr(eq_m2, "restore", lambda a, mode, sr: a * (2 if mode == "EQ_M2" else 3))
    out, trace = bridge.run(x, s)
    assert trace["v3_source"] == expected
    for parent, base in [("v3", s if expected == "A0" else p), ("v4", q), ("input", x)]:
        assert np.array_equal(out[parent + "_eq_m2"], base * 2)
        assert np.array_equal(out[parent + "_eq_m2_half"], base * 3)


def test_identity_metrics():
    from scripts.extension.eval_dev import logmel

    x = np.random.default_rng(203).normal(0, 0.1, (2, SR)).astype("float32")
    values = score(x, logmel(x.mean(0)), np.sqrt(np.mean(x.astype("float64") ** 2)))
    assert values["ssim"] == pytest.approx(1)
    assert abs(values["kl1000"]) < 1e-6 and abs(values["abs_rms_db"]) < 1e-6


def test_published_panel():
    from .assets import ROOT
    from .audit import RESULTS, check

    audit = check(RESULTS, ROOT / "docs/report_sc203")
    assert audit["observations"] == 2800
    assert audit["v3_sources"] == {"DSP": 122, "A0": 158}
    assert audit["prior_v3_non_A0"] == 121
    assert audit["changed_ids"] == ["1150809_deg3"]
    assert len(audit["changes"]) == 6
    assert set(audit["leave_one_song_out"]) == {"v3", "v4"}
    for v in ("v3", "v4"):
        assert audit["changes"][v + "_eq_m2"]["parent"] == v
        assert audit["changes"][v + "_eq_m2"]["controller"] == "EQ_M2"


def test_offline_summary(tmp_path):
    from .audit import RESULTS
    from .evaluate import summarize

    out = tmp_path / "rebuilt"
    summarize(out, cohort(), RESULTS / "records.jsonl")
    for name in ("diagnostics.csv", "paired.csv", "records.jsonl"):
        assert (out / name).read_text() == (RESULTS / name).read_text()
    assert json.loads((out / "summary.json").read_text()) == json.loads(
        (RESULTS / "summary.json").read_text()
    )


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "duplicate",
        "unsorted",
        "asset",
        "arm",
        "controller",
        "id",
        "source",
        "fallback",
        "hash",
        "nonfinite",
        "peak",
        "gate",
    ],
)
def test_reject_bad_records(tmp_path, case):
    from .audit import RESULTS
    from .evaluate import summarize

    data = [json.loads(line) for line in (RESULTS / "records.jsonl").read_text().splitlines()]
    rec = next(r for r in data if r["trace"]["v3_source"] == "A0")
    if case == "missing":
        data.pop()
    elif case == "duplicate":
        data[0] = data[1]
    elif case == "unsorted":
        data[:2] = data[1::-1]
    elif case == "asset":
        for row in data:
            row["assets"]["master_controller.pt"] = "0" * 64
    elif case == "arm":
        rec["scores"].pop("v4_eq_m2")
    elif case == "controller":
        rec["trace"]["controllers"]["eq_m2"] = "EQ_M2_HALF"
    elif case == "id":
        rec["source_id"] = "unknown"
    elif case == "source":
        rec["trace"]["v3_source"] = "DSP"
    elif case == "fallback":
        rec["pcm_sha256"]["v3"] = rec["pcm_sha256"]["v4"]
    elif case == "hash":
        rec["pcm_sha256"]["v3_eq_m2"] = "bad"
    elif case == "nonfinite":
        rec["scores"]["v4"]["rms"] = float("nan")
    elif case == "peak":
        rec["scores"]["v3_eq_m2"]["above_full_scale"] = -1
    elif case == "gate":
        rec["trace"]["v3"]["d_mod"] = float("nan")
    damaged = tmp_path / "damaged.jsonl"
    out = tmp_path / "rebuilt"
    damaged.write_text("".join(json.dumps(r) + "\n" for r in data))
    with pytest.raises(ValueError):
        summarize(out, cohort(), damaged)
    assert not out.exists()


def test_listening_page_only_accepts_public_example(tmp_path):
    from .audit import RESULTS
    from .listen import NAMES, verify_audio

    info = json.loads((RESULTS / "sample.json").read_text())
    assert sorted(k for k, _, _ in NAMES) == sorted(ARMS)
    with pytest.raises(ValueError, match="bundled replay"):
        verify_audio(tmp_path, dict(info, sample="private"))
    (tmp_path / "input.wav").write_bytes(b"broken")
    with pytest.raises(ValueError, match="Unverified file"):
        verify_audio(tmp_path, info)


def test_panel_rejects_wrong_parent(tmp_path):
    from .audit import RESULTS
    from .report import read_panel

    path = tmp_path / "bad.csv"
    path.write_text(
        (RESULTS / "paired.csv").read_text().replace(",v3_eq_m2,v3,", ",v3_eq_m2,v4,", 1)
    )
    with pytest.raises(ValueError, match="Unexpected observation"):
        read_panel(path)

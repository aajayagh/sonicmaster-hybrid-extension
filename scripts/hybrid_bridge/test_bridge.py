import io
import json

import numpy as np
import pytest
import soundfile as sf
import torch

from .__main__ import read_wav, pcm_delta
from .assets import controllers, Replay, pcm_sha, sha
from .engine import SR, Bridge, accept_v3, audio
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
    backup = x.copy()
    arms, trace = bridge.run(x, s, verify=True)
    assert np.array_equal(backup, x)
    assert all(y.shape == x.shape and np.isfinite(y).all() for y in arms.values())
    assert trace["route"] == "v3_d028"
    assert np.array_equal(arms["hybrid"], arms["v3_d028"])
    assert not np.array_equal(arms["v3_d028"], arms["v3"])
    assert not np.array_equal(arms["v4_d028"], arms["v4"])
    delta = pcm_delta(arms["v4"], kit.assets["example/A1_reference.flac"])
    # Small numerical drift across CPU / GPU FFT implementations is expected.
    assert delta["max_pcm_delta"] <= 16
    assert trace["v4"]["parity_max_abs_diff"] < 1e-4


def test_gain_guard_selects_learned_route(bridge):
    t = np.arange(2 * SR, dtype="float32") / SR
    s = np.stack([0.12 * np.sin(2 * np.pi * f * t) for f in (230, 430)])
    arms, trace = bridge.run(s * 0.01, s)
    assert trace["route"] == "v4_d028"
    assert np.array_equal(arms["v3"], s)
    assert np.array_equal(arms["v4_d028"], arms["hybrid"])


def test_identity_metrics():
    from scripts.extension.eval_dev import logmel

    x = np.random.default_rng(203).normal(0, 0.1, (2, SR)).astype("float32")
    values = score(x, logmel(x.mean(0)), np.sqrt(np.mean(x.astype("float64") ** 2)))
    assert values["ssim"] == pytest.approx(1)
    assert abs(values["kl1000"]) < 1e-6 and abs(values["abs_rms_db"]) < 1e-6


def test_published_panel():
    from .assets import ROOT
    from .audit import check, RESULTS

    audit = check(RESULTS, ROOT / "docs/report_sc203")
    assert audit["observations"] == 2520
    assert audit["routes"] == {"v3_d028": 122, "v4_d028": 158}
    assert audit["prior_v3_non_A0"] == 121
    assert audit["changed_ids"] == ["1150809_deg3"]
    assert audit["kl_increases"] == 193
    assert audit["largest_increase"] == "1383080_deg5"


def test_offline_summary(tmp_path):
    from .audit import RESULTS
    from .evaluate import summarize

    out = tmp_path / "rebuilt"
    summarize(out, cohort(), RESULTS / "records.jsonl")
    for name in ("routing.csv", "paired.csv"):
        assert (out / name).read_text() == (RESULTS / name).read_text()
    assert json.loads((out / "summary.json").read_text()) == json.loads(
        (RESULTS / "summary.json").read_text()
    )


def test_reject_incomplete_and_misrouted_records(tmp_path):
    from .audit import RESULTS
    from .evaluate import summarize

    lines = (RESULTS / "records.jsonl").read_text().splitlines()
    damaged = tmp_path / "damaged.jsonl"
    out = tmp_path / "rebuilt"
    damaged.write_text("\n".join(lines[:-1]))
    with pytest.raises(ValueError, match="one record per clip"):
        summarize(out, cohort(), damaged)
    rec = json.loads(lines[0])
    rec["trace"]["route"] = "wrong_arm"
    lines[0] = json.dumps(rec)
    damaged.write_text("\n".join(lines))
    with pytest.raises(ValueError, match="Inconsistent route"):
        summarize(out, cohort(), damaged)
    assert not out.exists()


def test_playback_checks_samples_and_routes(tmp_path):
    from .evaluate import ARMS
    from .listen import verify_audio

    x = np.random.default_rng(203).normal(0, 0.1, (2, SR)).astype("float32")
    info = dict(trace={"route": "v3_d028"}, frames=SR, signals={})
    for i, arm in enumerate(ARMS):
        block = x if arm in ("v3_d028", "hybrid") else x * 0.5
        path = tmp_path / (arm + ".wav")
        sf.write(path, block.T, SR, subtype="FLOAT")
        raw = path.read_bytes()
        raw += b"JUNK" + (4).to_bytes(4, "little") + i.to_bytes(4, "little")
        raw = raw[:4] + (len(raw) - 8).to_bytes(4, "little") + raw[8:]
        path.write_bytes(raw)
        info["signals"][arm] = dict(sha256=sha(raw), pcm_sha256=pcm_sha(block))
    assert verify_audio(tmp_path, info) == "v3_d028"
    info["trace"]["route"] = "v4_d028"
    with pytest.raises(ValueError, match="Route mismatch"):
        verify_audio(tmp_path, info)
    (tmp_path / "v3.wav").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Unverified file"):
        verify_audio(tmp_path, info)

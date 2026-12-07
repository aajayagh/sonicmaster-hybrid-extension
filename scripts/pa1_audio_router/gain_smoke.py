"""Verify the historical gain rule with a reproducible quiet-input fixture."""
import csv
import json
from time import perf_counter

import numpy as np
import soundfile as sf

from audit import OUT, load_audio, process_one, resolve_path, save


def main():
    case = next(r for r in json.loads((OUT / "historical_smoke.json").read_text()) if r["route"] == "full_mix_P")
    with (OUT / "inputs_manifest.csv").open(encoding="utf-8-sig") as stream:
        row = next(r for r in csv.DictReader(stream) if r["sample_id"] == case["id"])
    s, rate = load_audio(resolve_path(row["path_s"]))
    fixture = OUT / "quiet_fixture.wav"
    sf.write(fixture, s * 0.01, rate, subtype="FLOAT")
    row.update(sample_id="quiet_fixture_out", path_x=str(fixture))
    destination = OUT / "quiet_fixture_out.wav"
    if destination.exists():
        destination = OUT / f"quiet_fixture_out_{perf_counter():.9f}.wav"
        row["sample_id"] = destination.stem
    start = perf_counter()
    route = process_one(row, str(OUT), str(OUT))
    measured = perf_counter() - start
    output, output_rate = load_audio(destination)
    assert route == "S" and rate == output_rate and np.array_equal(s, output)
    save("quiet_fixture.json", {"route": route, "fixture_gain_db": 40, "pcm_matches_s": True, "seconds": measured})


if __name__ == "__main__":
    main()

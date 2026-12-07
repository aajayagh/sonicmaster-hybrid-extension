"""Select a source-disjoint diagnostic Dev sample for the branch comparison."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/xband_routing_diagnostic"
FAMILIES = {
    "eq": {"bright", "dark", "airy", "boom", "clarity", "mud", "warm", "vocal", "mic"},
    "reverb": {"real", "big", "small", "mix"},
    "clipping": {"clip"},
}


def main():
    previous = json.loads((ROOT / "artifacts/xband_dev_replay.json").read_text())
    used = {r["source"] for r in previous}
    path = ROOT / "artifacts/pa1_audio_router/pilot/inputs_manifest.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split_ext"] == "dev"]
    random.Random(20261121).shuffle(rows)
    selected = []
    for family in (*FAMILIES, "multiple"):
        count = 0
        for row in rows:
            deg = set(row["degradation_types"].split("|"))
            applicable = len(deg) > 1 if family == "multiple" else len(deg) == 1 and deg <= FAMILIES[family]
            if not applicable or row["source_id"] in used or not row["path_x"] or not row["path_clean"]:
                continue
            selected.append({**row, "family": family})
            used.add(row["source_id"])
            count += 1
            if count == 3:
                break
        assert count == 3, (family, count)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(selected, indent=2), encoding="utf8")
    print([(r["sample_id"], r["family"]) for r in selected])


if __name__ == "__main__":
    main()

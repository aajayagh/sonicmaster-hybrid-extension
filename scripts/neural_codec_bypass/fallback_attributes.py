"""Score the previously identified PA1 fallback clips with upstream metrics."""
import ast
import json
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "artifacts/neural_codec_bypass/pilot"
AUDIO = ROOT / "outputs/random_listening_190/audio"


def evaluator():
    # Omit optional imports used only in the upstream batch/export driver.
    path = ROOT / "SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    tree.body = [
        node for node in tree.body
        if not (isinstance(node, ast.Import) and node.names[0].name in {"pandas", "pyroomacoustics"})
        and not (isinstance(node, ast.ImportFrom) and node.module == "tqdm")
    ]
    namespace = {"__name__": "attribute_metrics"}
    exec(compile(tree, str(path), "exec"), namespace)
    return namespace["evaluate_sample"]


def main():
    evaluate = evaluator()
    records = []
    for row in json.loads((PILOT / "robot_pa1_vocal.json").read_text()):
        if not row["pa1_equals_sonicmaster"]:
            continue
        prefix = f"{row['id']}_{row['segment']:02d}"
        waves = []
        for variant in ("clean", "input", "sonicmaster"):
            wave, rate = sf.read(AUDIO / f"{prefix}_{variant}_raw.wav", dtype="float32", always_2d=True)
            assert rate == 44100 and wave.shape == (6 * rate, 2)
            waves.append(wave)
        deg = row["degradation"].split(" / ")[1]
        result = evaluate(*(w.mean(axis=1) for w in waves), [deg], *waves)[deg]
        errors = {}
        for key in result:
            if key.endswith("abs_error_before"):
                after = key.replace("_before", "_after")
                values = (result[key], result[after])
                errors[key.removesuffix("abs_error_before").rstrip("_") or "attribute"] = [
                    float(v) if np.isfinite(v) else None for v in values
                ]
        assert errors
        records.append(dict(id=row["id"], segment=row["segment"], degradation=deg,
                            kl_improved=row["kl"]["sonicmaster"] < row["kl"]["input"],
                            errors_input_then_sonicmaster=errors))
    (PILOT / "fallback_attributes.json").write_text(json.dumps(records, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

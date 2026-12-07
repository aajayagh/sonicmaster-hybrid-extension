"""Summarize correctly paired robot-vocal and PA1 evidence."""
import collections
import json
import statistics

from prepare import OUT, write


def main():
    mix = json.loads((OUT/"robot_pa1_mix.json").read_text())
    vocal = json.loads((OUT/"robot_pa1_vocal.json").read_text())
    assert len(vocal)==len({r["id"].split("_")[0] for r in mix})
    usable = [r for r in vocal if r["fine_vocal_mae_db"] is not None]
    fallback = [r for r in mix if r["pa1_equals_sonicmaster"]]
    group_results = {}
    for name, rows in (
        ("all",usable),
        ("pa1_equals_sonicmaster",[r for r in usable if r["pa1_equals_sonicmaster"]]),
        ("pa1_changed",[r for r in usable if not r["pa1_equals_sonicmaster"]]),
    ):
        both = []
        for row in rows:
            kl = row["kl"]
            err = row["fine_vocal_mae_db"]
            if err["input"] < err["sonicmaster"] and kl["sonicmaster"] < kl["input"]:
                both.append(row["id"])
        group_results[name] = dict(
            n=len(rows), both=len(both), ids=both,
            input_fine_better=sum(r["fine_vocal_mae_db"]["input"]<r["fine_vocal_mae_db"]["sonicmaster"] for r in rows),
            sonicmaster_kl_better=sum(r["kl"]["sonicmaster"]<r["kl"]["input"] for r in rows),
            pa1_fine_better=sum(r["fine_vocal_mae_db"]["pa1"]<r["fine_vocal_mae_db"]["sonicmaster"] for r in rows),
            pa1_fine_better_kl_within_10pct=sum(
                r["fine_vocal_mae_db"]["pa1"]<r["fine_vocal_mae_db"]["sonicmaster"]
                and r["kl"]["pa1"]<=1.1*r["kl"]["sonicmaster"] for r in rows),
            fine_median_db={k:statistics.median(r["fine_vocal_mae_db"][k] for r in rows)
                            for k in ("input","sonicmaster","pa1")} if rows else {},
            both_margin_10pct=sum(
                r["fine_vocal_mae_db"]["input"]<=0.9*r["fine_vocal_mae_db"]["sonicmaster"]
                and r["kl"]["sonicmaster"]<=0.9*r["kl"]["input"] for r in rows),
        )
    result = dict(
        segments=len(mix), samples=len({r["id"] for r in mix}), measured_sources=len(vocal),
        pa1_same_segments=len(fallback), pa1_same_samples=len({r["id"] for r in fallback}),
        mix_kl_sonicmaster_better_than_input=sum(r["kl"]["sonicmaster"]<r["kl"]["input"] for r in mix),
        mix_kl_by_degradation=dict(collections.Counter(r["degradation"] for r in fallback)),
        vocal=group_results,
    )
    write("robot_pa1_summary.json",result)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()

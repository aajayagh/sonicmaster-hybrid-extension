"""Index only Git metadata and approved historical ledgers. No score or waveform loading."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

PANEL = "ba76cb19200a248070b121c166103a7fe9bacc25"
HYBRID = "bffa58874e887d649e992192a2d9537150a7adc9"
REGISTRIES = ["runs", "v14-runs", "v15-runs", "v16-runs", "v20-runs", "v22-runs"]
FORBIDDEN = re.compile(r"confirm[_-]?1960|locked[_-]?confirm|official[_-]?test|kaggle.profiles|credentials|secret|token|ballot", re.I)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args]).decode()


def catalog(root, revision, private=False):
    """Do not open the files. Group large shard trees by the corresponding experiment."""
    roots = ["docs", "results", "outputs", "registry"] if private else ["docs", "artifacts", "learn"]
    groups = {}
    for item in git(root, "ls-tree", "-rz", revision, "--", *roots).split("\0"):
        if not item:
            continue
        meta, name = item.split("\t", 1)
        if FORBIDDEN.search(name):
            continue
        parts = name.split("/")
        if Path(name).suffix.lower() not in {".md", ".json", ".csv", ".tsv", ".jsonl"}:
            continue
        if parts[0] == "outputs":
            prefix = min(len(parts)-1, 4 if parts[1] == "lanes" else 3)
        elif parts[0] == "artifacts":
            prefix = min(len(parts)-1, 6 if "post_c3b" in parts else 4)
        else:
            prefix = min(len(parts)-1, 3 if "lanes" in parts else 2)
        key = "/".join(parts[:prefix])
        bucket = groups.setdefault(key, [0, []])
        bucket[0] += 1
        if re.search(r"(?i)(?:report|summary|verdict|handoff|analysis|paper_results|decision|paired|results_table)[^/]*\.(?:md|json|csv)$", parts[-1]):
            bucket[1].append((name, meta.split()[-1]))
    for key, (total, anchors) in sorted(groups.items()):
        first, obj = min(anchors, key=lambda p: (len(p[0]), p[0]), default=("", ""))
        yield (revision, key, total, len(anchors), first, obj, "historical / exclude from new confirmation")


def ledger(root):
    for reg in REGISTRIES:
        name = "registry/" + reg + ".jsonl"
        for ix, line in enumerate(git(root, "show", f"{PANEL}:{name}").splitlines(), 1):
            row = json.loads(line)
            run = str(row.get("run_id") or row.get("event_id") or "")
            if FORBIDDEN.search(run):
                run = "restricted historical record"
            if not re.fullmatch(r"[a-zA-Z0-9_.:/ +@-]{0,180}", run):
                run = "see pinned record"
            yield (name, ix, run, row.get("kind", ""), row.get("phase", ""), row.get("status", ""),
                   "event only / no new inference / ineligible as fresh data")


def save(path, columns, rows):
    import io
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    payload = data.getvalue().encode()
    if path.exists():
        if path.read_bytes() != payload:
            raise FileExistsError(path)
    else:
        with path.open("xb") as f:
            f.write(payload)
    print(path.name, len(payload.splitlines()) - 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--private-panel", action="store_true")
    args = parser.parse_args()
    rev = PANEL if args.private_panel else HYBRID
    args.dest.mkdir(parents=True, exist_ok=True)
    if args.private_panel:
        save(args.dest/"registry_events.csv",
             ["registry", "line", "run_id", "kind", "phase", "historical_status", "use"], ledger(args.root))
    save(args.dest/"historical_paths.csv",
         ["snapshot", "tree", "metadata_files", "summary_files", "sample_anchor", "git_blob", "use"],
         catalog(args.root, rev, args.private_panel))


if __name__ == "__main__":
    main()

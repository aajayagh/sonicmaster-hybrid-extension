"""Generate the local project index without moving sources or data."""
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "INDEX.md"


def group(p):
    top, sub = p.parts[:2]
    if top == "artifacts":
        return "05 · Kết quả / " + "/".join(p.parts[1:3])
    if top == "docs":
        return "06 · " + ("/".join(p.parts[1:-1]) or "Nghiên cứu")
    if top == "output":
        return "07 · Bản xuất"
    if top == "kaggle_pipeline":
        return "01 · Kaggle"
    if len(p.parts) == 2:
        return "01 · Tái lập và tiện ích"
    if sub != "extension":
        return "02 · " + sub
    name = p.name.lower().replace("v48_", "v4_8_").replace("v54_", "v5_4_").replace("v53_", "v5_3_")
    for key in ("v4_8", "v5_4", "v5_3", "v6", "v5", "v4", "v3", "v2"):
        if key in name:
            return "03 · " + key.upper().replace("_", ".")
    return "04 · " + ("Chấm điểm" if name.startswith(("eval", "compute", "score")) else "Script khác")


def build():
    groups = {}
    for folder in ("scripts", "kaggle_pipeline", "docs", "output", "artifacts"):
        for p in (ROOT / folder).rglob("*"):
            if folder == "artifacts":
                if p.name not in {"summary.json", "guards.csv", "guard_audit.json", "RESULTS.md", "candidate.json", "bootstrap_ci.json"}:
                    continue
            elif p.suffix.lower() not in {".py", ".ps1", ".sh", ".ipynb", ".md", ".tex", ".pdf", ".pptx", ".docx", ".csv"}:
                continue
            if p == OUT or not p.is_file():
                continue
            rel = p.relative_to(ROOT)
            groups.setdefault(group(rel), []).append(rel.as_posix())
    lines = ["# Mục lục trên máy", "", "[Về dự án](../README.md) · [Nhật ký](../SONICMASTER_DIARY.md)", "",
             "Bao gồm cả file chưa đưa lên Git. Chạy lại python scripts/build_local_index.py khi có kết quả mới.", ""]
    if (ROOT / "output/PRESENTATIONS.md").is_file():
        lines += ["[Mở slide và báo cáo thuyết trình](PRESENTATIONS.md)", ""]
    sections = sorted(groups.items())
    lines += [f"- [{tag} ({len(paths)})](#part-{i})" for i, (tag, paths) in enumerate(sections)]
    for i, (tag, paths) in enumerate(sections):
        lines += ["", f'<a id="part-{i}"></a>', ""]
        lines += [f"## {tag} ({len(paths)})", ""]
        lines += [f"- [{p}](../{quote(p)})" for p in sorted(paths)]
        lines.append("")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(OUT, sum(map(len, groups.values())))


if __name__ == "__main__":
    build()

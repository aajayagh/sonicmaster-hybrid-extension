"""Render the Vietnamese report from completed, source-validated statistics."""

import argparse
import json

from kaggle_control import ROOT, check_workspace

GROUPS = {
    "all": "All",
    "reverb": "Reverb",
    "non_reverb": "Non-Reverb",
    "clip": "Clip",
    "single": "Single",
    "multiple": "Multiple",
}
W4 = ("input", "A0_gt", "v3_gt", "A0_blind", "v3_blind")


def number(x, signed=False):
    return (
        format(float(x), "+.4f" if signed else ".4f")
        .replace(".", ",")
        .replace("-", "−")
    )


def estimate(r, signed=False, ci=True):
    if r is None:
        return "—"
    out = number(r["estimate"], signed)
    if ci and r["ci95"] is not None:
        out += (
            " ["
            + number(r["ci95"][0], signed)
            + " đến "
            + number(r["ci95"][1], signed)
            + "]"
        )
    return out


def table(head, rows):
    return "\n".join(
        [
            "| " + " | ".join(head) + " |",
            "|" + "|".join("---" for _ in head) + "|",
            *["| " + " | ".join(map(str, r)) + " |" for r in rows],
        ]
    )


def threshold(r):
    if r is None:
        return "—"
    return "Đạt" if r["estimate"] >= -0.05 else "Dưới ngưỡng"


def blind(d):
    groups = d["groups"]
    allg = groups["all"]
    key = "v3_blind-vs-v3_gt"
    primary = allg["contrasts"][key]
    hybrid = allg["contrasts"]["v3_blind-vs-A0_blind"]
    direct, base = primary["pq"], hybrid["pq"]
    counts = d["guards"]["fail_counts"]
    failed = [k for k, v in d["guards"]["rules"].items() if "v3_blind" in v["failed"]]
    guard_text = (
        f"Trên {allg['sources']} nguồn và {allg['clips']} clip, v3 với prompt chung trượt "
        f"{counts['v3_blind']} guard. Với prompt gốc, v3 trượt {counts['v3_gt']} guard."
    )
    if failed:
        guard_text += (
            " Các guard trượt với prompt chung gồm "
            + ", ".join(f"`{k}`" for k in failed)
            + "."
        )
    ci_note = ""
    if base["ci95"] is not None:
        lo, hi = base["ci95"]
        if hi < -0.05:
            ci_note = " Toàn bộ CI95 nằm dưới ngưỡng −0,05 PQ."
        elif lo > -0.05:
            ci_note = " Toàn bộ CI95 nằm trên ngưỡng −0,05 PQ."
        else:
            ci_note = " CI95 chứa ngưỡng −0,05 PQ."
    checks = [
        ("pq", "ΔPQ", estimate(direct, True), "≤ −0,05 và cận trên CI95 < 0"),
        (
            "ssim",
            "ΔMel-SSIM",
            estimate(primary["ssim"], True),
            "≤ −0,02 và cận trên CI95 < 0",
        ),
        (
            "guards",
            "Số guard trượt",
            f"{counts['v3_gt']} → {counts['v3_blind']}",
            "Tăng khi dùng prompt chung",
        ),
        (
            "radar_auroc",
            "ΔAUROC reverb",
            estimate(d["radar_auc"]["blind-minus-gt"], True),
            "< −0,05",
        ),
    ]
    pieces = [
        "## W4 — Blind-Prompt trên Dev 280",
        guard_text,
        (
            f"Khi đổi từ prompt gốc sang prompt chung, PQ của v3 thay đổi {estimate(direct, True)}. "
            f"Khi cả hai cùng dùng prompt chung, v3 trừ A0 có ΔPQ {estimate(base, True)}.{ci_note} "
            f"Cùng phép so này cho ΔMel-SSIM {estimate(hybrid['ssim'], True)} và ΔFAD-CLAP {estimate(hybrid['fad_clap'], True)}."
        ),
        "### Bốn điều kiện cảnh báo trên All",
        table(
            [
                "Chỉ số",
                "Prompt chung so với prompt gốc của v3",
                "Điều kiện đã đăng ký",
                "Kích hoạt",
            ],
            [
                [label, value, cutoff, "Có" if flag in d["alert_reasons"] else "Không"]
                for flag, label, value, cutoff in checks
            ],
        ),
        (
            f"Các khoảng trong ngoặc vuông là CI95 BCa ghép cặp theo nguồn, B = 2.000, seed {d['bootstrap']['seed']}. "
            "Cột ngưỡng so ước lượng điểm ΔPQ với −0,05. Tất cả arm được chấm mới trong cùng lượt của từng scorer. "
            f"Checkpoint Audiobox thực chấm có SHA-256 `{d['provenance']['perceptual']['weight_sha256']['audiobox_checkpoint.pt']}`."
        ),
        "### Điểm đo mới trên All",
    ]
    values = []
    for a in W4:
        s = allg["arms"][a]
        comparison = {
            "v3_gt": "v3_gt-vs-A0_gt",
            "v3_blind": "v3_blind-vs-A0_blind",
        }.get(a)
        delta = allg["contrasts"][comparison]["pq"] if comparison else None
        values.append(
            [
                a,
                "40 / 280",
                estimate(s["ssim"]),
                estimate(s["kl1000"]),
                estimate(s["fad_clap"]),
                estimate(s["pq"]),
                estimate(s.get("reverb_msd")),
                estimate(delta, True),
                threshold(delta),
            ]
        )
    pieces.append(
        table(
            [
                "Arm",
                "Nguồn / clip",
                "Mel-SSIM",
                "Mel-KL×1000",
                "FAD-CLAP",
                "PQ",
                "Reverb MSD",
                "ΔPQ so với A0 cùng prompt",
                "Ngưỡng −0,05",
            ],
            values,
        )
    )
    absolute_fad = [allg["arms"][arm]["fad_clap"] for arm in W4]
    outside = sum(
        r["ci95"] is not None and not r["ci95"][0] <= r["estimate"] <= r["ci95"][1]
        for r in absolute_fad
    )
    if outside:
        pieces.append(
            f"Trên All, ước lượng điểm FAD-CLAP tuyệt đối nằm ngoài khoảng BCa của chính nó ở {outside}/{len(W4)} arm. "
            "Các khoảng cho ΔFAD-CLAP trong những bảng dưới lấy hiệu giữa hai arm ở từng lần rút lại nguồn."
        )
    for contrast in (
        key,
        "v3_blind-vs-A0_blind",
        "A0_blind-vs-A0_gt",
        "v3_gt-vs-A0_gt",
    ):
        alt, base_name = contrast.split("-vs-")
        pieces.append(f"### {alt} trừ {base_name}")
        values = []
        for name, label in GROUPS.items():
            g = groups[name]
            c = g["contrasts"][contrast]
            values.append(
                [
                    label,
                    f"{g['sources']} / {g['clips']}",
                    *[
                        estimate(c.get(k), True)
                        for k in ("pq", "ssim", "kl1000", "fad_clap", "reverb_msd")
                    ],
                    threshold(c["pq"])
                    if contrast in ("v3_gt-vs-A0_gt", "v3_blind-vs-A0_blind")
                    else "—",
                ]
            )
        pieces.append(
            table(
                [
                    "Nhóm",
                    "Nguồn / clip",
                    "ΔPQ",
                    "ΔMel-SSIM",
                    "ΔMel-KL×1000",
                    "ΔFAD-CLAP",
                    "ΔReverb MSD",
                    "Ngưỡng −0,05 PQ",
                ],
                values,
            )
        )
    pieces.append(
        "MSD chỉ dùng các clip có reverb trong từng hàng. FAD của mỗi nhóm và mỗi lần bootstrap đều tính từ embedding gộp."
    )
    auc = d["radar_auc"]
    pieces.extend(
        [
            "### Radar và 15 guard",
            f"AUROC reverb từ u_loc là {estimate(auc['v3_gt'])} khi dùng prompt gốc và {estimate(auc['v3_blind'])} khi dùng prompt chung. Hiệu là {estimate(auc['blind-minus-gt'], True)}.",
        ]
    )
    values = []
    for name, label in GROUPS.items():
        g = groups[name]
        guard = g.get("guards", d["guards"] if name == "all" else None)
        counts = guard["fail_counts"] if guard else {}
        values.append(
            [
                label,
                f"{g['sources']} / {g['clips']}",
                estimate(g["arms"]["v3_gt"]["u_eff"]),
                estimate(g["arms"]["v3_blind"]["u_eff"]),
                counts.get("v3_gt", "—"),
                counts.get("v3_blind", "—"),
            ]
        )
    pieces.append(
        table(
            [
                "Nhóm",
                "Nguồn / clip",
                "u_eff v3_gt",
                "u_eff v3_blind",
                "Guard trượt gt",
                "Guard trượt blind",
            ],
            values,
        )
    )
    values = []
    for attr, item in d["guards"]["rules"].items():
        norm = item["normalized"]
        values.append(
            [
                attr,
                item["n"],
                "Có" if item["eligible"] else "Không",
                number(norm["v3_gt"], True) if "v3_gt" in norm else "—",
                number(norm["v3_blind"], True) if "v3_blind" in norm else "—",
                ", ".join(a for a in item["failed"] if a in ("v3_gt", "v3_blind"))
                or "—",
            ]
        )
    pieces.append(
        table(
            [
                "Guard All",
                "Clip",
                "Đủ điều kiện",
                "Hiệu chuẩn hóa v3_gt",
                "Hiệu chuẩn hóa v3_blind",
                "Arm v3 trượt",
            ],
            values,
        )
    )
    common = d["guards_common_gt"]["fail_counts"]
    pieces.append(
        "Bảng guard dùng A0 cùng prompt làm mốc. Trong phép kiểm phụ lấy A0_gt làm mốc chung, "
        f"v3_gt trượt {common['v3_gt']} guard, v3_blind trượt {common['v3_blind']} và A0_blind trượt {common['A0_blind']}. "
        "[Điểm và CI theo nhóm](../../artifacts/v36/blind_prompt/summary.json) · [Từng clip](../../artifacts/v36/blind_prompt/per_clip.csv)"
    )
    for ref in d.get("score_kernels", []):
        if "/sc203-v36-dev-spectral-" in ref:
            folder = "spectral_" + ref.rsplit("-", 1)[-1]
            if (
                ROOT / "artifacts/v36/blind_prompt" / folder / "spectral.json"
            ).is_file():
                pieces.append(
                    f"[Phổ và lỗi guard từng clip](../../artifacts/v36/blind_prompt/{folder}/spectral.json) · "
                    f"[Radar từng clip](../../artifacts/v36/blind_prompt/{folder}/radar.json)"
                )
    return "\n\n".join(pieces)


def medley(d):
    groups = d["groups"]
    total = groups["all"]
    cs = total["contrasts"]
    pq = cs["v3-vs-A0"]["pq"]
    position = "đạt" if pq["estimate"] >= -0.05 else "nằm dưới"
    sections = [
        "## MedleyDB — Đo ngoài miền",
        (
            f"Trên {total['sources']} bài và {total['clips']} clip, v3 **{position} ngưỡng −0,05 PQ** của nhóm. "
            f"ΔPQ ghép với A0 là {estimate(pq, True)}."
        ),
    ]
    if "v3_gamma1-vs-A0" in cs:
        delta = cs["v3_gamma1-vs-A0"]["pq"]
        comparison = (
            f"Với γ=1, ΔPQ so với A0 là {estimate(delta, True)}. "
            f"Ước lượng điểm **{threshold(delta).lower()}**."
        )
        if "v3_gamma1-vs-v3" in cs:
            comparison += f" Hiệu PQ ghép theo bài giữa γ=1 và v3 là {estimate(cs['v3_gamma1-vs-v3']['pq'], True)}."
        sections.append(comparison + " Thảo Anh quyết định γ.")
    if total["sources"] < 5:
        sections.append(
            "CI95 BCa lấy mẫu ghép theo bài 2.000 lần, seed 20261119. Với hai bài Sample, các khoảng chỉ mang tính mô tả. "
            "Ba đoạn 30 s còn thiếu để đo đủ bộ năm bài. [Nguồn đang thiếu](BLOCKED_FOR_BAO.md)"
        )
    else:
        sections.append(
            "Năm bài là đơn vị độc lập. Các khoảng theo nguồn chỉ mang tính mô tả ở cỡ mẫu này."
        )
    values = []
    for key in ["all", *sorted(k for k in groups if k.startswith("source_id/"))]:
        g = groups[key]
        for a, s in g["arms"].items():
            k = a + "-vs-A0"
            delta = g["contrasts"].get(k, {}).get("pq")
            values.append(
                [
                    key.removeprefix("source_id/"),
                    a,
                    f"{g['sources']} / {g['clips']}",
                    *[
                        estimate(s.get(m), ci=key == "all")
                        for m in ("ssim", "kl1000", "fad_clap", "pq", "reverb_msd")
                    ],
                    estimate(delta, True, ci=key == "all"),
                    threshold(delta),
                ]
            )
    sections.append(
        table(
            [
                "Bài / tổng",
                "Arm",
                "Nguồn / clip",
                "Mel-SSIM",
                "Mel-KL×1000",
                "FAD-CLAP",
                "PQ",
                "Reverb MSD",
                "ΔPQ với A0",
                "Ngưỡng −0,05",
            ],
            values,
        )
    )
    vol = groups["case/volume"]["arms"]["input"]["ssim"]
    stereo = groups["case/stereo"]["arms"]["input"]["ssim"]
    sections.append(
        "Mel-SSIM ngay ở input là "
        + estimate(vol, ci=False)
        + " cho volume và "
        + estimate(stereo, ci=False)
        + " cho stereo. Scorer cộng hai kênh thành mono và chuẩn hóa theo đỉnh, nên hai hàng này có thể gần 1 ngay trước phục hồi."
    )
    a0 = total["arms"]["A0"]["pq"]["estimate"]
    if abs(a0 - 7.6707) > 0.02:
        sections.append("**regenerated, không so trực tiếp với số cũ**")
    sections.extend(
        [
            "[Điểm đo mới và CI](../../artifacts/v36/medley/summary.json) · [Từng clip](../../artifacts/v36/medley/per_clip.csv)",
        ]
    )
    return "\n\n".join(sections)


def main(panel):
    check_workspace()
    task = "blind_prompt" if panel == "dev" else "medley"
    source = ROOT / "artifacts/v36" / task / "summary.json"
    d = json.loads(source.read_text())
    if d["panel"] != panel or d["bootstrap"]["B"] != 2000:
        raise ValueError("Unexpected panel or bootstrap")
    text = blind(d) if panel == "dev" else medley(d)
    report = ROOT / "docs/v36/REPORT_V36.md"
    current = report.read_text()
    begin = f"<!-- V36 {task} BEGIN -->"
    end = f"<!-- V36 {task} END -->"
    section = f"{begin}\n{text}\n{end}"
    if begin in current:
        start = current.index(begin)
        stop = current.index(end, start) + len(end)
        current = current[:start] + section + current[stop:]
    else:
        current = current.rstrip() + "\n\n" + section + "\n"
    if panel == "dev":
        current = current.removeprefix("BLIND_PROMPT_ALERT\n\n")
        if d["BLIND_PROMPT_ALERT"]:
            current = "BLIND_PROMPT_ALERT\n\n" + current
    report.write_text(current)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=("dev", "medley"))
    main(p.parse_args().panel)

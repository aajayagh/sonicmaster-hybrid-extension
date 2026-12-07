"""Generate 11 illustrated SVG figures + real V5-BlindRoute-v3 checkpoint/clip data for HYBRID_V5_BOOK."""
from __future__ import annotations

import base64
import html
import io
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F
from PIL import Image

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.v4_8_phase_utility import BANDS_4, upsample_gate_to_stft  # noqa: E402
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_models import (  # noqa: E402
    BAND_WIDTHS,
    compress_stft,
    compute_track_norm,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)
from scripts.extension.v5_core import (  # noqa: E402
    EQ_BANDS_6,
    V5BlindRouteNet,
    extract_standalone_blind_features,
)

SR = 44100
FIG_DIR = ROOT / "docs/v5_book/figures"
CKPT_V3 = ROOT / "artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt"
MANIFEST_DEV280 = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
STAGE1_SUMMARY = ROOT / "artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/summary.json"
DEV_V3_SUMMARY = ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/summary.json"

FONT = "Segoe UI, Inter, Arial, sans-serif"
MONO = "Consolas, Courier New, monospace"


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def svg_header(w: int, h: int, title: str, bg: str = "#ffffff") -> list[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(title)}">',
        "<defs>",
        '  <marker id="arr-dark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/></marker>',
        '  <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/></marker>',
        '  <marker id="arr-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#ea580c"/></marker>',
        '  <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#16a34a"/></marker>',
        '  <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626"/></marker>',
        '  <marker id="arr-purple" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#7c3aed"/></marker>',
        '  <filter id="shadow" x="-4%" y="-4%" width="108%" height="108%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.08"/>'
        "</filter>",
        "</defs>",
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg}" rx="12"/>',
    ]


def text(
    x: float,
    y: float,
    s: str,
    size: int = 14,
    fill: str = "#0f172a",
    weight: str = "normal",
    anchor: str = "start",
    mono: bool = False,
) -> str:
    if weight in ("middle", "end", "start"):
        anchor = weight
        weight = "normal"
    ff = MONO if mono else FONT
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{ff}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>'
    )


def box(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str = "#f8fafc",
    stroke: str = "#cbd5e1",
    rx: int = 10,
    sw: float = 1.6,
    shadow: bool = True,
    dash: str | None = None,
) -> str:
    flt = ' filter="url(#shadow)"' if shadow else ""
    dsh = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{flt}{dsh}/>'
    )


def line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    stroke: str = "#334155",
    sw: float = 2.0,
    marker: str | None = None,
    dash: str | None = None,
) -> str:
    mk = f' marker-end="url(#{marker})"' if marker else ""
    dsh = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{mk}{dsh}/>'


def write_svg(name: str, lines: list[str]) -> Path:
    lines.append("</svg>")
    out = FIG_DIR / name
    out.write_text("\n".join(lines), encoding="utf-8")
    ET.parse(str(out))
    return out


# ---------------------------------------------------------------------------
# Figure 1: Big Picture
# ---------------------------------------------------------------------------
def build_fig01() -> None:
    w, h = 1120, 620
    s = svg_header(w, h, "Bức tranh tổng thể Hybrid-V5")
    s.append(text(560, 38, "HÌNH 1. BỨC TRANH LỚN: TẠI SAO CẦN HYBRID-V5?", 21, "#0f172a", "bold", "middle"))
    s.append(text(560, 62, "Phối hợp hai chuyên gia bù trừ nhau mà KHÔNG dùng nhãn suy hao và KHÔNG dùng điểm PQ lúc train", 13.5, "#475569", "normal", "middle"))

    # Top row: 2 degradation families -> Input
    s.append(box(40, 88, 320, 150, "#eff6ff", "#3b82f6"))
    s.append(text(200, 114, "Nhóm 1: Suy hao TUYẾN TÍNH (Linear)", 15, "#1d4ed8", "bold", "middle"))
    s.append(text(60, 140, "• Lệch EQ: bright, dark, muddy, boom, warm...", 13, "#1e293b"))
    s.append(text(60, 162, "• Âm lượng / Động học nhẹ: volume, compression", 13, "#1e293b"))
    s.append(text(60, 184, "• Độ rộng Stereo: stereo, punch, mic", 13, "#1e293b"))
    s.append(text(60, 212, "-> Sóng gốc vẫn còn đủ thông tin để chỉnh thẳng!", 12.5, "#1e40af", "bold"))

    s.append(box(760, 88, 320, 150, "#fff7ed", "#f97316"))
    s.append(text(920, 114, "Nhóm 2: Suy hao PHI TUYẾN (Non-linear)", 15, "#c2410c", "bold", "middle"))
    s.append(text(780, 140, "• Vang phòng dài (Reverb: small, big, mix, real)", 13, "#1e293b"))
    s.append(text(780, 162, "• Vỡ đỉnh nặng / mất chóp sóng (Severe Clipping)", 13, "#1e293b"))
    s.append(text(780, 184, "• Mất chi tiết phổ cục bộ không thể đảo ngược", 13, "#1e293b"))
    s.append(text(780, 212, "-> Cần AI tạo sinh đoán lại âm thanh bị mất!", 12.5, "#9a3412", "bold"))

    # Input music box center top
    s.append(box(410, 110, 300, 108, "#f8fafc", "#64748b"))
    s.append(text(560, 138, "Bản nhạc suy hao đầu vào x(t)", 15, "#0f172a", "bold", "middle"))
    # mini waveform
    pts = []
    for i in range(60):
        px = 435 + i * 4.2
        py = 175 + math.sin(i * 0.45) * 16 * math.exp(-abs(i - 30) / 28.0)
        pts.append(f"{px:.1f},{py:.1f}")
    s.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#475569" stroke-width="2.2"/>')
    s.append(text(560, 206, "Stereo 44.1 kHz (2 kênh L/R)", 12, "#64748b", "normal", "middle"))

    # Two experts
    s.append(line(490, 218, 280, 290, "#2563eb", 2.4, "arr-blue"))
    s.append(line(630, 218, 840, 290, "#ea580c", 2.4, "arr-orange"))

    s.append(box(50, 294, 430, 162, "#f0fdf4", "#16a34a"))
    s.append(text(265, 322, "Nhánh P: Bộ lọc phân biệt (Discriminative Filter)", 15, "#15803d", "bold", "middle"))
    s.append(text(265, 344, "Xử lý trực tiếp trên miền STFT tuyến tính", 13, "#166534", "bold", "middle"))
    s.append(text(70, 370, "✓ Bảo toàn pha & cấu trúc sóng (SSIM ~ 0.82–0.83)", 13, "#1e293b"))
    s.append(text(70, 392, "✓ Sửa EQ, stereo, volume chính xác (không tạo artifact)", 13, "#1e293b"))
    s.append(text(70, 414, "✗ Không tự tái tạo được vang reverb dài & đỉnh vỡ nặng", 13, "#b91c1c"))
    s.append(text(70, 438, "   (Đầu ra F_w & r_ms, 1.95M tham số huấn luyện)", 12, "#475569"))

    s.append(box(640, 294, 430, 162, "#fff7ed", "#ea580c"))
    s.append(text(855, 322, "Nhánh S: Mô hình tạo sinh (SonicMaster)", 15, "#c2410c", "bold", "middle"))
    s.append(text(855, 344, "Flow Matching trong không gian ẩn VAE", 13, "#9a3412", "bold", "middle"))
    s.append(text(660, 370, "✓ Khử vang tốt, tái tạo tín hiệu mất (All PQ = 7.645)", 13, "#1e293b"))
    s.append(text(660, 392, "✗ Nút thắt VAE + Flow Matching làm trôi pha (SSIM = 0.606)", 13, "#b91c1c"))
    s.append(text(660, 414, "✗ Dễ sai lệch bright hoặc hẹp stereo trên vùng nhạc sạch", 13, "#b91c1c"))
    s.append(text(660, 438, "   (Đóng băng 100%, không fine-tune lại SonicMaster)", 12, "#475569"))

    # Converge to V5 BlindRoute
    s.append(line(265, 456, 420, 502, "#16a34a", 2.4, "arr-green"))
    s.append(line(855, 456, 700, 502, "#ea580c", 2.4, "arr-orange"))

    s.append(box(140, 504, 840, 96, "#faf5ff", "#7c3aed", sw=2.2))
    s.append(text(560, 532, "HYBRID-V5 (V5-BlindRoute-v3): Người Điều Phối Thông Minh & Mù Nhãn", 16, "#6d28d9", "bold", "middle"))
    s.append(text(560, 557, "1) Radar mù u(t,f) tự phát hiện vùng nào P thua S   |   2) Chỉ gọi S ở nơi thực sự cần, giữ nguyên P ở chỗ còn sạch", 13, "#1e293b", "normal", "middle"))
    s.append(text(560, 581, "Thành tích Dev 280:  0 nhãn suy hao · 0 PQ khi train · SSIM 0.8089 · PQ 7.5737 · FAD 0.1037 · 15/15 Guard PASS", 13, "#5b21b6", "bold", "middle"))
    write_svg("fig01_big_picture.svg", s)


# ---------------------------------------------------------------------------
# Figure 2: DSP Basics
# ---------------------------------------------------------------------------
def build_fig02() -> None:
    w, h = 1120, 610
    s = svg_header(w, h, "4 bước biến âm thanh thành số phức STFT")
    s.append(text(560, 36, "HÌNH 2. TỪ SÓNG ÂM THANH ĐẾN MA TRẬN SỐ PHỨC (4 BƯỚC CƠ BẢN)", 20, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Mọi phép toán trong Hybrid-V5 đều xoay quanh 4 bước biến đổi tín hiệu này", 13, "#475569", "normal", "middle"))

    # Panel 1: L/R Stereo
    s.append(box(35, 85, 245, 225, "#f8fafc", "#3b82f6"))
    s.append(text(157, 112, "Bước 1: Sóng Stereo L / R", 14.5, "#1d4ed8", "bold", "middle"))
    s.append(text(157, 134, "44.100 mẫu mỗi giây (44.1 kHz)", 12, "#475569", "normal", "middle"))
    # L wave
    s.append(text(52, 165, "L", 13, "#2563eb", "bold"))
    p_l = " ".join(f"{72 + i*2.8:.1f},{165 + math.sin(i*0.35)*18:.1f}" for i in range(65))
    s.append(f'<polyline points="{p_l}" fill="none" stroke="#2563eb" stroke-width="2"/>')
    # R wave
    s.append(text(52, 225, "R", 13, "#0891b2", "bold"))
    p_r = " ".join(f"{72 + i*2.8:.1f},{225 + math.sin(i*0.35 + 0.8)*16:.1f}" for i in range(65))
    s.append(f'<polyline points="{p_r}" fill="none" stroke="#0891b2" stroke-width="2"/>')
    s.append(text(157, 275, "Đầu vào: x(t), s(t) shape (B, 2, N)", 12, "#0f172a", "bold", "middle", mono=True))
    s.append(text(157, 295, "1 clip 30s = 1.320.960 mẫu", 11.5, "#64748b", "normal", "middle"))

    s.append(line(280, 198, 305, 198, "#334155", 2.2, "arr-dark"))

    # Panel 2: Mid/Side
    s.append(box(308, 85, 245, 225, "#f0fdf4", "#16a34a"))
    s.append(text(430, 112, "Bước 2: Đổi sang Mid / Side", 14.5, "#15803d", "bold", "middle"))
    s.append(text(430, 134, "Tách Tâm (giọng, bass) & Độ rộng", 12, "#475569", "normal", "middle"))
    s.append(box(326, 150, 209, 55, "#dcfce7", "#86efac", rx=7, shadow=False))
    s.append(text(430, 173, "M = (L + R) / √2", 14, "#166534", "bold", "middle", mono=True))
    s.append(text(430, 194, "Trung tâm (âm giống nhau ở L, R)", 11.5, "#15803d", "normal", "middle"))
    s.append(box(326, 215, 209, 55, "#dcfce7", "#86efac", rx=7, shadow=False))
    s.append(text(430, 238, "S = (L - R) / √2", 14, "#166534", "bold", "middle", mono=True))
    s.append(text(430, 259, "Hai bên (độ rộng stereo, vang)", 11.5, "#15803d", "normal", "middle"))
    s.append(text(430, 295, "Bảo toàn năng lượng tuyệt đối (1/√2)", 11.5, "#475569", "normal", "middle"))

    s.append(line(553, 198, 578, 198, "#334155", 2.2, "arr-dark"))

    # Panel 3: STFT
    s.append(box(581, 85, 250, 225, "#fff7ed", "#f97316"))
    s.append(text(706, 112, "Bước 3: Biến đổi STFT", 14.5, "#c2410c", "bold", "middle"))
    s.append(text(706, 134, "n_fft=2048 (~46.4ms), hop=512 (~11.6ms)", 11.5, "#475569", "normal", "middle"))
    # Draw grid (T x F)
    gx, gy = 620, 152
    for row in range(6):
        for col in range(10):
            shade = ["#fed7aa", "#fdba74", "#fb923c", "#f97316", "#ea580c"][(row * 3 + col * 2) % 5]
            s.append(f'<rect x="{gx + col*18}" y="{gy + row*16}" width="16" height="14" fill="{shade}" rx="2"/>')
    s.append(text(608, 200, "1025", 11, "#9a3412", "bold", "end"))
    s.append(text(608, 214, "tần số", 10.5, "#9a3412", "normal", "end"))
    s.append(text(710, 265, "T khung thời gian ->", 11.5, "#9a3412", "bold", "middle"))
    s.append(text(706, 290, "Z shape: (B, 2, 1025, T) phức", 12, "#0f172a", "bold", "middle", mono=True))

    s.append(line(831, 198, 856, 198, "#334155", 2.2, "arr-dark"))

    # Panel 4: Complex plane
    s.append(box(859, 85, 230, 225, "#faf5ff", "#7c3aed"))
    s.append(text(974, 112, "Bước 4: Mỗi ô = Số Phức", 14.5, "#6d28d9", "bold", "middle"))
    s.append(text(974, 134, "Z = a + bi = |Z| · u", 13, "#5b21b6", "bold", "middle", mono=True))
    cx, cy = 945, 220
    # axes
    s.append(line(cx - 58, cy, cx + 68, cy, "#94a3b8", 1.2, "arr-dark"))
    s.append(line(cx, cy + 52, cx, cy - 62, "#94a3b8", 1.2, "arr-dark"))
    s.append(text(cx + 72, cy + 4, "Re(a)", 11, "#64748b"))
    s.append(text(cx + 6, cy - 58, "Im(b)", 11, "#64748b"))
    # unit circle dashed
    s.append(f'<circle cx="{cx}" cy="{cy}" r="36" fill="none" stroke="#a78bfa" stroke-width="1.3" stroke-dasharray="4,3"/>')
    # Vector Z at 36 deg, length 58
    ang = math.radians(38)
    zx = cx + 58 * math.cos(ang)
    zy = cy - 58 * math.sin(ang)
    ux = cx + 36 * math.cos(ang)
    uy = cy - 36 * math.sin(ang)
    s.append(line(cx, cy, zx, zy, "#7c3aed", 2.8, "arr-purple"))
    s.append(f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="4.5" fill="#16a34a"/>')
    s.append(text(zx + 4, zy - 4, "Z (|Z| = độ dài)", 11.5, "#6d28d9", "bold"))
    s.append(text(ux + 6, uy + 14, "u = pha đơn vị", 11, "#15803d", "bold"))
    s.append(text(974, 295, "Nén: Zc = Z · |Z|^(0.3-1)", 11.5, "#475569", "middle", mono=True))

    # Bottom intuition box comparing Amplitude vs Phase and Power Compression
    s.append(box(35, 338, 1054, 248, "#f8fafc", "#cbd5e1"))
    s.append(text(55, 368, "TẠI SAO PHẢI HIỂU 4 KHÁI NIỆM NÀY TRƯỚC KHI HỌC HYBRID-V5?", 15, "#0f172a", "bold"))

    cards = [
        ("Biên độ |Z| (Magnitude)", "#2563eb", "#eff6ff",
         "Là 'độ to' ở từng tần số & thời điểm.",
         "Quyết định âm sắc (EQ sáng/tối) và",
         "năng lượng từng dải (bass, vocal, treble)."),
        ("Pha u = Z/|Z| (Unit Phase)", "#16a34a", "#f0fdf4",
         "Là mũi tên hướng trên vòng tròn bán kính 1.",
         "Quyết định độ nét gõ trống, chi tiết sóng",
         "và sự đồng bộ (SSIM). Lệch pha = sai lệch."),
        ("Nén lũy thừa |Z|^0.3", "#ea580c", "#fff7ed",
         "Âm thanh thật chênh nhau hàng nghìn lần.",
         "Lũy thừa 0.3 làm dịu phần quá to, giúp",
         "Encoder nhìn rõ chi tiết âm lượng nhỏ (đuôi vang)."),
        ("Cân bằng mù rms_s / rms_y", "#7c3aed", "#faf5ff",
         "Nếu đoán lại volume sạch -> cần nhãn.",
         "V5 khớp tổng RMS đầu ra theo Teacher S,",
         "bảo toàn âm lượng chuẩn mà 0 cần nhãn!"),
    ]
    for i, (t1, col, bgc, l1, l2, l3) in enumerate(cards):
        bx = 55 + i * 258
        s.append(box(bx, 390, 240, 172, bgc, col, shadow=False))
        s.append(text(bx + 120, 418, t1, 13.5, col, "bold", "middle"))
        s.append(text(bx + 14, 448, l1, 12.2, "#1e293b"))
        s.append(text(bx + 14, 472, l2, 12.2, "#1e293b"))
        s.append(text(bx + 14, 496, l3, 12.2, "#1e293b"))
    write_svg("fig02_dsp_basics.svg", s)


# ---------------------------------------------------------------------------
# Figure 3: Phase-Penalty Collapse (H1)
# ---------------------------------------------------------------------------
def build_fig03() -> None:
    w, h = 1120, 560
    s = svg_header(w, h, "Hiện tượng Phase-Penalty Collapse (Giả thuyết H1)")
    s.append(text(560, 36, "HÌNH 3. HIỆN TƯỢNG SỤP ĐỔ DO PHẠT PHA (PHASE-PENALTY COLLAPSE — GIẢ THUYẾT H1)", 19, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Tại sao mạng V5-Base-CTF ghép thẳng số phức lại đóng chặt cổng và làm hỏng Reverb?", 13.5, "#475569", "normal", "middle"))

    # Left panel: Complex cancellation vs Decoupled
    s.append(box(40, 88, 520, 440, "#fef2f2", "#ef4444"))
    s.append(text(300, 118, "A. Cộng số phức ngây thơ (V5-Base-CTF)", 16, "#b91c1c", "bold", "middle"))
    s.append(text(300, 140, "Z_hat = (1 - g)·P + g·S   với P và S lệch pha lớn (~140°)", 12.5, "#7f1d1d", "middle", mono=True))

    cx, cy = 240, 290
    s.append(line(cx - 140, cy, cx + 170, cy, "#94a3b8", 1.2, "arr-dark"))
    s.append(line(cx, cy + 120, cx, cy - 120, "#94a3b8", 1.2, "arr-dark"))
    s.append(f'<circle cx="{cx}" cy="{cy}" r="105" fill="none" stroke="#cbd5e1" stroke-width="1.3" stroke-dasharray="4,4"/>')

    # P at 20 deg, r=105
    p_ang = math.radians(20)
    px, py = cx + 105 * math.cos(p_ang), cy - 105 * math.sin(p_ang)
    # S at 160 deg, r=105
    s_ang = math.radians(160)
    sx, sy = cx + 105 * math.cos(s_ang), cy - 105 * math.sin(s_ang)
    # 0.5P + 0.5S midpoint
    mx, my = (px + sx) / 2, (py + sy) / 2

    s.append(line(cx, cy, px, py, "#2563eb", 3.2, "arr-blue"))
    s.append(text(px + 8, py + 4, "P (pha giữ từ x)", 12.5, "#1d4ed8", "bold"))
    s.append(line(cx, cy, sx, sy, "#ea580c", 3.2, "arr-orange"))
    s.append(text(sx - 10, sy - 12, "S (pha diffusion trôi)", 12.5, "#c2410c", "bold", "end"))
    s.append(line(px, py, sx, sy, "#94a3b8", 1.3, dash="4,3"))
    s.append(line(cx, cy, mx, my, "#dc2626", 3.4, "arr-red"))
    s.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="5" fill="#dc2626"/>')
    s.append(text(mx + 12, my - 10, "0.5P + 0.5S bị LÕM BIÊN ĐỘ!", 12.5, "#b91c1c", "bold"))

    # Explanation box inside left
    s.append(box(65, 418, 470, 92, "#ffffff", "#fca5a5", rx=8, shadow=False))
    s.append(text(80, 442, "1. Hai mũi tên ngược hướng cộng vào nhau -> triệt tiêu nhau (hủy pha).", 12.5, "#1e293b"))
    s.append(text(80, 464, "2. Loss |Z_hat - Z_clean| phạt nặng bất kỳ sai lệch pha nào của S.", 12.5, "#1e293b"))
    s.append(text(80, 486, "3. Mạng học cách an toàn nhất: ĐÓNG GATE g về ~0.07 -> BỎ RƠI S!", 12.5, "#b91c1c", "bold"))

    # Right panel: Bar comparison CTF vs BlindRoute-v3
    s.append(box(590, 88, 490, 440, "#f8fafc", "#334155"))
    s.append(text(835, 118, "B. Bằng chứng đo đạc thật trên Reverb (N=106, Dev 280)", 15.5, "#0f172a", "bold", "middle"))

    # Bar group 1: Gate mở trên Reverb
    s.append(text(715, 165, "Gate mở trộn Teacher S (gm_eff)", 13.5, "#334155", "bold", "middle"))
    # baseline axis y=340, max height=140 for 0.60
    s.append(line(630, 340, 800, 340, "#64748b", 1.5))
    # CTF bar: 0.0697 -> h = 140 * (0.0697 / 0.6) = 16.3
    s.append(f'<rect x="655" y="{340 - 16:.1f}" width="48" height="16" fill="#ef4444" rx="4"/>')
    s.append(text(679, 316, "0.0697", 13, "#b91c1c", "bold", "middle"))
    s.append(text(679, 360, "Base-CTF", 12, "#475569", "bold", "middle"))
    # v3 bar: 0.4704 -> h = 140 * (0.4704 / 0.6) = 110
    s.append(f'<rect x="728" y="{340 - 110:.1f}" width="48" height="110" fill="#16a34a" rx="4"/>')
    s.append(text(752, 222, "0.4704", 13, "#15803d", "bold", "middle"))
    s.append(text(752, 360, "v3 (6.7×!)", 12, "#15803d", "bold", "middle"))

    # Bar group 2: Reverb PQ
    s.append(text(955, 165, "Điểm cảm nhận Reverb PQ (càng cao càng tốt)", 13.5, "#334155", "bold", "middle"))
    s.append(line(865, 340, 1050, 340, "#64748b", 1.5))
    # scale 6.4 -> 7.6 (span 1.2 -> 140px)
    # CTF: 6.7586 -> h = 140 * (6.7586 - 6.4)/1.2 = 41.8
    s.append(f'<rect x="895" y="{340 - 42:.1f}" width="48" height="42" fill="#ef4444" rx="4"/>')
    s.append(text(919, 290, "6.759", 13, "#b91c1c", "bold", "middle"))
    s.append(text(919, 360, "Base-CTF", 12, "#475569", "bold", "middle"))
    # v3: 7.4051 -> h = 140 * (7.4051 - 6.4)/1.2 = 117.3
    s.append(f'<rect x="970" y="{340 - 117:.1f}" width="48" height="117" fill="#16a34a" rx="4"/>')
    s.append(text(994, 215, "7.405", 13, "#15803d", "bold", "middle"))
    s.append(text(994, 360, "v3 (+0.65)", 12, "#15803d", "bold", "middle"))

    s.append(box(615, 392, 440, 118, "#f0fdf4", "#86efac", rx=8, shadow=False))
    s.append(text(632, 418, "Ngoài Reverb, Base-CTF còn vi phạm 3/15 bộ kiểm định:", 13, "#0f172a", "bold"))
    s.append(text(632, 442, "• Hỏng bright, stereo, volume (All PQ tụt xuống 7.2657)", 12.5, "#b91c1c"))
    s.append(text(632, 466, "• Khi có Định tuyến tách + Radar mù + Nới lỏng pha cục bộ:", 12.5, "#15803d", "bold"))
    s.append(text(632, 488, "  V5-BlindRoute-v3 mở mạnh trên Reverb nhưng 0/15 vi phạm!", 12.5, "#15803d", "bold"))
    write_svg("fig03_phase_collapse.svg", s)


# ---------------------------------------------------------------------------
# Figure 4: Stage 1 Blind Radar
# ---------------------------------------------------------------------------
def build_fig04() -> None:
    w, h = 1120, 640
    s = svg_header(w, h, "Radar Mù Stage 1: StandaloneBlindUtilityNet")
    s.append(text(560, 36, "HÌNH 4. RADAR MÙ STAGE 1: TỰ PHÁT HIỆN NƠI P THUA S MÀ KHÔNG CẦN NHÃN", 19.5, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Đo phổ điều chế đường bao hai thang thời gian (Nyquist-safe) + 28 đặc trưng vật lý mù (92.473 params)", 13, "#475569", "normal", "middle"))

    # Top: Clean sharp envelope vs Reverberant smeared envelope + 2 STFT branches
    s.append(box(35, 84, 515, 225, "#f8fafc", "#0891b2"))
    s.append(text(292, 110, "1. Phản thực tế Phổ Điều Chế Hai Thang (Envelope Modulation)", 14.5, "#0e7490", "bold", "middle"))
    # Sharp clean envelope vs smeared reverb envelope
    s.append(text(55, 138, "Nhạc sạch / Khô (đường bao sắc nét):", 12, "#15803d", "bold"))
    clean_pts = []
    rev_pts = []
    for i in range(90):
        px = 60 + i * 4.9
        # 3 sharp hits
        e_clean = sum(math.exp(-max(0, i - pk) * 0.35) * (1.0 if i >= pk else 0.05) for pk in (10, 38, 66))
        e_rev = sum(math.exp(-max(0, i - pk) * 0.08) * (0.95 if i >= pk else 0.25) for pk in (10, 38, 66))
        clean_pts.append(f"{px:.1f},{185 - min(1.0, e_clean) * 34:.1f}")
        rev_pts.append(f"{px:.1f},{238 - min(1.0, e_rev) * 34:.1f}")
    s.append(f'<polyline points="{" ".join(clean_pts)}" fill="none" stroke="#16a34a" stroke-width="2.4"/>')
    s.append(text(55, 204, "Nhạc dính Reverb (đuôi âm kéo dài -> mất nhịp nhanh):", 12, "#ea580c", "bold"))
    s.append(f'<polyline points="{" ".join(rev_pts)}" fill="none" stroke="#ea580c" stroke-width="2.4"/>')

    s.append(box(55, 250, 230, 48, "#ecfeff", "#22d3ee", rx=6, shadow=False))
    s.append(text(170, 270, "high_mod (10–80 Hz)", 12.5, "#0e7490", "bold", "middle"))
    s.append(text(170, 288, "STFT(256,64) -> Nyquist 344.5 Hz", 11, "#155e75", "normal", "middle"))

    s.append(box(300, 250, 230, 48, "#ecfeff", "#22d3ee", rx=6, shadow=False))
    s.append(text(415, 270, "low_mod_2s (0.5–10 Hz)", 12.5, "#0e7490", "bold", "middle"))
    s.append(text(415, 288, "STFT(1024,512) -> Nyquist 43.1 Hz", 11, "#155e75", "normal", "middle"))

    # Top right: Counterfactual target formula
    s.append(box(575, 84, 510, 225, "#fffbeb", "#f59e0b"))
    s.append(text(830, 110, "2. Công thức Đích Phản Thực Tế (Không nhãn, Không PQ)", 14.5, "#b45309", "bold", "middle"))
    s.append(text(595, 142, "Đo khoảng cách điều chế tới bản Sạch c:", 13, "#1e293b", "bold"))
    s.append(text(595, 166, "• d_P = d_hm(x, c) + 0.5 · d_lm(x, c)   (P giữ từ đầu vào x)", 12.5, "#2563eb", "bold", mono=True))
    s.append(text(595, 188, "• d_S = d_hm(S, c) + 0.5 · d_lm(S, c)   (Teacher A0)", 12.5, "#ea580c", "bold", mono=True))
    s.append(box(595, 204, 470, 56, "#ffffff", "#fcd34d", rx=7, shadow=False))
    s.append(text(830, 228, "s_rel = (d_P - d_S) / (d_P + d_S + 1e-8)   ∈ [-1, +1]", 13, "#0f172a", "bold", "middle", mono=True))
    s.append(text(830, 248, "u*(w, b) = sigmoid( s_rel / 0.08 )   ∈ (0, 1)", 13, "#b45309", "bold", "middle", mono=True))
    s.append(text(595, 282, "Nếu S giống Clean hơn P (d_S < d_P) -> s_rel > 0 -> u* tiến về 1 (gọi S!)", 12, "#15803d", "bold"))
    s.append(text(595, 300, "Nếu P vốn tốt hơn S (d_P < d_S) -> s_rel < 0 -> u* tiến về 0 (giữ P!)", 12, "#1d4ed8", "bold"))

    # Bottom: StandaloneBlindUtilityNet pipeline
    s.append(box(35, 332, 1050, 280, "#f8fafc", "#334155"))
    s.append(text(560, 360, "3. Mạng Mù Đứng Độc Lập: StandaloneBlindUtilityNet (KHÔNG đọc hidden state h, chỉ đọc cặp (x, s))", 15, "#0f172a", "bold", "middle"))

    steps = [
        ("Cặp đầu vào (x, s)", "#f1f5f9", "#64748b", ["Đo trực tiếp trên", "tín hiệu (x_in, s_in)", "và STFT (z_x, z_s)"]),
        ("28 Đặc trưng Mù", "#eff6ff", "#2563eb", ["10 cues vật lý:", "high/low_mod, crest,", "phase_decorr, flat2,", "flatness, flux, M/S...", "+18 thống kê 24->4 dải"]),
        ("Encoder Ngữ Cảnh", "#faf5ff", "#7c3aed", ["LayerNorm(28)->Lin(64)", "-> Dilated Conv1d(d=1)", "-> Dilated Conv1d(d=2)", "-> Band-Mix Linear", "(nhìn ngữ cảnh +-1.5s)"]),
        ("Đầu ra u_wb (W, 4)", "#f0fdf4", "#16a34a", ["Mỗi ô 0.5s × 4 dải", "có 1 điểm u ∈ [0, 1]", "Nội suy lên lưới STFT", "u_loc: (B, 1, 1025, T)"]),
    ]
    for idx, (tit, bgc, stc, body) in enumerate(steps):
        bx = 58 + idx * 260
        s.append(box(bx, 384, 224, 152, bgc, stc, shadow=False))
        s.append(text(bx + 112, 410, tit, 13.5, stc, "bold", "middle"))
        for li, ln in enumerate(body):
            s.append(text(bx + 14, 438 + li * 21, ln, 12, "#1e293b"))
        if idx < 3:
            s.append(line(bx + 224, 460, bx + 258, 460, "#334155", 2.2, "arr-dark"))

    # Bottom metric banner
    s.append(box(58, 550, 1004, 46, "#dcfce7", "#16a34a", rx=8, shadow=False))
    s.append(text(560, 578, "Kết quả Stage-1 thật (Pilot Val 560 clips): AUROC Reverb = 0.9788  |  AUROC Missing/Clip = 0.9274 / 0.9368  |  Báo động giả trên nhạc tuyến tính = 0.0%!", 13.5, "#14532d", "bold", "middle"))
    write_svg("fig04_stage1_radar.svg", s)


# ---------------------------------------------------------------------------
# Figure 5: Full V5BlindRouteNet Architecture
# ---------------------------------------------------------------------------
def build_fig05() -> None:
    w, h = 1140, 670
    s = svg_header(w, h, "Kiến trúc đầy đủ V5BlindRouteNet (2.05M tham số)")
    s.append(text(570, 36, "HÌNH 5. SƠ ĐỒ KIẾN TRÚC TOÀN BỘ V5-BLINDROUTE-V3 (2.045.567 THAM SỐ)", 19.5, "#0f172a", "bold", "middle"))
    s.append(text(570, 60, "Hai luồng song song: Nhánh P phục hồi phổ phức (Trainable 1.95M) + Radar Mù Stage 1 (Frozen 92.5K)", 13, "#475569", "normal", "middle"))

    # Input & Track Norm
    s.append(box(30, 270, 165, 130, "#f8fafc", "#64748b"))
    s.append(text(112, 298, "Đầu vào & Chuẩn hóa", 13.5, "#0f172a", "bold", "middle"))
    s.append(text(112, 322, "align_teacher(x, s)", 11.5, "#334155", "normal", "middle", mono=True))
    s.append(text(112, 342, "compute_track_norm", 11.5, "#334155", "normal", "middle", mono=True))
    s.append(text(112, 366, "-> (x_in, s_in, raw_stats)", 11, "#1d4ed8", "bold", "middle", mono=True))
    s.append(text(112, 386, "STFT M/S: Z_x, Z_s", 11, "#475569", "normal", "middle", mono=True))

    # Branch up to P backbone & down to Frozen Radar
    s.append(line(195, 305, 245, 200, "#2563eb", 2.4, "arr-blue"))
    s.append(line(195, 365, 245, 505, "#0891b2", 2.4, "arr-blue"))

    # Top path: P Backbone (Trainable 1,953,094 params)
    s.append(box(232, 84, 650, 250, "#eff6ff", "#3b82f6", dash="6,4", shadow=False))
    s.append(text(248, 108, "LUỒNG TRÊN: Nhánh Discriminative P (1.953.094 tham số được huấn luyện)", 13.5, "#1d4ed8", "bold"))

    # 3 blocks inside P
    s.append(box(250, 124, 175, 190, "#ffffff", "#2563eb"))
    s.append(text(337, 150, "Psychoacoustic", 13, "#1d4ed8", "bold", "middle"))
    s.append(text(337, 168, "Band Encoder", 13, "#1d4ed8", "bold", "middle"))
    s.append(text(337, 190, "553.824 params", 11.5, "#475569", "bold", "middle"))
    s.append(text(262, 218, "• Nén Zc_x, Zc_s", 11.5, "#1e293b"))
    s.append(text(262, 238, "• Chia 24 dải tai nghe", 11.5, "#1e293b"))
    s.append(text(262, 258, "• Nhúng raw_stats", 11.5, "#1e293b"))
    s.append(text(337, 294, "h: (B, T, 24, 64)", 11, "#2563eb", "bold", "middle", mono=True))

    s.append(line(425, 219, 453, 219, "#2563eb", 2.2, "arr-blue"))

    s.append(box(456, 124, 190, 190, "#ffffff", "#2563eb"))
    s.append(text(551, 150, "4 × DualAxisBlock", 13.5, "#1d4ed8", "bold", "middle"))
    s.append(text(551, 172, "433.152 params", 11.5, "#475569", "bold", "middle"))
    s.append(text(468, 202, "1. Attention ngang dải", 11.5, "#1e293b"))
    s.append(text(476, 220, "(24 dải nhìn nhau)", 11, "#64748b"))
    s.append(text(468, 244, "2. BiGRU dọc thời gian", 11.5, "#1e293b"))
    s.append(text(476, 262, "(nhớ quá khứ & tương lai)", 11, "#64748b"))
    s.append(text(468, 286, "3. Dense FFN + Residual", 11.5, "#1e293b"))

    s.append(line(646, 219, 674, 219, "#2563eb", 2.2, "arr-blue"))

    s.append(box(677, 124, 190, 190, "#ffffff", "#2563eb"))
    s.append(text(772, 150, "MF7 BlindRoute Decoder", 13, "#1d4ed8", "bold", "middle"))
    s.append(text(772, 172, "966.094 params", 11.5, "#475569", "bold", "middle"))
    s.append(text(688, 200, "• Lọc M/S 2×2 phức dW0", 11.5, "#1e293b"))
    s.append(text(688, 220, "• 6 tap thời gian {-5..+1}", 11.5, "#1e293b"))
    s.append(text(688, 240, "  -> tạo F_w (P đã lọc)", 11.5, "#15803d", "bold"))
    s.append(text(688, 264, "• Gate nền g_ms (bias -3.5)", 11.5, "#1e293b"))
    s.append(text(688, 284, "• Residual phức r_ms", 11.5, "#1e293b"))
    s.append(text(688, 304, "• gamma_band (24 dải)", 11.5, "#7c3aed", "bold"))

    # Bottom path: Frozen Radar + Deadzone
    s.append(box(232, 415, 650, 170, "#ecfeff", "#0891b2", dash="6,4", shadow=False))
    s.append(text(248, 439, "LUỒNG DƯỚI: Radar Mù Đóng Băng (Frozen Stage-1: 92.473 params, requires_grad=False)", 13.5, "#0e7490", "bold"))

    s.append(box(250, 456, 205, 110, "#ffffff", "#0891b2"))
    s.append(text(352, 482, "28 Blind Features", 13, "#0e7490", "bold", "middle"))
    s.append(text(352, 504, "(B, W, 4, 28)", 12, "#334155", "bold", "middle", mono=True))
    s.append(text(352, 528, "Từ (x_in, s_in, z_x, z_s)", 11.5, "#475569", "normal", "middle"))
    s.append(text(352, 548, "ZERO backbone state h", 11, "#0f766e", "bold", "middle"))

    s.append(line(455, 511, 485, 511, "#0891b2", 2.2, "arr-blue"))

    s.append(box(488, 456, 185, 110, "#ffffff", "#0891b2"))
    s.append(text(580, 482, "StandaloneBlindUtilityNet", 12.5, "#0e7490", "bold", "middle"))
    s.append(text(580, 504, "u_wb -> upsample -> u_loc", 11.5, "#334155", "normal", "middle", mono=True))
    s.append(text(580, 526, "Lưới STFT: (B, 1, 1025, T)", 11.5, "#475569", "normal", "middle", mono=True))
    s.append(text(580, 548, "Đóng băng trong suốt Stage 2", 11, "#b45309", "bold", "middle"))

    s.append(line(673, 511, 703, 511, "#0891b2", 2.2, "arr-blue"))

    s.append(box(706, 456, 160, 110, "#fffbeb", "#f59e0b"))
    s.append(text(786, 482, "Vùng Chết Deadzone", 13, "#b45309", "bold", "middle"))
    s.append(text(786, 504, "[0.25, 0.57] (v3)", 12.5, "#92400e", "bold", "middle", mono=True))
    s.append(text(786, 526, "clip((u_loc-0.25)/0.32)", 11, "#334155", "normal", "middle", mono=True))
    s.append(text(786, 548, "-> u_eff ∈ [0, 1]", 12, "#b45309", "bold", "middle", mono=True))

    # Combine right side: Decoupled Router -> iSTFT
    s.append(line(867, 219, 920, 310, "#2563eb", 2.5, "arr-blue"))
    s.append(line(866, 511, 920, 385, "#f59e0b", 2.5, "arr-orange"))

    s.append(box(918, 210, 195, 260, "#faf5ff", "#7c3aed", sw=2.2))
    s.append(text(1015, 240, "ĐỊNH TUYẾN TÁCH", 14, "#6d28d9", "bold", "middle"))
    s.append(text(1015, 260, "3 NGẢ (Độc lập)", 13, "#6d28d9", "bold", "middle"))
    s.append(box(932, 276, 167, 48, "#ffffff", "#c4b5fd", rx=6, shadow=False))
    s.append(text(1015, 297, "1. Biên độ |Z|", 12, "#1d4ed8", "bold", "middle"))
    s.append(text(1015, 314, "gm_eff trộn |F_w| & |Z_s|", 11, "#334155", "normal", "middle"))
    s.append(box(932, 332, 167, 48, "#ffffff", "#c4b5fd", rx=6, shadow=False))
    s.append(text(1015, 353, "2. Pha u = Z/|Z|", 12, "#15803d", "bold", "middle"))
    s.append(text(1015, 370, "gp=u_eff trộn u_P & u_S", 11, "#334155", "normal", "middle"))
    s.append(box(932, 388, 167, 48, "#ffffff", "#c4b5fd", rx=6, shadow=False))
    s.append(text(1015, 409, "3. Residual + iSTFT", 12, "#ea580c", "bold", "middle"))
    s.append(text(1015, 426, "+ 0.5·(1-u_eff)·r_ms", 11, "#334155", "normal", "middle"))
    s.append(text(1015, 456, "-> y_hat (B, 2, N)", 12, "#6d28d9", "bold", "middle", mono=True))

    # Footer note
    s.append(box(30, 604, 1083, 46, "#f1f5f9", "#94a3b8", rx=8, shadow=False))
    s.append(text(570, 632, "Suy luận toàn bài (forward_track): chia đoạn 8.0s chồng lấn 50% (Hann OLA) + khớp âm lượng mù rms_s / rms_y · Sai số parity = 0.000e+00", 13, "#0f172a", "bold", "middle"))
    write_svg("fig05_v5_architecture.svg", s)


# ---------------------------------------------------------------------------
# Figure 6: Frequency Partitions (24 vs 4 vs 6 bands)
# ---------------------------------------------------------------------------
def build_fig06() -> None:
    w, h = 1120, 470
    s = svg_header(w, h, "3 cách chia dải tần số trong Hybrid-V5")
    s.append(text(560, 36, "HÌNH 6. THƯỚC ĐO TẦN SỐ 0 -> 22.050 Hz: BA CÁCH CHIA DẢI TRONG HYBRID-V5", 19, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Tai người nghe tinh ở tần số thấp (nhỏ bin) và thô ở tần số cao (gom nhiều bin)", 13, "#475569", "normal", "middle"))

    # Use log-like mapping for visual clarity: x = 70 + 980 * (log(1 + f/250) / log(1 + 22050/250))
    def f_to_x(freq: float) -> float:
        return 70.0 + 980.0 * (math.log(1.0 + freq / 350.0) / math.log(1.0 + 22050.0 / 350.0))

    # Axis ticks
    s.append(line(70, 395, 1050, 395, "#334155", 2.0))
    for ft, lbl in [(0, "0 Hz"), (250, "250"), (1000, "1 kHz"), (3000, "3 kHz"), (4000, "4 kHz"), (6000, "6 kHz"), (12000, "12 kHz"), (22050, "22.05 kHz")]:
        tx = f_to_x(ft)
        s.append(line(tx, 90, tx, 402, "#e2e8f0", 1.0, dash="3,3"))
        s.append(line(tx, 390, tx, 403, "#334155", 1.8))
        s.append(text(tx, 422, lbl, 12, "#334155", "bold", "middle"))

    # Row 1: 24 Psychoacoustic Bands (BAND_WIDTHS)
    s.append(text(70, 105, "1. 24 Dải Tâm Âm Học (BAND_WIDTHS — Tổng 1.025 STFT bins): Dùng cho Encoder, Decoder & learned γ(f)", 13.5, "#1d4ed8", "bold"))
    cur_bin = 0
    palette_24 = ["#93c5fd", "#60a5fa", "#3b82f6", "#2563eb"]
    for idx, bw in enumerate(BAND_WIDTHS):
        f0 = cur_bin * (22050.0 / 1024.0)
        cur_bin += bw
        f1 = min(22050.0, cur_bin * (22050.0 / 1024.0))
        x0, x1 = f_to_x(f0), f_to_x(f1)
        grp = 0 if idx < 8 else (1 if idx < 16 else (2 if idx < 21 else 3))
        col = palette_24[grp]
        s.append(f'<rect x="{x0:.1f}" y="118" width="{max(2.0, x1 - x0 - 1.5):.1f}" height="46" fill="{col}" rx="3" stroke="#ffffff" stroke-width="1"/>')
        if (x1 - x0) > 22:
            s.append(text((x0 + x1) / 2, 145, f"b{idx}", 10.5, "#ffffff" if grp >= 2 else "#0f172a", "bold", "middle"))
    s.append(text(f_to_x(450), 182, "8 dải trầm (6 bin/dải)", 11.5, "#1e40af", "bold", "middle"))
    s.append(text(f_to_x(2100), 182, "8 dải trung (17–18 bin/dải)", 11.5, "#1d4ed8", "bold", "middle"))
    s.append(text(f_to_x(7200), 182, "5 dải cao (74–75 bin)", 11.5, "#1d4ed8", "bold", "middle"))
    s.append(text(f_to_x(16500), 182, "3 dải cận Nyquist (155–156 bin)", 11.5, "#1e3a8a", "bold", "middle"))

    # Row 2: 4 Macro Bands (BANDS_4)
    s.append(text(70, 220, "2. 4 Dải Lớn Của Radar Mù Stage 1 (BANDS_4): Tính 28 đặc trưng mù & dự đoán u_wb (W, 4)", 13.5, "#0e7490", "bold"))
    cols_4 = ["#a5f3fc", "#67e8f9", "#22d3ee", "#06b6d4"]
    for i, (nm, lo, hi) in enumerate(BANDS_4):
        x0, x1 = f_to_x(lo), f_to_x(hi)
        s.append(f'<rect x="{x0:.1f}" y="232" width="{x1 - x0 - 2:.1f}" height="44" fill="{cols_4[i]}" rx="5" stroke="#0891b2" stroke-width="1.4"/>')
        s.append(text((x0 + x1) / 2, 259, f"{nm} Hz", 13, "#083344", "bold", "middle"))

    # Row 3: 6 EQ Loss Bands (EQ_BANDS_6)
    s.append(text(70, 310, "3. 6 Dải Của MultiBandSpectralRatioLoss (EQ_BANDS_6): Cân bằng đều năng lượng từ Sub-Bass đến Air", 13.5, "#7c3aed", "bold"))
    cols_6 = ["#ede9fe", "#ddd6fe", "#c4b5fd", "#a78bfa", "#8b5cf6", "#7c3aed"]
    for i, (lo, hi) in enumerate(EQ_BANDS_6):
        x0, x1 = f_to_x(lo), f_to_x(hi)
        s.append(f'<rect x="{x0:.1f}" y="322" width="{x1 - x0 - 2:.1f}" height="44" fill="{cols_6[i]}" rx="5" stroke="#6d28d9" stroke-width="1.3"/>')
        lbl = f"{int(lo)}-{int(hi)}" if hi < 1000 else f"{lo/1000:g}-{hi/1000:g}k"
        s.append(text((x0 + x1) / 2, 349, lbl, 12, "#ffffff" if i >= 4 else "#3b0764", "bold", "middle"))

    s.append(text(560, 450, "Lưu ý: Khi nội suy từ 4 dải của Stage 1 lên 1.025 bin STFT, V5 làm mượt 3 lần giữa các ranh giới dải để tránh nhảy bậc!", 12.5, "#475569", "bold", "middle"))
    write_svg("fig06_psychoacoustic_bands.svg", s)


# ---------------------------------------------------------------------------
# Figure 7: Deadzone & Real Learned Gamma_band from best.pt
# ---------------------------------------------------------------------------
def build_fig07(gamma_vals: list[float]) -> None:
    w, h = 1120, 560
    s = svg_header(w, h, "Vùng chết Deadzone và Trần biên độ Gamma(f) thật từ v5_blind_route_v3")
    s.append(text(560, 36, "HÌNH 7. HAI CHỐT CHẶN AN TOÀN: VÙNG CHẾT DEADZONE & TRẦN BIÊN ĐỘ γ(f) THẬT CỦA V3", 18.5, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Số liệu thực: Phân vị không nhãn Pilot Val [p50=0.2404, p85=0.5656] và 24 trọng số γ(f) trích trực tiếp từ best.pt", 13, "#475569", "normal", "middle"))

    # Left panel: Deadzone [0.25, 0.75] vs [0.25, 0.57]
    s.append(box(35, 86, 480, 444, "#f8fafc", "#cbd5e1"))
    s.append(text(275, 114, "A. Vùng Chết Không Nhãn (Deadzone)", 15.5, "#0f172a", "bold", "middle"))
    # plot area: x in [95, 475] (u_loc 0..1), y in [395, 155] (u_eff 0..1)
    x0, y0, pw, ph = 95.0, 395.0, 380.0, 230.0
    # highlight protected zone u < 0.25
    s.append(f'<rect x="{x0}" y="{y0 - ph}" width="{0.25*pw:.1f}" height="{ph}" fill="#dcfce7" opacity="0.65"/>')
    s.append(text(x0 + 0.125 * pw, y0 - ph + 24, "Bảo vệ P", 11.5, "#15803d", "bold", "middle"))
    s.append(text(x0 + 0.125 * pw, y0 - ph + 40, "(u_eff = 0)", 11, "#15803d", "normal", "middle"))

    # axes
    s.append(line(x0, y0, x0 + pw + 10, y0, "#334155", 1.8, "arr-dark"))
    s.append(line(x0, y0, x0, y0 - ph - 16, "#334155", 1.8, "arr-dark"))
    for v in [0.0, 0.25, 0.57, 0.75, 1.0]:
        vx = x0 + v * pw
        s.append(line(vx, y0, vx, y0 + 6, "#334155", 1.5))
        s.append(text(vx, y0 + 22, f"{v:.2f}", 11.5, "#b45309" if v in (0.25, 0.57) else "#334155", "bold" if v in (0.25, 0.57) else "normal", "middle"))
    for v in [0.0, 0.5, 1.0]:
        vy = y0 - v * ph
        s.append(line(x0 - 6, vy, x0, vy, "#334155", 1.5))
        s.append(text(x0 - 10, vy + 4, f"{v:.1f}", 11.5, "#334155", "normal", "end"))
    s.append(text(x0 + pw / 2, y0 + 42, "Đầu ra thô của Radar mù: u_loc", 12.5, "#0f172a", "bold", "middle"))
    s.append(text(x0 - 14, y0 - ph - 22, "u_eff", 12.5, "#0f172a", "bold", "end"))

    # v1/v2 curve: [0.25, 0.75] dashed
    p_v12 = f"{x0},{y0} {x0 + 0.25*pw:.1f},{y0} {x0 + 0.75*pw:.1f},{y0 - ph} {x0 + pw},{y0 - ph}"
    s.append(f'<polyline points="{p_v12}" fill="none" stroke="#94a3b8" stroke-width="2.6" stroke-dasharray="6,4"/>')
    s.append(text(x0 + 0.80 * pw, y0 - 0.65 * ph, "v1 / v2 [0.25, 0.75]", 11.5, "#64748b", "bold"))

    # v3 curve: [0.25, 0.57] solid purple/orange
    p_v3 = f"{x0},{y0} {x0 + 0.25*pw:.1f},{y0} {x0 + 0.57*pw:.1f},{y0 - ph} {x0 + pw},{y0 - ph}"
    s.append(f'<polyline points="{p_v3}" fill="none" stroke="#ea580c" stroke-width="3.4"/>')
    s.append(text(x0 + 0.44 * pw, y0 - 0.85 * ph, "v3 [0.25, 0.57] (p50..p85)", 12, "#c2410c", "bold"))

    # Annotate p50=0.2404, p85=0.5656
    s.append(line(x0 + 0.57 * pw, y0, x0 + 0.57 * pw, y0 - ph, "#f97316", 1.3, dash="3,3"))
    s.append(box(55, 456, 440, 58, "#fff7ed", "#fdba74", rx=7, shadow=False))
    s.append(text(70, 479, "• v1/v2 đặt ngưỡng trần 0.75 quá cao -> bóp nghẹt Reverb (vì p85=0.5656).", 12, "#1e293b"))
    s.append(text(70, 500, "• v3 hiệu chỉnh theo đúng phân vị không nhãn [p50, p85] -> mở đúng độ!", 12, "#c2410c", "bold"))

    # Right panel: 24 real gamma(f) bars
    s.append(box(535, 86, 550, 444, "#f8fafc", "#cbd5e1"))
    s.append(text(810, 114, "B. Đường Cong γ(f) Thực Tế Từ Checkpoint V5-BlindRoute-v3", 15, "#0f172a", "bold", "middle"))

    bx0, by0, bpw, bph = 590.0, 395.0, 470.0, 230.0
    s.append(line(bx0, by0, bx0 + bpw + 8, by0, "#334155", 1.8))
    s.append(line(bx0, by0, bx0, by0 - bph - 16, "#334155", 1.8))
    for gv in [0.0, 0.2, 0.4, 0.6, 0.8, 0.9]:
        gy = by0 - (gv / 0.9) * bph
        s.append(line(bx0, gy, bx0 + bpw, gy, "#e2e8f0", 1.0, dash="3,3"))
        s.append(text(bx0 - 8, gy + 4, f"{gv:.1f}", 11, "#475569", "normal", "end"))
    s.append(text(bx0 - 10, by0 - bph - 20, "γ(f) max=0.9", 11.5, "#0f172a", "bold", "end"))

    bar_step = bpw / 24.0
    for idx, gv in enumerate(gamma_vals):
        bh = (gv / 0.9) * bph
        bx = bx0 + idx * bar_step + 2.0
        bw = bar_step - 4.0
        if idx >= 22:
            col = "#ef4444"
        elif idx >= 8:
            col = "#7c3aed"
        else:
            col = "#3b82f6"
        s.append(f'<rect x="{bx:.1f}" y="{by0 - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="2.5"/>')
        if idx in (0, 7, 8, 15, 21, 22, 23):
            s.append(text(bx + bw / 2, by0 + 16, f"b{idx}", 10.5, "#dc2626" if idx >= 22 else "#334155", "bold", "middle"))
        if idx in (14, 21, 22, 23):
            s.append(text(bx + bw / 2, by0 - bh - 6, f"{gv:.2f}", 10, "#dc2626" if idx >= 22 else "#5b21b6", "bold", "middle"))

    s.append(text(bx0 + bpw / 2, by0 + 36, "24 Dải Tâm Âm Học (từ 0 Hz bên trái -> 22.05 kHz bên phải)", 12.5, "#0f172a", "bold", "middle"))
    s.append(box(555, 446, 510, 68, "#faf5ff", "#c4b5fd", rx=7, shadow=False))
    s.append(text(570, 468, "• Dải trung–cao b8..b21 (1–12 kHz): γ học lên 0.615–0.829 -> lấy lực khử vang của S.", 12, "#5b21b6", "bold"))
    s.append(text(570, 488, "• HAI DẢI CẬN NYQUIST b22 (0.191) & b23 (0.205): Mạng TỰ HẠ XUỐNG mà không cần nhãn!", 12, "#b91c1c", "bold"))
    s.append(text(570, 506, "  -> Chặn tạp âm/chói (bright) rất cao tần từ diffusion S lọt sang đầu ra!", 11.5, "#334155"))
    write_svg("fig07_deadzone_and_gamma.svg", s)


# ---------------------------------------------------------------------------
# Figure 8: Decoupled Routing 3-Way Mechanism
# ---------------------------------------------------------------------------
def build_fig08() -> None:
    w, h = 1120, 590
    s = svg_header(w, h, "Định tuyến tách 3 ngả (Decoupled Routing)")
    s.append(text(560, 36, "HÌNH 8. ĐỊNH TUYẾN TÁCH 3 NGẢ: TẠI SAO KHÔNG BỊ TRIỆT TIÊU BIÊN ĐỘ?", 19.5, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Chia đôi bài toán: Biên độ đi đường Biên độ — Pha đi đường Vòng tròn Đơn vị — Residual thu hồi dần", 13.5, "#475569", "normal", "middle"))

    # Three big cards
    # 1. Amplitude
    s.append(box(35, 90, 330, 375, "#eff6ff", "#2563eb"))
    s.append(text(200, 120, "Ngả 1: Trộn Biên Độ |Z|", 16, "#1d4ed8", "bold", "middle"))
    s.append(box(55, 138, 290, 74, "#ffffff", "#93c5fd", rx=8, shadow=False))
    s.append(text(200, 162, "gm_eff = g_ms + u_eff·γ(f)·(1 - g_ms)", 12.2, "#1e3a8a", "bold", "middle", mono=True))
    s.append(text(200, 186, "|Z|_fused = (1 - gm_eff)|F_w| + gm_eff|Z_s|", 12, "#1d4ed8", "bold", "middle", mono=True))
    # visual bars
    s.append(text(65, 240, "Khi u_eff = 0 (nhạc tuyến tính):", 12.5, "#15803d", "bold"))
    s.append(text(65, 260, "-> gm_eff = g_ms (~0.04–0.13), giữ gần như trọn |F_w|.", 12, "#1e293b"))
    s.append(text(65, 295, "Khi u_eff = 1 (reverb nặng):", 12.5, "#7c3aed", "bold"))
    s.append(text(65, 315, "-> gm_eff tiến tới γ(f) (tới ~0.7–0.83 ở trung-cao),", 12, "#1e293b"))
    s.append(text(65, 335, "   nhưng giữ thấp ~0.20 ở dải siêu cao cận Nyquist.", 12, "#1e293b"))
    s.append(box(55, 365, 290, 82, "#dbeafe", "#60a5fa", rx=8, shadow=False))
    s.append(text(200, 392, "Cơ chế 'sàn + trần':", 12.5, "#1e40af", "bold", "middle"))
    s.append(text(200, 414, "Biên độ chỉ là số dương -> cộng thẳng", 12, "#1e293b", "middle"))
    s.append(text(200, 434, "KHÔNG BAO GIỜ bị triệt tiêu âm/dương!", 12, "#1e40af", "bold", "middle"))

    # 2. Unit Phase (with circle diagram)
    s.append(box(395, 90, 330, 375, "#f0fdf4", "#16a34a"))
    s.append(text(560, 120, "Ngả 2: Trộn & Chuẩn Hóa Pha", 16, "#15803d", "bold", "middle"))
    s.append(box(415, 138, 290, 74, "#ffffff", "#86efac", rx=8, shadow=False))
    s.append(text(560, 162, "u_mix = (1 - u_eff)·u_P + u_eff·u_S", 12.2, "#166534", "bold", "middle", mono=True))
    s.append(text(560, 186, "u_hat = u_mix / sqrt(|u_mix|^2 + 1e-6)", 12, "#15803d", "bold", "middle", mono=True))

    # Unit circle drawing
    cx, cy, rad = 560, 312, 68
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="#ffffff" stroke="#16a34a" stroke-width="2"/>')
    a_p = math.radians(22)
    a_s = math.radians(140)
    px, py = cx + rad * math.cos(a_p), cy - rad * math.sin(a_p)
    sx, sy = cx + rad * math.cos(a_s), cy - rad * math.sin(a_s)
    mx, my = 0.55 * px + 0.45 * sx, 0.55 * py + 0.45 * sy
    dx, dy = mx - cx, my - cy
    dn = math.hypot(dx, dy)
    nx, ny = cx + rad * dx / dn, cy + rad * dy / dn
    s.append(line(cx, cy, px, py, "#2563eb", 2.4, "arr-blue"))
    s.append(line(cx, cy, sx, sy, "#ea580c", 2.4, "arr-orange"))
    s.append(line(cx, cy, mx, my, "#94a3b8", 2.0, dash="3,2"))
    s.append(line(mx, my, nx, ny, "#16a34a", 2.8, "arr-green"))
    s.append(text(px + 6, py + 4, "u_P", 12, "#1d4ed8", "bold"))
    s.append(text(sx - 6, sy - 6, "u_S", 12, "#c2410c", "bold", "end"))
    s.append(text(nx + 4, ny - 8, "u_hat (kéo ra lại r=1!)", 11.5, "#15803d", "bold"))

    s.append(text(560, 412, "Nhờ bước chia u_norm: dù pha trôi,", 12, "#1e293b", "normal", "middle"))
    s.append(text(560, 432, "hướng pha xoay mượt mà độ dài vẫn = 1.0!", 12, "#15803d", "bold", "middle"))

    # 3. Residual & Final Recombine
    s.append(box(755, 90, 330, 375, "#fff7ed", "#f97316"))
    s.append(text(920, 120, "Ngả 3: Residual & Tổng Hợp", 16, "#c2410c", "bold", "middle"))
    s.append(box(775, 138, 290, 74, "#ffffff", "#fdba74", rx=8, shadow=False))
    s.append(text(920, 162, "r_g = 1 - u_eff", 12.5, "#9a3412", "bold", "middle", mono=True))
    s.append(text(920, 186, "Z_hat = |Z|_fused·u_hat + 0.5·r_g·r_ms", 11.8, "#c2410c", "bold", "middle", mono=True))

    s.append(text(780, 240, "Vai trò của 0.5 · r_g · r_ms:", 12.5, "#9a3412", "bold"))
    s.append(text(780, 264, "• Ở vùng sạch / lỗi nhẹ (u_eff = 0 -> r_g = 1):", 12, "#1e293b"))
    s.append(text(780, 284, "  r_ms giúp nhánh P chỉnh tinh pha & sóng.", 12, "#1e293b"))
    s.append(text(780, 314, "• Ở vùng reverb nặng (u_eff = 1 -> r_g = 0):", 12, "#1e293b"))
    s.append(text(780, 334, "  r_ms BỊ TẮT HẲN để P không chen vào phá", 12, "#b91c1c", "bold"))
    s.append(text(780, 354, "  vùng đang được Teacher S tái tạo lại!", 12, "#1e293b"))

    s.append(box(775, 378, 290, 69, "#ffedd5", "#fb923c", rx=8, shadow=False))
    s.append(text(920, 405, "Bước cuối: iSTFT -> ms_to_lr", 12.5, "#9a3412", "bold", "middle"))
    s.append(text(920, 426, "Biến lại thành âm thanh Stereo L/R 44.1 kHz", 12, "#1e293b", "middle"))

    # Bottom verification bar
    s.append(box(35, 485, 1050, 78, "#faf5ff", "#8b5cf6", rx=10, shadow=False))
    s.append(text(560, 514, "Chứng minh thực nghiệm trên Pilot Val 560 (Bước A Audit):", 14, "#5b21b6", "bold", "middle"))
    s.append(text(560, 540, "Nếu tách lẻ lấy Pha S + Biên độ P (A2_SphPmag): STFT inconsistency tăng vọt 0.3169 & chất lượng Reverb tệ nhất (1.1246).", 12.8, "#1e293b", "normal", "middle"))
    s.append(text(560, 558, "Định tuyến đồng bộ Pha & Biên độ theo cùng u_eff giữ STFT inconsistency thấp (0.1032) và đạt cân bằng tốt nhất!", 12.8, "#15803d", "bold", "middle"))
    write_svg("fig08_decoupled_routing.svg", s)


# ---------------------------------------------------------------------------
# Figure 9: Losses & 2-Stage Schedule
# ---------------------------------------------------------------------------
def build_fig09() -> None:
    w, h = 1120, 590
    s = svg_header(w, h, "Bản đồ hàm mất mát và lịch trình huấn luyện 20 epochs")
    s.append(text(560, 36, "HÌNH 9. HÀM MẤT MÁT & LỊCH TRÌNH HUẤN LUYỆN (100% KHÔNG NHÃN, 0 PQ)", 19, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Chìa khóa của v3: Nới lỏng phạt pha theo đúng từng ô thời gian-tần số u_eff(t,f) thay vì dùng 1 số chung cả bài", 13, "#475569", "normal", "middle"))

    # Left: Phase-agnostic losses
    s.append(box(35, 86, 480, 270, "#f0fdf4", "#16a34a"))
    s.append(text(275, 114, "Nhóm A: Các Loss KHÔNG NHẠY PHA (luôn bật)", 15, "#15803d", "bold", "middle"))
    items_a = [
        ("MultiResSTFTLoss (× 1.00)", "So biên độ STFT ở nhiều cỡ cửa sổ -> ép sạch vang & giữ nét."),
        ("MelKLLoss (× 0.25)", "So phân bố phổ Mel -> giữ trung thực âm sắc (KL×1000)."),
        ("ModSpecLoss (× 0.25)", "So phổ điều chế đường bao -> chống nhòe vang, giữ punch."),
        ("MultiBandSpectralRatio (× 0.40)", "Cân bằng tỷ lệ năng lượng 6 dải đối xứng -> tránh chói/tối."),
        ("Stereo M/S Loss l_ms (× 0.75)", "Khớp tỷ số RMS(Side)/RMS(Mid) từ Epoch 6 -> bảo vệ Stereo."),
    ]
    for i, (t1, t2) in enumerate(items_a):
        yy = 144 + i * 41
        s.append(text(55, yy, f"• {t1}", 12.5, "#166534", "bold"))
        s.append(text(70, yy + 17, t2, 11.5, "#334155"))

    # Right: Phase-sensitive losses + LocalUtilityComplexLoss graph
    s.append(box(540, 86, 545, 270, "#fff7ed", "#f97316"))
    s.append(text(812, 114, "Nhóm B: Loss NHẠY PHA — Nới lỏng theo u_eff (η = 0.8)", 15, "#c2410c", "bold", "middle"))
    s.append(box(560, 130, 505, 68, "#ffffff", "#fdba74", rx=7, shadow=False))
    s.append(text(812, 154, "L_comp_local = mean( w(t,f) · |Compress(Z_hat) - Compress(Z_clean)| )", 12, "#9a3412", "bold", "middle", mono=True))
    s.append(text(812, 178, "với  w(t,f) = clip(1.0 - 0.8 · u_eff(t,f), 0.0, 1.0)", 12.5, "#c2410c", "bold", "middle", mono=True))

    # Mini plot of w(u_eff)
    px0, py0, pw, ph = 595.0, 322.0, 210.0, 95.0
    s.append(line(px0, py0, px0 + pw + 12, py0, "#334155", 1.5, "arr-dark"))
    s.append(line(px0, py0, px0, py0 - ph - 10, "#334155", 1.5, "arr-dark"))
    s.append(line(px0, py0 - ph, px0 + pw, py0 - 0.2 * ph, "#ea580c", 3.0))
    s.append(f'<circle cx="{px0}" cy="{py0 - ph}" r="4.5" fill="#16a34a"/>')
    s.append(f'<circle cx="{px0 + pw}" cy="{py0 - 0.2 * ph}" r="4.5" fill="#7c3aed"/>')
    s.append(text(px0 - 6, py0 - ph + 4, "1.0", 11, "#15803d", "bold", "end"))
    s.append(text(px0 - 6, py0 - 0.2 * ph + 4, "0.2", 11, "#7c3aed", "bold", "end"))
    s.append(text(px0 + pw, py0 + 16, "1.0 (u_eff)", 11, "#334155", "bold", "middle"))
    s.append(text(px0, py0 + 16, "0.0", 11, "#334155", "bold", "middle"))

    s.append(text(835, 228, "• Ở ô sạch (u_eff = 0):", 12, "#15803d", "bold"))
    s.append(text(845, 246, "w = 1.0 -> phạt pha 100%, giữ P siêu nét.", 11.5, "#1e293b"))
    s.append(text(835, 272, "• Ở ô reverb (u_eff = 1):", 12, "#7c3aed", "bold"))
    s.append(text(845, 290, "w = 0.2 -> giảm 80% phạt pha cho S làm việc!", 11.5, "#1e293b"))
    s.append(text(835, 316, "• Không chia mẫu số theo trung bình clip", 12, "#b91c1c", "bold"))
    s.append(text(845, 334, "  (khác v1/v2!) nên ổn định cả clip full-vang.", 11.5, "#1e293b"))

    # Bottom: 20 epochs timeline
    s.append(box(35, 380, 1050, 180, "#f8fafc", "#334155"))
    s.append(text(560, 410, "Lịch Trình Huấn Luyện 20 Epochs (400 nguồn Pilot Train, mỗi batch 12 đoạn 4.0s, lr = 5e-4, γ lr×5)", 14.5, "#0f172a", "bold", "middle"))

    s.append(box(60, 434, 250, 74, "#dbeafe", "#2563eb", rx=8, shadow=False))
    s.append(text(185, 460, "Giai đoạn ấm máy: Epoch 1 -> 5", 13.5, "#1d4ed8", "bold", "middle"))
    s.append(text(185, 482, "Stage 1 Losses (chưa bật phạt gate/stereo)", 11.5, "#1e293b", "middle"))
    s.append(text(185, 498, "Giúp mạng học cân bằng phổ & lọc P trước", 11, "#475569", "middle"))

    s.append(line(312, 471, 344, 471, "#334155", 2.2, "arr-dark"))

    s.append(box(348, 434, 712, 74, "#dcfce7", "#16a34a", rx=8, shadow=False))
    s.append(text(704, 460, "Giai đoạn khóa chuẩn: Epoch 6 -> 20 (stage2_epoch = 6)", 13.5, "#15803d", "bold", "middle"))
    s.append(text(704, 482, "Bật thêm: Stereo M/S Loss (λ_ms = 0.75) + Gate Reg (λ_g = 0.002) + Filter Weight Reg (λ_w = 0.005)", 12, "#14532d", "bold", "middle"))
    s.append(text(704, 499, "Checkpoint best.pt được chọn tại Epoch 20 (best_score = 1.6928, nan = 0, parity = 0.0)", 11.5, "#166534", "middle"))

    s.append(text(560, 538, "Tổng thời gian train 20 epochs trên Kaggle GPU: ~6.483 giây (~1.8 giờ) — nhẹ hơn hàng chục lần so với train lại Diffusion!", 12.5, "#475569", "bold", "middle"))
    write_svg("fig09_losses_and_schedule.svg", s)


# ---------------------------------------------------------------------------
# Figure 10: Real Clips Heatmaps extracted directly from best.pt on Dev 280
# ---------------------------------------------------------------------------
def _colormap_rgb(val: np.ndarray, kind: str) -> np.ndarray:
    """Map [0, 1] 2D float array to uint8 RGB without matplotlib."""
    t = np.clip(val, 0.0, 1.0)
    if kind == "spec":
        # Dark indigo -> crimson -> amber -> cream (inferno-like)
        pts_t = np.array([0.0, 0.25, 0.55, 0.80, 1.0])
        pts_rgb = np.array(
            [
                [12, 10, 38],
                [88, 24, 110],
                [188, 55, 84],
                [249, 142, 9],
                [252, 255, 164],
            ],
            dtype=np.float32,
        )
    else:
        # Clean teal-navy -> cyan -> lime -> bright amber-red (high activation stands out!)
        pts_t = np.array([0.0, 0.25, 0.50, 0.75, 1.0])
        pts_rgb = np.array(
            [
                [20, 32, 66],
                [25, 118, 165],
                [38, 198, 150],
                [245, 200, 36],
                [228, 52, 38],
            ],
            dtype=np.float32,
        )
    out = np.zeros((t.shape[0], t.shape[1], 3), dtype=np.uint8)
    for c in range(3):
        out[..., c] = np.clip(np.interp(t, pts_t, pts_rgb[..., c]), 0, 255).astype(np.uint8)
    return out


def _array_to_png_b64(arr_ft: np.ndarray, kind: str, width_px: int = 290, height_px: int = 165) -> str:
    # Flip vertically so low frequencies are at bottom (row H-1 -> 0 Hz) and high at top (22 kHz)
    arr_flip = arr_ft[::-1, :]
    rgb = _colormap_rgb(arr_flip, kind=kind)
    im = Image.fromarray(rgb, mode="RGB").resize((width_px, height_px), resample=Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


@torch.no_grad()
def _extract_real_clip_maps(
    model: V5BlindRouteNet,
    x_np: np.ndarray,
    s_al: np.ndarray,
    start_sec: float = 10.0,
    dur_sec: float = 8.0,
) -> dict[str, object]:
    st = int(round(start_sec * SR))
    n = int(round(dur_sec * SR))
    x_c = torch.from_numpy(x_np[:, st : st + n]).unsqueeze(0)
    s_c = torch.from_numpy(s_al[:, st : st + n]).unsqueeze(0)
    x_in, s_in, _, raw_stats = compute_track_norm(x_c, s_c)

    # Exact reproduction of V5BlindRouteNet._decode_blind_route for intermediate heatmaps
    z_x = stft_ms(lr_to_ms(x_in), n_fft=model.n_fft, hop=model.hop)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=model.n_fft, hop=model.hop)
    zc_x = compress_stft(z_x)
    zc_s = compress_stft(z_s)
    h = model.encoder(zc_x, zc_s, raw_stats)
    for blk in model.blocks:
        h = blk(h)

    dec = model.decoder
    bsz, n_frames, _, _ = h.shape
    hs = dec.shared_mlp(h.float())
    z_x_c = z_x.to(torch.complex64)
    z_s_c = z_s.to(torch.complex64)

    dw0_list, g_m_list, g_s_list, r_m_list, r_s_list = [], [], [], [], []
    for b_idx, (s_b, e_b) in enumerate(dec.band_slices):
        w_b = e_b - s_b
        out_b = dec.per_bin_heads[b_idx](hs[:, :, b_idx, :])
        dw0_b = 2.0 * torch.tanh(out_b[:, :, : 8 * w_b]).reshape(bsz, n_frames, w_b, 8)
        g_raw = out_b[:, :, 8 * w_b : 10 * w_b].reshape(bsz, n_frames, w_b, 2)
        g_b = torch.sigmoid(g_raw + dec.gate_bias_init)
        dw0_list.append(dw0_b)
        g_m_list.append(g_b[..., 0].transpose(1, 2))
        g_s_list.append(g_b[..., 1].transpose(1, 2))
        r_raw = 2.0 * torch.tanh(out_b[:, :, 10 * w_b : 14 * w_b]).reshape(bsz, n_frames, w_b, 4)
        zx_b = z_x_c[:, :, s_b:e_b, :]
        zs_b = z_s_c[:, :, s_b:e_b, :]
        band_rms = torch.sqrt(
            torch.maximum(zx_b.abs().square().mean(dim=(1, 2), keepdim=True), zs_b.abs().square().mean(dim=(1, 2), keepdim=True)) + 1e-6
        )
        r_m_list.append(torch.complex(r_raw[..., 0].transpose(1, 2), r_raw[..., 1].transpose(1, 2)) * band_rms.squeeze(1))
        r_s_list.append(torch.complex(r_raw[..., 2].transpose(1, 2), r_raw[..., 3].transpose(1, 2)) * band_rms.squeeze(1))

    dw0 = torch.cat(dw0_list, dim=2)
    g_ms = torch.stack([torch.cat(g_m_list, dim=1), torch.cat(g_s_list, dim=1)], dim=1)
    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)
    f_w = z_x_c + dec._apply_2x2_complex(dw0, z_x_c)
    mf_raw = 2.0 * torch.tanh(dec.mf_head(hs))
    dwk_bins = mf_raw.reshape(bsz, n_frames, 96, dec.n_taps_other, 8)[:, :, dec.subband_map, :, :]
    for tap_idx, k_off in enumerate(dec.mf_offsets):
        if abs(k_off) >= n_frames:
            continue
        if k_off < 0:
            z_shifted = F.pad(z_x_c[..., : n_frames + k_off], (-k_off, 0))
        else:
            z_shifted = F.pad(z_x_c[..., k_off:], (0, k_off))
        f_w = f_w + dec._apply_2x2_complex(dwk_bins[:, :, :, tap_idx, :], z_shifted)

    rms_x_raw = torch.exp(raw_stats[:, 0].float())
    feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
    u_wb = torch.sigmoid(model.utility_net(feats))
    u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=model.band_map_4)
    dz_span = max(model.u_deadzone_hi - model.u_deadzone_lo, 1e-4)
    u_eff = torch.clamp((u_loc - model.u_deadzone_lo) / dz_span, 0.0, 1.0)

    gamma_band = 0.90 * torch.sigmoid(model.gamma_band_logits)
    gamma_bins = gamma_band[dec.band_map][None, None, :, None]
    gm_eff = g_ms + u_eff * gamma_bins * (1.0 - g_ms)

    # Exact parity check against forward_normalized
    mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
    mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
    u_mix = (1.0 - u_eff) * (f_w / mag_p) + u_eff * (z_s_c / mag_s)
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat = ((1.0 - gm_eff) * mag_p + gm_eff * mag_s) * (u_mix / u_norm) + dec.residual_scale * (1.0 - u_eff) * r_ms
    y_repro = ms_to_lr(istft_ms(z_hat, length=n, n_fft=model.n_fft, hop=model.hop))
    y_model, diag = model.forward_normalized(x_in, s_in, raw_stats)
    parity = float(torch.max(torch.abs(y_repro - y_model)).item())
    assert parity < 1e-5, f"Parity mismatch: {parity}"

    # Spectrogram log-magnitude Mid channel (normalized to [0, 1] by dB range [-65, 0] relative to max)
    mag_mid = torch.sqrt(z_x_c[0, 0].real ** 2 + z_x_c[0, 0].imag ** 2 + 1e-10).numpy()
    db_mid = 20.0 * np.log10(mag_mid / (mag_mid.max() + 1e-8) + 1e-8)
    spec_01 = np.clip((db_mid + 65.0) / 65.0, 0.0, 1.0)

    # Display first 513 bins (0 - 11.0 kHz) or full 1025 bins; full 1025 shows high-band gamma attenuation too!
    u_eff_np = u_eff[0, 0].numpy()
    gm_eff_np = gm_eff[0, 0].numpy()

    return {
        "spec_b64": _array_to_png_b64(spec_01, "spec"),
        "ueff_b64": _array_to_png_b64(u_eff_np, "gate"),
        "gmeff_b64": _array_to_png_b64(gm_eff_np, "gate"),
        "u_loc_mean": float(diag["u_loc_mean"].item()),
        "u_eff_mean": float(diag["u_eff_mean"].item()),
        "gm_eff_mean": float(diag["gm_eff_mean"].item()),
        "g_mean_M": float(diag["g_mean_M"].item()),
        "g_mean_S": float(diag["g_mean_S"].item()),
        "res_rms": float(diag["res_rms"].item()),
        "parity": parity,
        "rms_x": float(np.sqrt(np.mean(x_np[:, st : st + n] ** 2))),
    }


def _load_stereo_exact(path: Path, frames: int) -> np.ndarray:
    y, sr = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError(f"Unexpected SR {sr} in {path}")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    return y.T.copy()


def _select_two_real_clips() -> tuple[dict, dict]:
    manifest = json.loads(MANIFEST_DEV280.read_text(encoding="utf-8"))
    rev_rec = None
    lin_rec = None
    # Prefer single-degradation clips that exist locally and have healthy RMS in 10..18s
    for rec in manifest:
        degs = rec["degradations"]
        p_in = ROOT / rec["paths"]["input"]
        p_a0 = ROOT / rec["paths"]["A0"]
        if not (p_in.is_file() and p_a0.is_file()):
            continue
        if rev_rec is None and degs in (["big"], ["real"]):
            x_tmp, _ = sf.read(str(p_in), start=10 * SR, frames=8 * SR, dtype="float32")
            if float(np.sqrt(np.mean(x_tmp**2))) > 0.04:
                rev_rec = rec
        if lin_rec is None and degs in (["bright"], ["boom"], ["dark"]):
            x_tmp, _ = sf.read(str(p_in), start=10 * SR, frames=8 * SR, dtype="float32")
            if float(np.sqrt(np.mean(x_tmp**2))) > 0.04:
                lin_rec = rec
        if rev_rec is not None and lin_rec is not None:
            break
    if rev_rec is None or lin_rec is None:
        raise RuntimeError("Could not find both real Reverb and Non-Reverb clips locally")
    return rev_rec, lin_rec


def build_fig10(model: V5BlindRouteNet) -> dict[str, object]:
    rev_rec, lin_rec = _select_two_real_clips()
    samples = []
    for label, rec in [("BÀI A (Phi tuyến: Reverb)", rev_rec), ("BÀI B (Tuyến tính: EQ)", lin_rec)]:
        frames = int(rec["frames"])
        x_np = _load_stereo_exact(ROOT / rec["paths"]["input"], frames)
        s_np = _load_stereo_exact(ROOT / rec["paths"]["A0"], frames)
        s_al = align_teacher_to_input(x_np, s_np)
        res = _extract_real_clip_maps(model, x_np, s_al, start_sec=10.0, dur_sec=8.0)
        res["label"] = label
        res["sample_id"] = rec["sample_id"]
        res["degradations"] = rec["degradations"]
        res["start_sec"] = 10.0
        res["dur_sec"] = 8.0
        samples.append(res)

    w, h = 1140, 620
    s = svg_header(w, h, "Ảnh thật từ checkpoint V5-BlindRoute-v3 trên 2 đoạn nhạc Dev 280")
    s.append(text(570, 36, "HÌNH 10. BÊN TRONG BỘ NÃO V5-BLINDROUTE-V3 TRÊN 2 ĐOẠN NHẠC THẬT (8.0 GIÂY)", 18.5, "#0f172a", "bold", "middle"))
    s.append(text(570, 58, "Trích xuất trực tiếp từ checkpoint best.pt trên 2 bài thật thuộc Dev 280 (giây 10.0–18.0, parity = 0.0)", 13, "#475569", "normal", "middle"))

    col_titles = [
        "1. Phổ đầu vào log|Z_x| (0 -> 22 kHz)",
        "2. Bản đồ Radar Mù u_eff(f, t)",
        "3. Cổng trộn Biên độ gm_eff(f, t)",
    ]
    for ci, ct in enumerate(col_titles):
        cx = 235 + ci * 320
        s.append(text(cx, 88, ct, 13.5, "#0f172a", "bold", "middle"))

    # Colorbar on the right for [0.0 .. 1.0]
    cb_x, cb_y, cb_w, cb_h = 1058, 128, 20, 395
    cb_grad = np.linspace(1.0, 0.0, 200)[:, None]
    cb_rgb = _colormap_rgb(cb_grad, "gate")
    cb_im = Image.fromarray(np.repeat(cb_rgb, cb_w, axis=1), mode="RGB")
    buf = io.BytesIO()
    cb_im.save(buf, format="PNG")
    cb_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    s.append(f'<image x="{cb_x}" y="{cb_y}" width="{cb_w}" height="{cb_h}" href="data:image/png;base64,{cb_b64}"/>')
    s.append(f'<rect x="{cb_x}" y="{cb_y}" width="{cb_w}" height="{cb_h}" fill="none" stroke="#334155" stroke-width="1"/>')
    s.append(text(cb_x + cb_w + 6, cb_y + 10, "1.0", 11.5, "#dc2626", "bold"))
    s.append(text(cb_x + cb_w + 6, cb_y + cb_h * 0.5 + 4, "0.5", 11.5, "#059669", "bold"))
    s.append(text(cb_x + cb_w + 6, cb_y + cb_h, "0.0", 11.5, "#1e3a8a", "bold"))
    s.append(text(cb_x + 10, cb_y - 12, "Gate", 11.5, "#334155", "bold", "middle"))

    for ri, smp in enumerate(samples):
        ry = 106 + ri * 244
        is_rev = ri == 0
        row_bg = "#fff7ed" if is_rev else "#eff6ff"
        row_st = "#ea580c" if is_rev else "#2563eb"
        s.append(box(24, ry, 1018, 224, row_bg, row_st, rx=10, shadow=False))
        # Left stats column
        s.append(text(38, ry + 26, smp["label"], 13, "#c2410c" if is_rev else "#1d4ed8", "bold"))
        s.append(text(38, ry + 48, f"ID: {smp['sample_id']}", 11.5, "#334155", "bold", mono=True))
        s.append(text(38, ry + 66, f"Suy hao: {', '.join(smp['degradations'])}", 11.5, "#334155"))
        s.append(text(38, ry + 96, f"u_loc TB  = {smp['u_loc_mean']:.3f}", 12, "#0f172a", "bold", mono=True))
        s.append(text(38, ry + 116, f"u_eff TB  = {smp['u_eff_mean']:.3f}", 12.5, "#c2410c" if is_rev else "#15803d", "bold", mono=True))
        s.append(text(38, ry + 136, f"gm_eff TB = {smp['gm_eff_mean']:.3f}", 12.5, "#7c3aed" if is_rev else "#1d4ed8", "bold", mono=True))
        s.append(text(38, ry + 156, f"g_ms (M)  = {smp['g_mean_M']:.3f}", 11.5, "#475569", mono=True))
        s.append(text(38, ry + 188, "Mở đường cho S!" if is_rev else "Đóng bảo vệ P!", 12.5, "#b91c1c" if is_rev else "#15803d", "bold"))

        imgs = [smp["spec_b64"], smp["ueff_b64"], smp["gmeff_b64"]]
        for ci, b64 in enumerate(imgs):
            ix = 195 + ci * 282
            iy = ry + 16
            iw, ih = 258, 170
            s.append(f'<image x="{ix}" y="{iy}" width="{iw}" height="{ih}" href="data:image/png;base64,{b64}"/>')
            s.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="none" stroke="#334155" stroke-width="1.2"/>')
            s.append(text(ix - 4, iy + 10, "22k", 10, "#475569", anchor="end"))
            s.append(text(ix - 4, iy + ih, "0", 10, "#475569", anchor="end"))
            s.append(text(ix, iy + ih + 14, "10s", 10, "#475569"))
            s.append(text(ix + iw, iy + ih + 14, "18s", 10, "#475569", anchor="end"))

    s.append(text(560, 594, "Nhận xét thật: Trên bài Reverb, dải thấp-trung sáng rực màu vàng/đỏ (gm_eff cao) còn 2 dải trên cùng tối lại (γ≈0.20 chống chói); trên bài EQ tuyến tính, gần như toàn bộ bản đồ xanh thẫm giữ nguyên P!", 12.2, "#0f172a", "bold", "middle"))
    write_svg("fig10_real_clips_v3.svg", s)
    return {
        "samples": [
            {k: v for k, v in smp.items() if not k.endswith("_b64")}
            for smp in samples
        ]
    }


# ---------------------------------------------------------------------------
# Figure 11: Evolution & Pareto on Dev 280
# ---------------------------------------------------------------------------
def build_fig11() -> None:
    w, h = 1120, 580
    s = svg_header(w, h, "Đường biên Pareto và tiến hóa V5 trên Dev 280")
    s.append(text(560, 36, "HÌNH 11. TIẾN HÓA VÀ ĐƯỜNG BIÊN PARETO TRÊN DEV 280 (N = 280 CLIPS)", 19.5, "#0f172a", "bold", "middle"))
    s.append(text(560, 60, "Mục tiêu lý tưởng nằm góc TRÊN-PHẢI: Giữ sóng thật tốt (SSIM cao) + Nghe hay như Teacher (PQ cao) + 0 vi phạm Guard", 13, "#475569", "normal", "middle"))

    # Plot area: x = SSIM [0.58 .. 0.85], y = PQ [7.22 .. 7.68]
    px0, py0, pw, ph = 110.0, 465.0, 680.0, 365.0

    def sx(ssim: float) -> float:
        return px0 + ((ssim - 0.58) / (0.85 - 0.58)) * pw

    def sy(pq: float) -> float:
        return py0 - ((pq - 7.22) / (7.68 - 7.22)) * ph

    # Ideal top-right corner shading
    s.append(f'<rect x="{sx(0.79):.1f}" y="{sy(7.68):.1f}" width="{sx(0.85)-sx(0.79):.1f}" height="{sy(7.50)-sy(7.68):.1f}" fill="#dcfce7" opacity="0.45" rx="8"/>')
    s.append(text(sx(0.82), sy(7.665), "Vùng Pareto tối ưu", 12, "#15803d", "bold", "middle"))

    # Grid
    for xv in [0.60, 0.65, 0.70, 0.75, 0.80, 0.85]:
        xx = sx(xv)
        s.append(line(xx, py0, xx, py0 - ph, "#e2e8f0", 1.0, dash="3,3"))
        s.append(text(xx, py0 + 20, f"{xv:.2f}", 11.5, "#475569", anchor="middle"))
    for yv in [7.25, 7.35, 7.45, 7.55, 7.65]:
        yy = sy(yv)
        s.append(line(px0, yy, px0 + pw, yy, "#e2e8f0", 1.0, dash="3,3"))
        s.append(text(px0 - 10, yy + 4, f"{yv:.2f}", 11.5, "#475569", anchor="end"))

    s.append(line(px0, py0, px0 + pw + 12, py0, "#334155", 2.0, "arr-dark"))
    s.append(line(px0, py0, px0, py0 - ph - 14, "#334155", 2.0, "arr-dark"))
    s.append(text(px0 + pw / 2, py0 + 44, "All SSIM ↑ (Độ giống cấu trúc sóng & phổ gốc)", 13.5, "#0f172a", "bold", "middle"))
    s.append(text(px0 - 10, py0 - ph - 20, "All PQ ↑", 13.5, "#0f172a", "bold", "end"))

    # Arrows CTF -> v1 -> v2 -> v3 -> Iter1
    s.append(line(sx(0.8304), sy(7.2657), sx(0.8247), sy(7.5020), "#94a3b8", 2.0, "arr-dark", dash="4,3"))
    s.append(line(sx(0.8247), sy(7.5020), sx(0.8224), sy(7.5067), "#94a3b8", 2.0, "arr-dark", dash="4,3"))
    s.append(line(sx(0.8224), sy(7.5067), sx(0.8089), sy(7.5737), "#7c3aed", 2.4, "arr-purple"))

    points = [
        ("A0 (SonicMaster)", 0.6064, 7.6452, "#ea580c", 11, +14, -8, "FAD 0.1674"),
        ("v3_blind (Phase 1)", 0.7277, 7.5568, "#64748b", 8, +12, +4, "FAD 0.1159"),
        ("v4_4", 0.8260, 7.3339, "#94a3b8", 8, -14, +4, "end"),
        ("V5-Base-CTF (H1 Collapse)", 0.8304, 7.2657, "#ef4444", 10, -14, -4, "end|3 FAIL"),
        ("v1 (FAIL stereo)", 0.8247, 7.5020, "#f59e0b", 8, -14, +14, "end"),
        ("v2 (FAIL bright)", 0.8224, 7.5067, "#f59e0b", 8, -14, -6, "end"),
        ("V4-8 A1 (Có nhãn Reverb)", 0.8220, 7.5820, "#0891b2", 10, +12, -10, "Mốc có nhãn"),
        ("V5-BlindRoute Iter1", 0.8174, 7.5372, "#2563eb", 10, +12, +14, "0 FAIL · KL 0.952"),
        ("V5-BlindRoute-v3 (CHỐT)", 0.8089, 7.5737, "#16a34a", 13, -16, -12, "end|0 FAIL · FAD 0.1037"),
    ]
    for nm, xv, yv, col, rad, dx, dy, note in points:
        cx, cy = sx(xv), sy(yv)
        s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad}" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        anc = "end" if note.startswith("end") else "start"
        clean_note = note.replace("end|", "").replace("end", "")
        s.append(text(cx + dx, cy + dy, nm, 12.5 if "CHỐT" in nm else 11.5, col, "bold", anc))
        if clean_note:
            s.append(text(cx + dx, cy + dy + 15, clean_note, 10.5, "#334155", "normal", anc))

    # Legend / Summary card on right
    s.append(box(815, 100, 275, 365, "#f8fafc", "#cbd5e1"))
    s.append(text(952, 128, "Tóm tắt bước nhảy V5", 15, "#0f172a", "bold", "middle"))
    summary_lines = [
        ("So với A0 (Teacher):", "#ea580c", [
            "• SSIM: 0.606 -> 0.809 (+0.203)",
            "• KL×1000: 1.106 -> 0.993 (-10%)",
            "• FAD: 0.167 -> 0.104 (-38%!)",
            "• PQ: 7.645 -> 7.574 (giữ sát!)",
        ]),
        ("So với V5-Base-CTF:", "#dc2626", [
            "• All PQ: 7.266 -> 7.574 (+0.308)",
            "• Rev PQ: 6.759 -> 7.405 (+0.647)",
            "• Vi phạm: 3/15 -> 0/15 PASS",
        ]),
        ("So với V4-8 A1 (có nhãn):", "#0891b2", [
            "• v3 dùng 0 nhãn suy hao,",
            "  nhưng thắng luôn FAD (0.1037)",
            "  và Reverb PQ (7.4051)!",
        ]),
    ]
    cur_y = 158
    for hdr, hcol, blines in summary_lines:
        s.append(text(832, cur_y, hdr, 12.5, hcol, "bold"))
        cur_y += 20
        for bl in blines:
            s.append(text(838, cur_y, bl, 11.8, "#1e293b"))
            cur_y += 18
        cur_y += 12

    s.append(text(560, 548, "Đường đi từ V5-Base-CTF (đỏ, góc dưới) lên V5-BlindRoute-v3 (xanh lá, góc trên-phải) minh họa trọn vẹn giá trị của H1 + H2 + H3.", 12.5, "#334155", "bold", "middle"))
    write_svg("fig11_evolution_dev280.svg", s)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # Load real v3 checkpoint
    ckpt = torch.load(CKPT_V3, map_location="cpu", weights_only=False)
    cfg = ckpt.get("inference_config", {})
    model = V5BlindRouteNet(
        hop=int(cfg.get("hop", 512)),
        gate_bias_init=float(cfg.get("gate_bias_init", -3.5)),
        u_deadzone_lo=float(cfg.get("u_deadzone_lo", 0.25)),
        u_deadzone_hi=float(cfg.get("u_deadzone_hi", 0.57)),
        gamma_init_hi=float(cfg.get("gamma_init_hi", 0.0)),
        use_iter_gamma=bool(cfg.get("use_iter_gamma", False)),
    )
    model.load_state_dict(ckpt["model"], strict=True)
    model.eval()
    gamma_vals = [float(x) for x in (0.90 * torch.sigmoid(ckpt["model"]["gamma_band_logits"]))]

    build_fig01()
    build_fig02()
    build_fig03()
    build_fig04()
    build_fig05()
    build_fig06()
    build_fig07(gamma_vals)
    build_fig08()
    build_fig09()
    real_meta = build_fig10(model)
    build_fig11()

    real_meta["gamma_band_24"] = [round(x, 4) for x in gamma_vals]
    real_meta["inference_config"] = cfg
    (FIG_DIR / "real_examples_meta.json").write_text(json.dumps(real_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated 11 SVGs and real_examples_meta.json in {FIG_DIR}", flush=True)


if __name__ == "__main__":
    main()

"""Build single-file offline HTML ebook HYBRID_V5_BOOK.html from HYBRID_V5_BOOK.md, 11 SVGs, and 2 JS Interactive Labs."""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(r"d:\SonicMaster_Reproducing")
BOOK_DIR = ROOT / "docs/v5_book"
MD_PATH = BOOK_DIR / "HYBRID_V5_BOOK.md"
HTML_PATH = BOOK_DIR / "HYBRID_V5_BOOK.html"
FIG_DIR = BOOK_DIR / "figures"


def _load_inline_svg(rel_path: str, idx: int) -> str:
    p = BOOK_DIR / rel_path
    raw = p.read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>\s*", "", raw, count=1)
    prefix = f"fig{idx:02d}_"
    for old_id in ["arr-dark", "arr-blue", "arr-orange", "arr-green", "arr-red", "arr-purple", "shadow"]:
        raw = raw.replace(f'id="{old_id}"', f'id="{prefix}{old_id}"')
        raw = raw.replace(f'url(#{old_id})', f'url(#{prefix}{old_id})')
    return f'<div class="svg-wrap" data-fig="{idx}">{raw}</div>'


def _format_inline(text: str) -> str:
    # Protect inline code first
    code_spans: list[str] = []

    def _save_code(m: re.Match[str]) -> str:
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _save_code, text)

    # Protect math spans $...$
    math_spans: list[str] = []

    def _save_math(m: re.Match[str]) -> str:
        expr = html.escape(m.group(1))
        expr = expr.replace(r"\text{", "").replace(r"\operatorname{", "")
        expr = expr.replace(r"\cdot", "·").replace(r"\times", "×").replace(r"\approx", "≈")
        expr = expr.replace(r"\le", "≤").replace(r"\ge", "≥").replace(r"\ll", "≪").replace(r"\gg", "≫")
        expr = expr.replace(r"\in", "∈").replace(r"\to", "→").replace(r"\Rightarrow", "⇒")
        expr = expr.replace(r"\sigma", "σ").replace(r"\eta", "η").replace(r"\gamma", "γ").replace(r"\Delta", "Δ")
        expr = expr.replace(r"\hat{Z}", "Ẑ").replace(r"\hat{u}", "û").replace(r"\bar{u}", "ū")
        expr = expr.replace(r"\mathcal{L}", "ℒ").replace(r"\mathcal{C}", "𝒞").replace(r"\Big", "").replace(r"\big", "")
        expr = expr.replace(r"\!", "").replace(r"\;", " ").replace(r"\,", " ")
        math_spans.append(f'<span class="math-inline">{expr}</span>')
        return f"\x00MATH{len(math_spans) - 1}\x00"

    text = re.sub(r"\$([^\$]+)\$", _save_math, text)

    # Markdown links [label](url)
    links: list[str] = []

    def _save_link(m: re.Match[str]) -> str:
        lbl = html.escape(m.group(1))
        url = m.group(2)
        if url.startswith("#"):
            a_tag = f'<a href="{html.escape(url)}">{lbl}</a>'
        else:
            a_tag = f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{lbl}</a>'
        links.append(a_tag)
        return f"\x00LINK{len(links) - 1}\x00"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _save_link, text)

    # Escape remaining HTML, then apply bold & italic
    out = html.escape(text)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", out)

    for i, val in enumerate(links):
        out = out.replace(f"\x00LINK{i}\x00", val)
    for i, val in enumerate(math_spans):
        out = out.replace(f"\x00MATH{i}\x00", val)
    for i, val in enumerate(code_spans):
        out = out.replace(f"\x00CODE{i}\x00", val)
    return out


def _render_math_block(expr: str) -> str:
    clean = html.escape(expr.strip())
    for k, v in [
        (r"\qquad", "   "),
        (r"\quad", "  "),
        (r"\operatorname{clip}", "clip"),
        (r"\operatorname{mean}", "mean"),
        (r"\operatorname{RMS}", "RMS"),
        (r"\text{Side}", "Side"),
        (r"\text{Mid}", "Mid"),
        (r"\text{Nyquist}", "Nyquist"),
        (r"\text{fused}", "fused"),
        (r"\text{mix}", "mix"),
        (r"\text{loc}", "loc"),
        (r"\text{eff}", "eff"),
        (r"\text{lo}", "lo"),
        (r"\text{hi}", "hi"),
        (r"\text{ms}", "ms"),
        (r"\text{hm}", "hm"),
        (r"\text{lm}", "lm"),
        (r"\text{rel}", "rel"),
        (r"\text{env}", "env"),
        (r"\text{comp}", "comp"),
        (r"\text{local}", "local"),
        (r"\cdot", "·"),
        (r"\times", "×"),
        (r"\approx", "≈"),
        (r"\in", "∈"),
        (r"\Rightarrow", "⇒"),
        (r"\sigma", "σ"),
        (r"\eta", "η"),
        (r"\gamma", "γ"),
        (r"\sqrt", "√"),
        (r"\left", ""),
        (r"\right", ""),
        (r"\Big", ""),
        (r"\big", ""),
        (r"\,", " "),
        (r"\;", " "),
        (r"\!", ""),
    ]:
        clean = clean.replace(k, v)
    clean = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1) / (\2)", clean)
    clean = clean.replace(r"\hat{Z}", "Ẑ").replace(r"\hat{u}", "û")
    clean = clean.replace(r"\mathcal{L}", "ℒ").replace(r"\mathcal{C}", "𝒞")
    return f'<div class="math-block"><code>{clean}</code></div>'


LAB1_HTML = """
<section class="lab-card" id="lab1">
  <div class="lab-header">
    <span class="lab-badge">PHÒNG THÍ NGHIỆM 1 · TƯƠNG TÁC TRỰC TIẾP</span>
    <h3>Mô phỏng Phản thực tế (s_rel → u*) &amp; Vùng Chết (Deadzone → u_eff)</h3>
    <p>Hãy kéo các thanh trượt để tự tay chứng kiến cách Radar Mù Stage 1 biến khoảng cách điều chế (<code>d_P</code>, <code>d_S</code>) thành xác suất <code>u*</code> và bị cắt gọt qua Vùng Chết trước khi đi vào bộ trộn.</p>
  </div>
  <div class="lab-presets">
    <button type="button" onclick="lab1Preset(0.95, 0.35, 0.25, 0.57)">Reverb nặng (v3 Deadzone)</button>
    <button type="button" onclick="lab1Preset(0.22, 0.40, 0.25, 0.57)">EQ tuyến tính sạch (v3 Deadzone)</button>
    <button type="button" onclick="lab1Preset(0.70, 0.48, 0.25, 0.75)">Reverb nhẹ bị v1/v2 bóp (u_hi=0.75)</button>
    <button type="button" onclick="lab1Preset(0.70, 0.48, 0.25, 0.57)">Cũng Reverb đó dưới v3 (u_hi=0.57)</button>
  </div>
  <div class="lab-grid">
    <div class="lab-controls">
      <label>Khoảng cách điều chế của P (d_P): <strong id="l1_dp_val">0.95</strong>
        <input id="l1_dp" type="range" min="0.05" max="1.50" step="0.01" value="0.95" oninput="updateLab1()">
      </label>
      <label>Khoảng cách điều chế của Teacher S (d_S): <strong id="l1_ds_val">0.35</strong>
        <input id="l1_ds" type="range" min="0.05" max="1.50" step="0.01" value="0.35" oninput="updateLab1()">
      </label>
      <label>Ngưỡng dưới Deadzone (u_lo): <strong id="l1_ulo_val">0.25</strong>
        <input id="l1_ulo" type="range" min="0.05" max="0.45" step="0.01" value="0.25" oninput="updateLab1()">
      </label>
      <label>Ngưỡng trên Deadzone (u_hi): <strong id="l1_uhi_val">0.57</strong>
        <input id="l1_uhi" type="range" min="0.35" max="0.95" step="0.01" value="0.57" oninput="updateLab1()">
      </label>
      <div class="lab-readout" id="l1_readout"></div>
    </div>
    <div class="lab-viz">
      <svg id="lab1_svg" viewBox="0 0 600 250" width="100%" height="auto"></svg>
    </div>
  </div>
</section>
"""

LAB2_HTML = """
<section class="lab-card" id="lab2">
  <div class="lab-header">
    <span class="lab-badge lab-badge-purple">PHÒNG THÍ NGHIỆM 2 · BÀN TRỘN SỐ PHỨC</span>
    <h3>So Sánh Cộng Thẳng (V5-Base-CTF) vs Định Tuyến Tách 3 Ngả (V5-BlindRoute-v3)</h3>
    <p>Tăng thử góc lệch pha <code>Δφ</code> lên 130°–160° (đúng tình huống Diffusion trên Reverb) và quan sát: hình trái bị <strong>lõm ngắn mũi tên biên độ</strong>, còn hình phải giữ nguyên biên độ và điều chỉnh trọng số phạt pha <code>w(t,f)</code>.</p>
  </div>
  <div class="lab-presets">
    <button type="button" onclick="lab2Preset(0.42, 140, 0.08, 0.75, 0.80)">Reverb thật (1144328_deg4, Δφ=140°)</button>
    <button type="button" onclick="lab2Preset(0.08, 25, 0.03, 0.65, 0.80)">EQ tuyến tính (1144328_deg1, Δφ=25°)</button>
    <button type="button" onclick="lab2Preset(0.80, 145, 0.05, 0.20, 0.80)">Dải siêu cao b23 (γ=0.20 chống chói)</button>
  </div>
  <div class="lab-grid">
    <div class="lab-controls">
      <label>Xác suất thô từ Radar (u_loc): <strong id="l2_uloc_val">0.42</strong>
        <input id="l2_uloc" type="range" min="0.00" max="1.00" step="0.01" value="0.42" oninput="updateLab2()">
      </label>
      <label>Độ lệch pha giữa S và P (Δφ độ): <strong id="l2_dphi_val">140°</strong>
        <input id="l2_dphi" type="range" min="0" max="180" step="1" value="140" oninput="updateLab2()">
      </label>
      <label>Gate nền của P (g_ms): <strong id="l2_gms_val">0.08</strong>
        <input id="l2_gms" type="range" min="0.00" max="0.30" step="0.01" value="0.08" oninput="updateLab2()">
      </label>
      <label>Trần biên độ dải γ(f): <strong id="l2_gam_val">0.75</strong>
        <input id="l2_gam" type="range" min="0.10" max="0.90" step="0.01" value="0.75" oninput="updateLab2()">
      </label>
      <label>Hệ số nới lỏng loss cục bộ η: <strong id="l2_eta_val">0.80</strong>
        <input id="l2_eta" type="range" min="0.00" max="1.00" step="0.05" value="0.80" oninput="updateLab2()">
      </label>
      <div class="lab-readout" id="l2_readout"></div>
    </div>
    <div class="lab-viz">
      <svg id="lab2_svg" viewBox="0 0 620 275" width="100%" height="auto"></svg>
    </div>
  </div>
</section>
"""


def md_to_html_body(md_text: str) -> tuple[str, list[tuple[str, str]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    fig_counter = 0
    in_table = False
    table_rows: list[list[str]] = []
    in_quote = False
    quote_lines: list[str] = []
    in_list: str | None = None
    i = 0

    def _flush_list() -> None:
        nonlocal in_list
        if in_list == "ul":
            out.append("</ul>")
        elif in_list == "ol":
            out.append("</ol>")
        in_list = None

    def _flush_quote() -> None:
        nonlocal in_quote, quote_lines
        if in_quote:
            inner = "<br>".join(_format_inline(q) for q in quote_lines)
            out.append(f'<blockquote class="callout">{inner}</blockquote>')
            in_quote = False
            quote_lines = []

    def _flush_table() -> None:
        nonlocal in_table, table_rows
        if not in_table:
            return
        if len(table_rows) >= 2:
            hdr = table_rows[0]
            body = table_rows[2:]  # skip separator
            html_t = ['<div class="table-wrap"><table><thead><tr>']
            for cell in hdr:
                html_t.append(f"<th>{_format_inline(cell)}</th>")
            html_t.append("</tr></thead><tbody>")
            for row in body:
                html_t.append("<tr>")
                for cell in row:
                    html_t.append(f"<td>{_format_inline(cell)}</td>")
                html_t.append("</tr>")
            html_t.append("</tbody></table></div>")
            out.append("".join(html_t))
        in_table = False
        table_rows = []

    pending_anchor: str | None = None

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        # Skip manual anchor tags and apply them to next h2
        m_anc = re.match(r'^<a\s+id="([^"]+)"></a>$', stripped)
        if m_anc:
            _flush_list()
            _flush_quote()
            _flush_table()
            pending_anchor = m_anc.group(1)
            i += 1
            continue

        # Math block $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            _flush_list()
            _flush_quote()
            _flush_table()
            out.append(_render_math_block(stripped[2:-2]))
            i += 1
            continue

        # Image markdown ![alt](figures/...)
        m_img = re.match(r"^!\[([^\]]*)\]\((figures/[^)]+)\)$", stripped)
        if m_img:
            _flush_list()
            _flush_quote()
            _flush_table()
            fig_counter += 1
            alt = m_img.group(1)
            rel_p = m_img.group(2)
            out.append(f'<figure class="fig-card">{_load_inline_svg(rel_p, fig_counter)}<figcaption>{html.escape(alt)}</figcaption></figure>')
            i += 1
            continue

        # Table rows
        if stripped.startswith("|") and stripped.endswith("|"):
            _flush_list()
            _flush_quote()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            in_table = True
            table_rows.append(cells)
            i += 1
            continue
        else:
            _flush_table()

        # Blockquote
        if stripped.startswith("> "):
            _flush_list()
            in_quote = True
            quote_lines.append(stripped[2:])
            i += 1
            continue
        else:
            _flush_quote()

        # Headings
        if stripped.startswith("# "):
            _flush_list()
            out.append(f'<h1 class="book-title">{_format_inline(stripped[2:])}</h1>')
            i += 1
            continue
        if stripped.startswith("## "):
            _flush_list()
            title_txt = stripped[3:]
            # Skip Mục Lục Nhanh section since sidebar covers it cleanly
            if "Mục Lục Nhanh" in title_txt:
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("---"):
                    i += 1
                continue
            anc = pending_anchor or f"sec-{len(toc)+1}"
            pending_anchor = None
            if anc in ("chuong-5",):
                out.append(LAB1_HTML)
            elif anc in ("chuong-7",):
                out.append(LAB2_HTML)
            toc.append((anc, title_txt))
            out.append(f'<h2 id="{html.escape(anc)}">{_format_inline(title_txt)}</h2>')
            i += 1
            continue
        if stripped.startswith("### "):
            _flush_list()
            out.append(f"<h3>{_format_inline(stripped[4:])}</h3>")
            i += 1
            continue

        # Horizontal rule
        if stripped == "---":
            _flush_list()
            out.append("<hr>")
            i += 1
            continue

        # Sub-list indented items (check BEFORE unindented list items)
        if ln.startswith("   - ") or ln.startswith("     - ") or re.match(r"^\s{2,}\d+\.\s+", ln):
            if in_list is None:
                out.append("<ul>")
                in_list = "ul"
            sub_txt = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", ln)
            out.append(f'<li class="sub-li">{_format_inline(sub_txt)}</li>')
            i += 1
            continue

        # Lists
        m_ul = re.match(r"^[-*]\s+(.*)$", ln)
        m_ol = re.match(r"^\d+\.\s+(.*)$", ln)
        if m_ul:
            if in_list != "ul":
                _flush_list()
                out.append("<ul>")
                in_list = "ul"
            out.append(f"<li>{_format_inline(m_ul.group(1))}</li>")
            i += 1
            continue
        if m_ol:
            if in_list != "ol":
                _flush_list()
                out.append("<ol>")
                in_list = "ol"
            out.append(f"<li>{_format_inline(m_ol.group(1))}</li>")
            i += 1
            continue

        if stripped == "":
            _flush_list()
            i += 1
            continue

        _flush_list()
        out.append(f"<p>{_format_inline(stripped)}</p>")
        i += 1

    _flush_list()
    _flush_quote()
    _flush_table()
    return "\n".join(out), toc


def build_html() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body_html, toc = md_to_html_body(md_text)

    toc_items = "\n".join(
        f'<li><a class="toc-link" href="#{html.escape(anc)}" data-target="{html.escape(anc)}">{html.escape(tit)}</a></li>'
        for anc, tit in toc
    )

    page = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sổ Tay Minh Họa Hybrid-V5 — Từ Sóng Âm Thanh Đến V5-BlindRoute-v3</title>
<style>
  :root {{
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-alt: #f1f5f9;
    --text: #0f172a;
    --muted: #475569;
    --border: #e2e8f0;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --purple: #7c3aed;
    --purple-soft: #faf5ff;
    --orange: #ea580c;
    --green: #16a34a;
    --code-bg: #f1f5f9;
  }}
  html[data-theme="dark"] {{
    --bg: #0b1120;
    --surface: #111827;
    --surface-alt: #1e293b;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --border: #334155;
    --accent: #60a5fa;
    --accent-soft: #172554;
    --purple: #a78bfa;
    --purple-soft: #2e1065;
    --orange: #fb923c;
    --green: #4ade80;
    --code-bg: #1e293b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif;
    line-height: 1.72;
    font-size: 16.5px;
  }}
  .layout {{
    display: flex;
    max-width: 1440px;
    margin: 0 auto;
    min-height: 100vh;
  }}
  .sidebar {{
    width: 300px;
    flex-shrink: 0;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    padding: 24px 18px;
    background: var(--surface);
    border-right: 1px solid var(--border);
  }}
  .brand {{
    font-size: 1.08rem;
    font-weight: 800;
    color: var(--accent);
    margin-bottom: 6px;
  }}
  .brand-sub {{
    font-size: 0.84rem;
    color: var(--muted);
    margin-bottom: 14px;
  }}
  .theme-btn {{
    width: 100%;
    padding: 8px 12px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface-alt);
    color: var(--text);
    font-weight: 600;
    cursor: pointer;
    margin-bottom: 16px;
  }}
  .theme-btn:hover {{ border-color: var(--accent); }}
  .toc-list {{
    list-style: none;
    padding: 0;
    margin: 0;
  }}
  .toc-link {{
    display: block;
    padding: 8px 10px;
    margin-bottom: 4px;
    border-radius: 8px;
    text-decoration: none;
    color: var(--muted);
    font-size: 0.9rem;
    font-weight: 500;
    border-left: 3px solid transparent;
    transition: all 0.15s ease;
  }}
  .toc-link:hover {{
    background: var(--surface-alt);
    color: var(--text);
  }}
  .toc-link.active {{
    background: var(--accent-soft);
    color: var(--accent);
    border-left-color: var(--accent);
    font-weight: 700;
  }}
  .main {{
    flex: 1;
    min-width: 0;
    padding: 36px 52px 80px;
    max-width: 1040px;
  }}
  h1.book-title {{
    font-size: 2.1rem;
    line-height: 1.25;
    margin-top: 0;
    margin-bottom: 18px;
    color: var(--text);
  }}
  h2 {{
    margin-top: 48px;
    padding-top: 18px;
    border-top: 2px solid var(--border);
    font-size: 1.55rem;
    color: var(--accent);
  }}
  h3 {{
    margin-top: 28px;
    font-size: 1.18rem;
    color: var(--text);
  }}
  a {{ color: var(--accent); }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    background: var(--code-bg);
    padding: 2px 6px;
    border-radius: 5px;
    font-size: 0.88em;
  }}
  .math-inline {{
    font-family: "Cambria Math", Georgia, serif;
    background: var(--accent-soft);
    padding: 1px 6px;
    border-radius: 5px;
    font-weight: 600;
  }}
  .math-block {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 4px solid var(--purple);
    padding: 12px 16px;
    border-radius: 8px;
    margin: 16px 0;
    overflow-x: auto;
    text-align: center;
  }}
  .math-block code {{
    background: transparent;
    font-size: 1.02rem;
    font-weight: 700;
  }}
  .callout {{
    margin: 18px 0;
    padding: 14px 18px;
    background: var(--accent-soft);
    border-left: 4px solid var(--accent);
    border-radius: 8px;
  }}
  .fig-card {{
    margin: 24px 0;
    padding: 14px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
  }}
  .svg-wrap svg {{
    width: 100%;
    height: auto;
    display: block;
    border-radius: 8px;
    background: #ffffff;
    cursor: zoom-in;
  }}
  .fig-card figcaption {{
    margin-top: 10px;
    text-align: center;
    font-size: 0.9rem;
    color: var(--muted);
    font-weight: 600;
  }}
  .table-wrap {{
    overflow-x: auto;
    margin: 18px 0;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface);
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.92rem;
  }}
  th, td {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    text-align: left;
  }}
  th {{
    background: var(--surface-alt);
    font-weight: 700;
  }}
  li.sub-li {{
    margin-left: 24px;
    list-style-type: circle;
  }}
  .lab-card {{
    margin: 34px 0;
    padding: 22px;
    background: var(--surface);
    border: 2px solid var(--accent);
    border-radius: 14px;
    box-shadow: 0 6px 20px rgba(37, 99, 235, 0.10);
  }}
  #lab2 {{
    border-color: var(--purple);
    box-shadow: 0 6px 20px rgba(124, 58, 237, 0.10);
  }}
  .lab-badge {{
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 800;
    letter-spacing: 0.04em;
    padding: 3px 10px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
    margin-bottom: 6px;
  }}
  .lab-badge-purple {{
    background: var(--purple-soft);
    color: var(--purple);
  }}
  .lab-header h3 {{ margin-top: 4px; margin-bottom: 6px; }}
  .lab-header p {{ margin-top: 0; font-size: 0.94rem; color: var(--muted); }}
  .lab-presets {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 16px;
  }}
  .lab-presets button {{
    padding: 6px 12px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface-alt);
    color: var(--text);
    font-size: 0.85rem;
    font-weight: 600;
    cursor: pointer;
  }}
  .lab-presets button:hover {{
    border-color: var(--accent);
    background: var(--accent-soft);
  }}
  .lab-grid {{
    display: grid;
    grid-template-columns: 310px 1fr;
    gap: 18px;
    align-items: start;
  }}
  .lab-controls label {{
    display: block;
    font-size: 0.88rem;
    font-weight: 600;
    margin-bottom: 10px;
  }}
  .lab-controls input[type="range"] {{
    width: 100%;
    margin-top: 4px;
    accent-color: var(--accent);
  }}
  .lab-readout {{
    margin-top: 10px;
    padding: 10px 12px;
    background: var(--surface-alt);
    border-radius: 8px;
    font-family: Consolas, monospace;
    font-size: 0.85rem;
    line-height: 1.55;
  }}
  .lab-viz svg {{
    background: #ffffff;
    border-radius: 10px;
    border: 1px solid var(--border);
  }}
  .modal-backdrop {{
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.82);
    z-index: 9999;
    align-items: center;
    justify-content: center;
    padding: 24px;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-content {{
    max-width: 95vw;
    max-height: 92vh;
    background: #ffffff;
    border-radius: 12px;
    padding: 12px;
    overflow: auto;
  }}
  @media (max-width: 980px) {{
    .layout {{ flex-direction: column; }}
    .sidebar {{ position: static; width: 100%; height: auto; border-right: none; border-bottom: 1px solid var(--border); }}
    .main {{ padding: 22px 18px 60px; }}
    .lab-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">HYBRID-V5 ILLUSTRATED</div>
    <div class="brand-sub">Giáo trình từ gốc đến ngọn (V5-BlindRoute-v3 · Offline Edition)</div>
    <button class="theme-btn" id="themeBtn" onclick="toggleTheme()">Chuyển Sáng / Tối</button>
    <ul class="toc-list">
      {toc_items}
      <li><a class="toc-link" href="#lab1">Phòng Lab 1: Radar &amp; Deadzone</a></li>
      <li><a class="toc-link" href="#lab2">Phòng Lab 2: Bàn trộn Tách Pha</a></li>
    </ul>
  </aside>
  <main class="main">
    {body_html}
  </main>
</div>
<div class="modal-backdrop" id="zoomModal" onclick="this.classList.remove('open')">
  <div class="modal-content" id="zoomContent"></div>
</div>

<script>
(function initTheme() {{
  const saved = localStorage.getItem('v5_book_theme');
  if (saved) document.documentElement.setAttribute('data-theme', saved);
}})();

function toggleTheme() {{
  const cur = document.documentElement.getAttribute('data-theme') || 'light';
  const nxt = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', nxt);
  localStorage.setItem('v5_book_theme', nxt);
}}

// Click-to-zoom SVG figures
document.querySelectorAll('.svg-wrap svg').forEach(svg => {{
  svg.addEventListener('click', () => {{
    const box = document.getElementById('zoomContent');
    box.innerHTML = svg.outerHTML;
    const zsvg = box.querySelector('svg');
    if (zsvg) {{ zsvg.style.width = '1100px'; zsvg.style.maxWidth = '90vw'; zsvg.style.height = 'auto'; }}
    document.getElementById('zoomModal').classList.add('open');
  }});
}});

// Active TOC tracking
const links = document.querySelectorAll('.toc-link');
const obs = new IntersectionObserver(entries => {{
  entries.forEach(en => {{
    if (en.isIntersecting) {{
      links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + en.target.id));
    }}
  }});
}}, {{ rootMargin: '-15% 0px -70% 0px' }});
document.querySelectorAll('h2[id], section.lab-card[id]').forEach(el => obs.observe(el));

// --- LAB 1 ---
function sigmoid(x) {{ return 1 / (1 + Math.exp(-x)); }}
function lab1Preset(dp, ds, ulo, uhi) {{
  document.getElementById('l1_dp').value = dp;
  document.getElementById('l1_ds').value = ds;
  document.getElementById('l1_ulo').value = ulo;
  document.getElementById('l1_uhi').value = uhi;
  updateLab1();
}}
function updateLab1() {{
  const dp = parseFloat(document.getElementById('l1_dp').value);
  const ds = parseFloat(document.getElementById('l1_ds').value);
  let ulo = parseFloat(document.getElementById('l1_ulo').value);
  let uhi = parseFloat(document.getElementById('l1_uhi').value);
  if (uhi < ulo + 0.05) {{ uhi = Math.min(0.95, ulo + 0.05); document.getElementById('l1_uhi').value = uhi.toFixed(2); }}
  document.getElementById('l1_dp_val').textContent = dp.toFixed(2);
  document.getElementById('l1_ds_val').textContent = ds.toFixed(2);
  document.getElementById('l1_ulo_val').textContent = ulo.toFixed(2);
  document.getElementById('l1_uhi_val').textContent = uhi.toFixed(2);

  const s_rel = (dp - ds) / (dp + ds + 1e-8);
  const u_star = sigmoid(s_rel / 0.08);
  const u_eff = Math.max(0, Math.min(1, (u_star - ulo) / Math.max(1e-4, uhi - ulo)));
  let verdict = 'Chuyển tiếp mượt (trộn vừa)';
  let vcol = '#ea580c';
  if (u_eff === 0) {{ verdict = 'ĐÓNG CỬA: Bảo vệ nhánh P 100%!'; vcol = '#16a34a'; }}
  else if (u_eff >= 0.999) {{ verdict = 'MỞ HẾT CỠ: Gọi Teacher S giải cứu!'; vcol = '#7c3aed'; }}

  document.getElementById('l1_readout').innerHTML =
    `s_rel = <b>${{s_rel.toFixed(3)}}</b> | u* = <b>${{u_star.toFixed(3)}}</b> | u_eff = <b style="color:${{vcol}}">${{u_eff.toFixed(3)}}</b><br>` +
    `<span style="color:${{vcol}};font-weight:700">${{verdict}}</span>`;

  // Plot left (s_rel -> u*) & right (u -> u_eff)
  let h = '';
  // Left chart: x in [45..275] for s_rel in [-0.6, +0.6], y in [205..45] for u* in [0, 1]
  h += `<text x="160" y="24" font-size="13" font-weight="700" fill="#0f172a" text-anchor="middle">1. Phản thực tế s_rel → u*</text>`;
  h += `<line x1="45" y1="205" x2="280" y2="205" stroke="#64748b" stroke-width="1.5"/>`;
  h += `<line x1="160" y1="210" x2="160" y2="42" stroke="#cbd5e1" stroke-dasharray="3,3"/>`;
  let pts1 = [];
  for (let k = -60; k <= 60; k += 2) {{
    const sr = k / 100;
    const x = 160 + (sr / 0.6) * 115;
    const y = 205 - sigmoid(sr / 0.08) * 160;
    pts1.push(`${{x.toFixed(1)}},${{y.toFixed(1)}}`);
  }}
  h += `<polyline points="${{pts1.join(' ')}}" fill="none" stroke="#2563eb" stroke-width="2.5"/>`;
  const cx1 = 160 + Math.max(-0.6, Math.min(0.6, s_rel)) / 0.6 * 115;
  const cy1 = 205 - u_star * 160;
  h += `<circle cx="${{cx1.toFixed(1)}}" cy="${{cy1.toFixed(1)}}" r="6.5" fill="#ea580c" stroke="#fff" stroke-width="2"/>`;
  h += `<text x="160" y="226" font-size="11" fill="#475569" text-anchor="middle">s_rel = 0 (P hòa S)</text>`;

  // Right chart: x in [335..575] for u in [0, 1], y in [205..45] for u_eff in [0, 1]
  h += `<text x="455" y="24" font-size="13" font-weight="700" fill="#0f172a" text-anchor="middle">2. Vùng chết [${{ulo.toFixed(2)}}, ${{uhi.toFixed(2)}}] → u_eff</text>`;
  h += `<rect x="335" y="45" width="${{(ulo*240).toFixed(1)}}" height="160" fill="#dcfce7" opacity="0.65"/>`;
  h += `<line x1="335" y1="205" x2="580" y2="205" stroke="#64748b" stroke-width="1.5"/>`;
  h += `<line x1="335" y1="205" x2="335" y2="42" stroke="#64748b" stroke-width="1.5"/>`;
  const rx0 = 335, rx_lo = 335 + ulo * 240, rx_hi = 335 + uhi * 240, rx1 = 575;
  h += `<polyline points="${{rx0}},205 ${{rx_lo.toFixed(1)}},205 ${{rx_hi.toFixed(1)}},45 ${{rx1}},45" fill="none" stroke="#7c3aed" stroke-width="2.8"/>`;
  const cx2 = 335 + u_star * 240;
  const cy2 = 205 - u_eff * 160;
  h += `<line x1="${{cx2.toFixed(1)}}" y1="205" x2="${{cx2.toFixed(1)}}" y2="${{cy2.toFixed(1)}}" stroke="#ea580c" stroke-dasharray="3,3"/>`;
  h += `<circle cx="${{cx2.toFixed(1)}}" cy="${{cy2.toFixed(1)}}" r="6.5" fill="${{vcol}}" stroke="#fff" stroke-width="2"/>`;
  h += `<text x="455" y="226" font-size="11" fill="#475569" text-anchor="middle">u_loc = ${{u_star.toFixed(2)}} → u_eff = ${{u_eff.toFixed(2)}}</text>`;
  document.getElementById('lab1_svg').innerHTML = h;
}}

// --- LAB 2 ---
function lab2Preset(uloc, dphi, gms, gam, eta) {{
  document.getElementById('l2_uloc').value = uloc;
  document.getElementById('l2_dphi').value = dphi;
  document.getElementById('l2_gms').value = gms;
  document.getElementById('l2_gam').value = gam;
  document.getElementById('l2_eta').value = eta;
  updateLab2();
}}
function updateLab2() {{
  const uloc = parseFloat(document.getElementById('l2_uloc').value);
  const dphi = parseFloat(document.getElementById('l2_dphi').value);
  const gms = parseFloat(document.getElementById('l2_gms').value);
  const gam = parseFloat(document.getElementById('l2_gam').value);
  const eta = parseFloat(document.getElementById('l2_eta').value);

  document.getElementById('l2_uloc_val').textContent = uloc.toFixed(2);
  document.getElementById('l2_dphi_val').textContent = dphi.toFixed(0) + '°';
  document.getElementById('l2_gms_val').textContent = gms.toFixed(2);
  document.getElementById('l2_gam_val').textContent = gam.toFixed(2);
  document.getElementById('l2_eta_val').textContent = eta.toFixed(2);

  const u_eff = Math.max(0, Math.min(1, (uloc - 0.25) / 0.32));
  const gm_eff = gms + u_eff * gam * (1 - gms);
  const rg = 1 - u_eff;
  const w_comp = Math.max(0, 1 - eta * u_eff);

  const rad = 78;
  const aP = 20 * Math.PI / 180;
  const aS = (20 + dphi) * Math.PI / 180;
  // Compare equal-weight mixing at g = gm_eff
  const px = Math.cos(aP), py = Math.sin(aP);
  const sx = Math.cos(aS), sy = Math.sin(aS);
  // Naive CTF complex addition
  const ctf_x = (1 - gm_eff) * px + gm_eff * sx;
  const ctf_y = (1 - gm_eff) * py + gm_eff * sy;
  const mag_ctf = Math.hypot(ctf_x, ctf_y);
  // Decoupled unit phase
  const ux = (1 - u_eff) * px + u_eff * sx;
  const uy = (1 - u_eff) * py + u_eff * sy;
  const unorm = Math.hypot(ux, uy) + 1e-6;
  const uhat_x = ux / unorm, uhat_y = uy / unorm;

  document.getElementById('l2_readout').innerHTML =
    `u_eff = <b>${{u_eff.toFixed(3)}}</b> · gm_eff = <b>${{gm_eff.toFixed(3)}}</b> · r_g = <b>${{rg.toFixed(3)}}</b><br>` +
    `Biên độ CTF (bị lõm): <b style="color:#dc2626">${{(mag_ctf*100).toFixed(1)}}%</b> vs V5 tách pha: <b style="color:#16a34a">100.0%</b><br>` +
    `Trọng số phạt pha w(t,f) = <b style="color:#7c3aed">${{w_comp.toFixed(2)}}</b> (giảm ${{(100*(1-w_comp)).toFixed(0)}}% phạt)`;

  let h = '';
  const drawCircle = (cx, cy, title, rx, ry, col, sub) => {{
    let s = `<text x="${{cx}}" y="24" font-size="13" font-weight="700" fill="#0f172a" text-anchor="middle">${{title}}</text>`;
    s += `<circle cx="${{cx}}" cy="${{cy}}" r="${{rad}}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="4,3"/>`;
    s += `<line x1="${{cx}}" y1="${{cy}}" x2="${{(cx + px*rad).toFixed(1)}}" y2="${{(cy - py*rad).toFixed(1)}}" stroke="#2563eb" stroke-width="2.5"/>`;
    s += `<line x1="${{cx}}" y1="${{cy}}" x2="${{(cx + sx*rad).toFixed(1)}}" y2="${{(cy - sy*rad).toFixed(1)}}" stroke="#ea580c" stroke-width="2.5"/>`;
    s += `<line x1="${{cx}}" y1="${{cy}}" x2="${{(cx + rx*rad).toFixed(1)}}" y2="${{(cy - ry*rad).toFixed(1)}}" stroke="${{col}}" stroke-width="3.4"/>`;
    s += `<circle cx="${{(cx + rx*rad).toFixed(1)}}" cy="${{(cy - ry*rad).toFixed(1)}}" r="5" fill="${{col}}"/>`;
    s += `<text x="${{cx + px*rad + 6}}" y="${{cy - py*rad}}" font-size="11" font-weight="700" fill="#2563eb">P</text>`;
    s += `<text x="${{cx + sx*rad - 6}}" y="${{cy - sy*rad - 6}}" font-size="11" font-weight="700" fill="#ea580c" text-anchor="end">S</text>`;
    s += `<text x="${{cx}}" y="255" font-size="11.5" font-weight="700" fill="${{col}}" text-anchor="middle">${{sub}}</text>`;
    return s;
  }};
  h += drawCircle(155, 138, 'V5-Base-CTF: Cộng phức thẳng', ctf_x, ctf_y, '#dc2626', `Độ dài còn ${{(mag_ctf*100).toFixed(1)}}% (lõm biên độ!)`);
  h += drawCircle(465, 138, 'V5-BlindRoute-v3: Tách Pha & Biên độ', uhat_x, uhat_y, '#16a34a', `Pha xoay mượt mà giữ đủ 100% biên độ!`);
  document.getElementById('lab2_svg').innerHTML = h;
}}

updateLab1();
updateLab2();
</script>
</body>
</html>
"""
    HTML_PATH.write_text(page, encoding="utf-8")
    print(f"Built {HTML_PATH} ({HTML_PATH.stat().st_size} bytes)", flush=True)


if __name__ == "__main__":
    build_html()

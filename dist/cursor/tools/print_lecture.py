#!/usr/bin/env python3
"""print_lecture.py — Convert StudyStack Lecture v4 HTML into a print-ready A4 PDF.

Leaves the source HTML untouched. Injects print-expansion CSS + DOM script into a
temporary HTML copy and drives headless Chrome so every interactive widget expands
cleanly on paper:
  - .stepper (figure.stage + .stepnav + [data-panel]) -> side-by-side step-by-step rows
  - .predict-gate -> static numbered choices (zero spoilers)
  - .lab.has-print-pair -> static dual-state valid/broken .lab-print-pair figures
  - <details class="ans"> -> relocated to a dedicated final Answer Key page
  - Light theme forced; theme toggle, step pager, sliders, and animations stripped

Pure Python standard library (requires Google Chrome/Chromium; optional pdftoppm for --png).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
)

PRINT_CSS = r"""
<style id="studystack-print-css">
  @page { size: A4; margin: 12mm 13mm; }
  :root, :root[data-theme="light"] {
    --paper:#FFFFFF; --paper-2:#F5F5F4; --card:#FFFFFF; --ink:#111827; --ink-2:#374151;
    --muted:#4B5563; --line:#CBD5E1; --grid:transparent; --shadow:none; --soft-shadow:none;
    --hard-shadow:transparent;
  }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact;
      animation: none !important; transition: none !important; }
  html, body { background: #FFFFFF !important; background-image: none !important; }
  body { padding: 0; margin: 0; font-size: 10pt; line-height: 1.55; color: var(--ink); }
  main { inline-size: auto; max-inline-size: none; padding: 0; }
  .theme-switch, .step-pager, nav.lesson-map, header.hero::before,
  .stepnav, .steppanels, .predict-skip, .predict-fb, .lab-controls { display: none !important; }
  .topbar { padding-block: 0 4pt; }
  header.hero { grid-template-columns: 1.15fr 0.85fr; gap: 14pt; padding-block: 4pt 10pt; }
  header.hero h1 { font-size: 17pt; margin-block: 5pt; }
  .lede { font-size: 9.5pt; }
  .hero-card { rotate: 0deg; box-shadow: none; padding: 8pt 10pt; border-radius: 8pt; border-width: 1pt; }
  .calc-row { padding-block-end: 4pt; }
  .calc-row span { font-size: 9.5pt; }
  section { margin-block: 14pt; }
  .section-head { grid-template-columns: 38pt 1fr; gap: 8pt; margin-block-end: 8pt; break-inside: avoid; break-after: avoid; }
  .section-no { font-size: 19pt; padding-block-start: 2pt; border-block-start-width: 2.5pt; }
  .section-head h2 { font-size: 13.5pt; margin-block-end: 2pt; }
  .section-intro { font-size: 9.2pt; }
  .problem, .concept, .insight, .compare > div, .lab, .faded-card, .q-card, .visual-strip, .end-card, .print-step-row {
    box-shadow: none !important; break-inside: avoid;
  }
  .problem { padding: 7pt 10pt; margin-block: 6pt 10pt; font-size: 9.5pt; }
  .concept { background: #FFFFFF !important; color: var(--ink) !important; border: 1pt solid #174EA6; border-inline-start: 3.5pt solid #174EA6; padding: 8pt 11pt; }
  .concept .overline { color: #174EA6 !important; }
  .concept blockquote, .concept p, .concept b, .concept strong { color: var(--ink) !important; font-size: 10pt; }
  .end-card { background: #FFFFFF !important; color: var(--ink) !important; border: 1pt solid #B92D28; border-inline-start: 3.5pt solid #B92D28; padding: 9pt 11pt; }
  .end-card h2 { color: #B92D28 !important; font-size: 12pt; }
  .end-card .chant, .end-card .after { color: var(--ink) !important; font-size: 9.8pt; }
  .print-steps { display: grid; gap: 8pt; margin-block: 6pt; }
  .print-step-row {
    display: grid; grid-template-columns: 46% 1fr; gap: 10pt; align-items: start;
    border: 0.75pt solid var(--line); border-radius: 6pt; padding: 7pt 9pt; background: #FFFFFF;
  }
  .print-step-row.text-only { grid-template-columns: 1fr; }
  .print-step-fig svg { max-inline-size: 100%; block-size: auto; display: block; }
  .print-step-badge {
    display: inline-block; font-size: 8.2pt; font-weight: 800; color: #B92D28;
    letter-spacing: 0.04em; margin-block-end: 3pt;
  }
  .print-step-body h3 { font-size: 10pt; margin: 0 0 3pt; font-family: var(--font-sans); }
  .print-step-body p { font-size: 9.2pt; margin: 3pt 0; }
  .predict-print { margin: 4pt 0 2pt; font-size: 9.2pt; display: grid; gap: 2pt; }
  .visual-strip { padding: 6pt 8pt; margin-block: 5pt; }
  .vstrip-rows { min-inline-size: 0; }
  .vstrip-row { grid-template-columns: 1fr; gap: 2pt; }
  .vstrip-label { font-size: 8.2pt; }
  .vstrip-seg { font-size: 7.4pt; padding: 1.5pt 2pt; }
  .lab.has-print-pair .lab-live, .lab.has-print-pair .lab-readout, .lab.has-print-pair .lab-badge { display: none !important; }
  .lab.has-print-pair .lab-print-pair { display: grid !important; grid-template-columns: 1fr 1fr; gap: 8pt; margin-block-start: 6pt; }
  .lab-print-card { padding: 6pt; border: 0.6pt solid var(--line); border-radius: 5pt; break-inside: avoid; }
  .lab-print-card svg { max-inline-size: 100%; block-size: auto; display: block; }
  .lab-print-card figcaption { font-size: 8.5pt; color: var(--muted); margin-block-start: 3pt; }
  .dot-pad { min-block-size: 26mm; }
  .print-answer-sheet { page-break-before: always; break-before: page; margin-block-start: 0; }
  .print-answer-sheet h2 { font-size: 14pt; color: #174EA6; border-block-end: 1.2pt solid #174EA6; padding-block-end: 4pt; margin-block-end: 10pt; }
  .print-ans-item { border: 0.6pt solid var(--line); border-radius: 6pt; padding: 7pt 10pt; margin-block-end: 8pt; break-inside: avoid; }
  .print-ans-item h3 { font-size: 10pt; color: #174EA6; margin: 0 0 4pt; font-family: var(--font-sans); }
  .print-ans-item p { font-size: 9.3pt; margin: 3pt 0; }
</style>
"""

PRINT_JS = r"""
<script id="studystack-print-js">
(() => {
  const root = document.documentElement;
  root.dataset.theme = 'light';
  const isZh = (root.lang || '').toLowerCase().startsWith('zh');
  const main = document.querySelector('main') || document.body;

  const hasStep = (csv, step) =>
    String(csv || '').split(',').map((s) => s.trim()).includes(String(step));

  // 1. Expand each .stepper into static side-by-side step rows
  document.querySelectorAll('.stepper').forEach((box) => {
    const stage = box.querySelector('figure.stage');
    const srcSvg = stage ? stage.querySelector('svg') : null;
    const buttons = Array.from(box.querySelectorAll('.stepnav [data-step]'));
    const panels = new Map(
      Array.from(box.querySelectorAll('[data-panel]')).map((p) => [String(p.dataset.panel), p])
    );
    if (!buttons.length) return;

    const list = document.createElement('div');
    list.className = 'print-steps';

    buttons.forEach((btn) => {
      const step = String(btn.dataset.step);
      const panel = panels.get(step);
      if (!panel) return;

      const row = document.createElement('div');
      row.className = srcSvg ? 'print-step-row' : 'print-step-row text-only';

      if (srcSvg) {
        const figWrap = document.createElement('div');
        figWrap.className = 'print-step-fig';
        const svgClone = srcSvg.cloneNode(true);
        svgClone.removeAttribute('id');
        svgClone.querySelectorAll('[data-steps]').forEach((el) => {
          el.classList.toggle('show', hasStep(el.dataset.steps, step));
        });
        svgClone.querySelectorAll('[data-dim]').forEach((el) => {
          el.classList.toggle('dim', hasStep(el.dataset.dim, step));
        });
        figWrap.appendChild(svgClone);
        row.appendChild(figWrap);
      }

      const bodyWrap = document.createElement('div');
      bodyWrap.className = 'print-step-body';
      const badge = document.createElement('div');
      badge.className = 'print-step-badge';
      badge.textContent = btn.textContent.trim();
      bodyWrap.appendChild(badge);

      const panelClone = panel.cloneNode(true);
      panelClone.hidden = false;
      const gate = panelClone.querySelector('.predict-gate');
      if (gate) {
        const opts = Array.from(gate.querySelectorAll('.predict-opt'));
        const staticList = document.createElement('div');
        staticList.className = 'predict-print';
        opts.forEach((o, i) => {
          const item = document.createElement('div');
          item.textContent = `(${String.fromCharCode(65 + i)}) ${o.textContent.trim()}`;
          staticList.appendChild(item);
        });
        gate.replaceWith(staticList);
      }
      while (panelClone.firstChild) bodyWrap.appendChild(panelClone.firstChild);
      row.appendChild(bodyWrap);
      list.appendChild(row);
    });

    if (stage) stage.style.display = 'none';
    const legend = box.querySelector('.legend');
    if (legend) legend.after(list);
    else box.appendChild(list);
  });

  // 2. Relocate answer <details> blocks to a dedicated final Answer Key page
  const ansMatches = Array.from(document.querySelectorAll('details')).filter((d) => {
    if (d.classList.contains('ans')) return true;
    const sum = (d.querySelector('summary')?.textContent || '').toLowerCase();
    return /answer|check|答案|核对|自测/.test(sum);
  });

  if (ansMatches.length) {
    const sheet = document.createElement('section');
    sheet.className = 'print-answer-sheet';
    const heading = document.createElement('h2');
    heading.textContent = isZh ? '参考答案（先独立作答再核对）' : 'Answer Key (Attempt Independently First)';
    sheet.appendChild(heading);

    ansMatches.forEach((d, i) => {
      const sumText = (d.querySelector('summary')?.textContent || `Item ${i + 1}`).trim();
      const body = d.querySelector('.body') || d;
      const card = document.createElement('div');
      card.className = 'print-ans-item';
      const h3 = document.createElement('h3');
      h3.textContent = sumText;
      card.appendChild(h3);
      Array.from(body.children).forEach((child) => {
        if (child.tagName.toLowerCase() !== 'summary') {
          card.appendChild(child.cloneNode(true));
        }
      });
      sheet.appendChild(card);
      d.remove();
    });

    const footer = main.querySelector('footer');
    if (footer) main.insertBefore(sheet, footer);
    else main.appendChild(sheet);
  }
})();
</script>
"""


def find_chrome(explicit: str | None = None) -> str:
    if explicit:
        return explicit
    env_bin = os.environ.get("STUDYSTACK_CHROME")
    if env_bin:
        return env_bin
    for cand in CHROME_CANDIDATES:
        if cand.startswith("/") and Path(cand).exists():
            return cand
        resolved = shutil.which(cand)
        if resolved:
            return resolved
    raise FileNotFoundError(
        "Chrome/Chromium executable not found. Fix: install Google Chrome or set STUDYSTACK_CHROME=/path/to/chrome."
    )


def inject_print_harness(html_text: str) -> str:
    if "</body>" in html_text:
        return html_text.replace("</body>", f"{PRINT_CSS}\n{PRINT_JS}\n</body>", 1)
    return html_text + "\n" + PRINT_CSS + "\n" + PRINT_JS


def render_pdf(src_html: Path, out_pdf: Path, chrome_bin: str | None = None, keep_print_html: bool = False, png_dir: Path | None = None) -> Path:
    chrome = find_chrome(chrome_bin)
    raw = src_html.read_text(encoding="utf-8")
    expanded = inject_print_harness(raw)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    tmp_profile = Path(tempfile.mkdtemp(prefix="studystack-chrome-"))
    print_html_path = out_pdf.with_name(f"{out_pdf.stem}-print.html") if keep_print_html else (tmp_profile / "print.html")
    try:
        print_html_path.write_text(expanded, encoding="utf-8")
        cmd = [
            chrome,
            "--headless=new",
            f"--user-data-dir={tmp_profile / 'profile'}",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf.resolve()}",
            print_html_path.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not out_pdf.exists():
            raise RuntimeError(f"Chrome print-to-pdf failed (rc={res.returncode}): {res.stderr[:400]}")

        if png_dir is not None:
            pdftoppm = shutil.which("pdftoppm")
            if not pdftoppm:
                raise FileNotFoundError("pdftoppm not found. Fix: install poppler (`brew install poppler`).")
            png_dir.mkdir(parents=True, exist_ok=True)
            prefix = png_dir / out_pdf.stem
            subprocess.run([pdftoppm, "-png", "-r", "120", str(out_pdf), str(prefix)], check=True)
        return out_pdf
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Convert StudyStack Lecture v4 HTML into a clean A4 PDF.")
    ap.add_argument("inputs", nargs="+", help="One or more Lecture v4 HTML files.")
    ap.add_argument("--pdf", default=None, help="Explicit output PDF path (single input only).")
    ap.add_argument("--png", default=None, help="Optional directory to render preview PNGs via pdftoppm.")
    ap.add_argument("--keep-print-html", action="store_true", help="Keep intermediate *-print.html beside the PDF.")
    ap.add_argument("--chrome", default=None, help="Explicit Chrome/Chromium binary path.")
    args = ap.parse_args(argv)

    if args.pdf and len(args.inputs) > 1:
        print("Error: --pdf can only be used with a single input file.", file=sys.stderr)
        return 1

    for raw_in in args.inputs:
        src = Path(raw_in).resolve()
        if not src.exists():
            print(f"Error: file not found: {src}", file=sys.stderr)
            return 1
        out_pdf = Path(args.pdf).resolve() if args.pdf else src.with_suffix(".pdf")
        png_dir = Path(args.png).resolve() if args.png else None
        try:
            render_pdf(src, out_pdf, chrome_bin=args.chrome, keep_print_html=args.keep_print_html, png_dir=png_dir)
        except Exception as exc:
            print(f"BAD {src}: {exc}", file=sys.stderr)
            return 1
        print(f"OK  printed {out_pdf} ({out_pdf.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

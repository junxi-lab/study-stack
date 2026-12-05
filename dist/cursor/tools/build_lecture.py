#!/usr/bin/env python3
"""build_lecture.py — Assemble & deterministically lint StudyStack Lecture v4 HTML files.

1. Inlines templates/lecture-v4/lecture.css (%%LECTURE_CSS%%) and lecture.js (%%LECTURE_JS%%)
   into a zero-dependency offline single-file HTML artifact.
2. Enforces non-negotiable pedagogical & visual invariants (Trust Pyramid):
   - No unresolved %%LECTURE_CSS%% or %%LECTURE_JS%% tokens
   - Zero placeholder or pre-filled value hints on student <input>/<textarea> inside practice areas
   - Zero .predict-gate or .predict-opt leaked inside independent practice (.quiz / .q-card / .faded-card)
   - Every .boundary-lab.has-print-pair must contain .lab-print-pair with >=2 .lab-print-card fallbacks
   - Zero raw transform= attributes inside <svg> elements (coordinates must be computed directly)
   - Every <details class="ans"> must have a non-empty <summary>

Pure Python standard library. Exit code 0 = clean; 1 = blocking lint errors with Fix hints.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSS = REPO_ROOT / "templates" / "lecture-v4" / "lecture.css"
DEFAULT_JS = REPO_ROOT / "templates" / "lecture-v4" / "lecture.js"


class LectureLinter(HTMLParser):
    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.stack: list[tuple[str, set[str]]] = []
        self.in_svg = 0
        self.boundary_labs: list[dict] = []
        self.details_stack: list[dict] = []
        self.capturing_summary = False

    def _in_practice(self) -> bool:
        for _, cls in self.stack:
            if cls & {"quiz", "q-card", "faded-card"}:
                return True
        return False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())
        in_practice = self._in_practice()

        if tag == "svg":
            self.in_svg += 1

        if self.in_svg > 0 and "transform" in attr_map:
            self.errors.append(
                f"SVG <{tag}> uses transform={attr_map['transform']!r}. "
                "Fix: compute exact coordinates programmatically instead of hand-tweaked SVG transform=."
            )

        if in_practice and (classes & {"predict-gate", "predict-opt", "predict-options"}):
            self.errors.append(
                f"Prediction control <{tag} class='{attr_map.get('class', '')}'> found inside independent practice. "
                "Fix: keep .predict-gate strictly in Section 01 teaching; practice must be unhinted."
            )

        if in_practice and tag in {"input", "textarea"}:
            if attr_map.get("placeholder", "").strip():
                self.errors.append(
                    f"Practice <{tag}> has placeholder={attr_map['placeholder']!r}. "
                    "Fix: remove placeholder so student answer boxes stay completely blank."
                )
            if tag == "input" and attr_map.get("type", "text").lower() in {"text", "number", "search", ""} and attr_map.get("value", "").strip():
                self.errors.append(
                    f"Practice <input> has pre-filled value={attr_map['value']!r}. "
                    "Fix: leave student input value empty."
                )

        if {"boundary-lab", "has-print-pair"}.issubset(classes):
            self.boundary_labs.append({"depth": len(self.stack) + 1, "has_pair": False, "cards": 0})

        if self.boundary_labs:
            if "lab-print-pair" in classes:
                self.boundary_labs[-1]["has_pair"] = True
            if "lab-print-card" in classes:
                self.boundary_labs[-1]["cards"] += 1

        if tag == "details" and "ans" in classes:
            self.details_stack.append({"depth": len(self.stack) + 1, "summary_text": ""})

        if tag == "summary" and self.details_stack:
            self.capturing_summary = True

        if tag not in self.VOID_TAGS:
            self.stack.append((tag, classes))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag == "svg" and self.in_svg > 0:
            self.in_svg -= 1

    def handle_data(self, data: str) -> None:
        if self.capturing_summary and self.details_stack:
            self.details_stack[-1]["summary_text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "summary":
            self.capturing_summary = False
        if tag == "svg" and self.in_svg > 0:
            self.in_svg -= 1
        while self.stack:
            popped_tag, _ = self.stack.pop()
            cur_depth = len(self.stack) + 1
            if self.boundary_labs and self.boundary_labs[-1]["depth"] == cur_depth:
                lab = self.boundary_labs.pop()
                if not lab["has_pair"] or lab["cards"] < 2:
                    self.errors.append(
                        ".boundary-lab.has-print-pair is missing dual-state .lab-print-pair (>=2 .lab-print-card figures). "
                        "Fix: add static valid/broken figures inside .lab-print-pair for print fallback."
                    )
            if self.details_stack and self.details_stack[-1]["depth"] == cur_depth:
                det = self.details_stack.pop()
                if not det["summary_text"].strip():
                    self.errors.append(
                        "<details class='ans'> has an empty or missing <summary>. "
                        "Fix: add a summary naming the exact question (e.g. 'Check Transfer 1 Answer')."
                    )
            if popped_tag == tag:
                break


def lint_html(html_text: str) -> list[str]:
    errors: list[str] = []
    if "%%LECTURE_CSS%%" in html_text:
        errors.append("Unresolved %%LECTURE_CSS%% token. Fix: assemble via build_lecture.py before delivery.")
    if "%%LECTURE_JS%%" in html_text:
        errors.append("Unresolved %%LECTURE_JS%% token. Fix: assemble via build_lecture.py before delivery.")
    parser = LectureLinter()
    parser.feed(html_text)
    parser.close()
    errors.extend(parser.errors)
    return errors


def assemble_html(src_text: str, css_path: Path = DEFAULT_CSS, js_path: Path = DEFAULT_JS) -> str:
    out = src_text
    if "%%LECTURE_CSS%%" in out:
        out = out.replace("%%LECTURE_CSS%%", css_path.read_text(encoding="utf-8").strip())
    if "%%LECTURE_JS%%" in out:
        out = out.replace("%%LECTURE_JS%%", js_path.read_text(encoding="utf-8").strip())
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble and lint StudyStack Lecture v4 standalone HTML files.")
    ap.add_argument("source", help="Input HTML or .src.html file.")
    ap.add_argument("-o", "--out", default=None, help="Output standalone HTML path (required unless --check).")
    ap.add_argument("--check", action="store_true", help="Lint an existing HTML file without writing output.")
    ap.add_argument("--css", default=str(DEFAULT_CSS), help="Override lecture.css path.")
    ap.add_argument("--js", default=str(DEFAULT_JS), help="Override lecture.js path.")
    args = ap.parse_args(argv)

    src_path = Path(args.source)
    if not src_path.exists():
        print(f"Error: input file not found: {src_path}", file=sys.stderr)
        return 1

    raw = src_path.read_text(encoding="utf-8")
    if args.check:
        errors = lint_html(raw)
        if errors:
            print(f"BAD {src_path}")
            for err in errors:
                print(f"   - {err}")
            return 1
        print(f"OK  {src_path} (0 lint errors)")
        return 0

    assembled = assemble_html(raw, Path(args.css), Path(args.js))
    errors = lint_html(assembled)
    if errors:
        print(f"BAD {src_path} (build blocked by pedagogical/visual lint errors)")
        for err in errors:
            print(f"   - {err}")
        return 1

    out_path = Path(args.out) if args.out else src_path.with_name(src_path.name.replace(".src.html", ".html"))
    if out_path.resolve() == src_path.resolve() and not args.out:
        print("Error: pass -o <output.html> when input does not end with .src.html.", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(assembled, encoding="utf-8")
    print(f"OK  built {out_path} ({len(assembled):,} bytes, 0 lint errors)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

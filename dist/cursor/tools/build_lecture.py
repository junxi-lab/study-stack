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
   - Only faded steps may include answer keys, with a non-empty <summary> for details.ans

Pure Python standard library. Exit code 0 = clean; 1 = blocking lint errors with Fix hints.
"""
from __future__ import annotations

import argparse
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _paths import resolve_templates_dir  # noqa: E402

TEMPLATES_DIR = resolve_templates_dir(__file__)
DEFAULT_CSS = TEMPLATES_DIR / "lecture-v4" / "lecture.css"
DEFAULT_JS = TEMPLATES_DIR / "lecture-v4" / "lecture.js"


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
        self.summary_parts: list[str] = []
        self.capturing_summary = False
        self.meta: dict[str, str] = {}

    def _in_practice(self) -> bool:
        for _, cls in self.stack:
            if cls & {"quiz", "q-card", "faded-card"}:
                return True
        return False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())
        in_practice = self._in_practice()

        if tag == "meta":
            meta_name = attr_map.get("name", "").strip().lower()
            if meta_name in {"lesson-date", "source-problem"}:
                self.meta[meta_name] = attr_map.get("content", "").strip()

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

        in_question = "q-card" in classes or any("q-card" in cls for _, cls in self.stack)
        in_faded = any("faded-card" in cls for _, cls in self.stack)
        if in_question or not in_faded:
            if (classes & {"ans", "answer", "answer-key", "solution"}
                    or "data-answer" in attr_map or "data-solution" in attr_map
                    or ((tag == "details" or "final" in classes) and (in_practice or in_question))):
                self.errors.append(
                    f"Unexpected answer key in <{tag}>. Fix: keep transfer solutions outside "
                    "the student HTML. Only .faded-card may include feedback for its own step."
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

        if tag == "summary":
            self.summary_parts.clear()
            self.capturing_summary = True

        if tag not in self.VOID_TAGS:
            self.stack.append((tag, classes))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag == "svg" and self.in_svg > 0:
            self.in_svg -= 1

    def handle_data(self, data: str) -> None:
        if data.strip() and self._in_practice() and any(tag == "textarea" for tag, _ in self.stack):
            self.errors.append("Practice textarea has pre-filled text. Fix: leave it blank.")
        if self.capturing_summary:
            self.summary_parts.append(data)
        if self.capturing_summary and self.details_stack:
            self.details_stack[-1]["summary_text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "summary":
            if not any("faded-card" in cls for _, cls in self.stack) and re.search(
                r"answer|solution|\bcheck\b|答案|解析|核对|解答|自测", "".join(self.summary_parts), re.I
            ):
                self.errors.append("Unexpected answer key in summary. Fix: use a separate teacher key.")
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
                        "Fix: add a summary naming the exact question (e.g. 'Check Faded Step Answer')."
                    )
            if popped_tag == tag:
                break


ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_iso_date(val: str) -> date | None:
    if not ISO_DATE_RE.match(val):
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


def inspect_html(html_text: str, *, expected_source_date: str | None = None) -> tuple[list[str], dict[str, str]]:
    errors: list[str] = []
    if "%%LECTURE_CSS%%" in html_text:
        errors.append("Unresolved %%LECTURE_CSS%% token. Fix: assemble via build_lecture.py before delivery.")
    if "%%LECTURE_JS%%" in html_text:
        errors.append("Unresolved %%LECTURE_JS%% token. Fix: assemble via build_lecture.py before delivery.")
    parser = LectureLinter()
    parser.feed(html_text)
    parser.close()
    errors.extend(parser.errors)

    meta = parser.meta
    lesson_date_raw = meta.get("lesson-date")
    source_problem_raw = meta.get("source-problem")

    parsed_lesson_date: date | None = None
    if lesson_date_raw is not None:
        parsed_lesson_date = parse_iso_date(lesson_date_raw)
        if parsed_lesson_date is None:
            errors.append(
                f"Invalid <meta name='lesson-date' content={lesson_date_raw!r}>. "
                "Fix: set an actual ISO date YYYY-MM-DD (do not leave template placeholder)."
            )

    if source_problem_raw is not None:
        if not source_problem_raw or (source_problem_raw.startswith("[") and source_problem_raw.endswith("]")):
            errors.append(
                f"Unfilled <meta name='source-problem' content={source_problem_raw!r}>. "
                "Fix: name the exact source problem/diagram anchored by this lesson."
            )

    if expected_source_date is not None:
        parsed_expected = parse_iso_date(expected_source_date)
        if parsed_expected is None:
            errors.append(
                f"Invalid --source-date {expected_source_date!r}. Fix: pass YYYY-MM-DD."
            )
        else:
            if lesson_date_raw is None:
                errors.append(
                    "Missing <meta name='lesson-date' content='YYYY-MM-DD'> while --source-date was provided. "
                    "Fix: add lesson-date and source-problem metadata in <head>."
                )
            elif parsed_lesson_date is not None and parsed_lesson_date < parsed_expected:
                errors.append(
                    f"STALE_LESSON_LINK: lesson-date ({lesson_date_raw}) is older than --source-date ({expected_source_date}). "
                    "Fix: author a fresh single-point lesson anchored on the current missed problem instead of substituting an older example."
                )
            if not source_problem_raw:
                errors.append(
                    "Missing <meta name='source-problem' content='...'> while --source-date was provided. "
                    "Fix: declare the exact current source problem/diagram anchored by this lesson."
                )

    return errors, meta


def lint_html(html_text: str, *, expected_source_date: str | None = None) -> list[str]:
    errors, _ = inspect_html(html_text, expected_source_date=expected_source_date)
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
    ap.add_argument("--source-date", default=None, help="Optional YYYY-MM-DD submission date; blocks lessons older than this date.")
    ap.add_argument("--css", default=str(DEFAULT_CSS), help="Override lecture.css path.")
    ap.add_argument("--js", default=str(DEFAULT_JS), help="Override lecture.js path.")
    args = ap.parse_args(argv)

    src_path = Path(args.source)
    if not src_path.exists():
        print(f"Error: input file not found: {src_path}", file=sys.stderr)
        return 1

    raw = src_path.read_text(encoding="utf-8")
    if args.check:
        errors, meta = inspect_html(raw, expected_source_date=args.source_date)
        if errors:
            print(f"BAD {src_path}")
            for err in errors:
                print(f"   - {err}")
            return 1
        meta_note = ""
        if meta:
            parts = [f"{k}={v}" for k, v in meta.items()]
            meta_note = f" | meta: {', '.join(parts)}"
        print(f"OK  {src_path} (0 lint errors{meta_note})")
        return 0

    assembled = assemble_html(raw, Path(args.css), Path(args.js))
    errors, _ = inspect_html(assembled, expected_source_date=args.source_date)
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

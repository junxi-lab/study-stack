#!/usr/bin/env python3
"""read_vault.py — Context-safe read-only locator for StudyStack Markdown & HTML files.

Prevents blowing up an agent's context window by defaulting to outlines and supporting
targeted --section, --item, --find, --lines, and HTML --text extraction (with automatic
data: URI redaction and a strict output character cap).

Pure Python standard library.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

_TOOLS_DIR = str(Path(__file__).resolve().parent)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

from check_vault import split_table_line  # noqa: E402

DATA_URI_RE = re.compile(
    r"""data:[^,\s"'<>]*;base64,[A-Za-z0-9+/=\s]*|data:[^,\s"'<>]*,[^"'<>\s)]*""",
    re.I,
)


def redact_data(text: str) -> str:
    """Preserve line numbers while stripping embedded data URIs from source views."""
    return DATA_URI_RE.sub(lambda m: "[embedded data URI omitted]" + "\n" * m.group().count("\n"), text)


class LessonHTMLText(HTMLParser):
    blocks = {
        "p", "div", "section", "article", "header", "footer", "main", "aside",
        "ul", "ol", "li", "table", "tr", "details", "summary", "blockquote",
        "pre", "br", "text", "tspan", "button",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.skip:
            return
        if tag in {"head", "script", "style"}:
            self.skip = tag
            return
        values = dict(attrs)
        if re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n" + "#" * int(tag[1]) + " ")
        elif tag in self.blocks:
            self.parts.append("\n")
        elif tag in {"td", "th"}:
            self.parts.append(" | ")
        elif tag in {"sub", "sup"}:
            self.parts.append(f"<{tag}>")
        elif tag == "img":
            self.parts.append(f"\n[image: {values.get('alt') or 'no alt'}]\n")
        elif tag == "input":
            label = values.get("aria-label") or values.get("placeholder") or ""
            self.parts.append(f"[input: {label}]")

    def handle_endtag(self, tag: str) -> None:
        if self.skip:
            if tag == self.skip:
                self.skip = None
            return
        if tag in {"sub", "sup"}:
            self.parts.append(f"</{tag}>")
        elif tag in self.blocks or re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(re.sub(r"\s+", " ", data))


def html_to_text(source: str) -> str:
    parser = LessonHTMLText()
    parser.feed(source)
    parser.close()
    cleaned = redact_data("".join(parser.parts))
    return "\n".join(line.strip() for line in cleaned.splitlines() if line.strip()) + "\n"


def content_lines(lines: list[str]):
    fence: tuple[str, int] | None = None
    for i, line in enumerate(lines):
        if fence is not None:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}\s*", line):
                fence = None
            continue
        m = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if m:
            tok = m.group(1)
            fence = (tok[0], len(tok))
            continue
        yield i, line


def extract_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    out = []
    for i, line in content_lines(lines):
        m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def format_outline(path: Path, lines: list[str]) -> str:
    total_chars = sum(len(x) for x in lines)
    out = [f"{path}: {len(lines)} lines, {total_chars} chars (outline only; does not replace reading full evidence)"]
    for i, level, title in extract_headings(lines):
        out.append(f"  L{i + 1:<4} {'  ' * (level - 1)}{'#' * level} {title}")
    return "\n".join(out) + "\n"


def extract_section(lines: list[str], query: str) -> str:
    heads = extract_headings(lines)
    q = query.lower()
    matches = [idx for idx, (_, _, title) in enumerate(heads) if q in title.lower()]
    if not matches:
        raise ValueError(f"Section matching {query!r} not found.")
    parts = []
    for m_idx in matches:
        start, lvl, _ = heads[m_idx]
        end = len(lines)
        for next_line, next_lvl, _ in heads[m_idx + 1:]:
            if next_lvl <= lvl:
                end = next_line
                break
        parts.append("\n".join(lines[start:end]))
    return "\n\n".join(parts) + "\n"


def extract_item(lines: list[str], item_id: str) -> str:
    num = item_id.lstrip("#")
    anchor = f'id="w{int(num):02d}"' if num.isdecimal() else ""
    out: list[str] = []
    current_table_header: list[str] = []
    for i, line in enumerate(lines):
        if line.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\s*\|(?:\s*:?-+:?\s*\|)+\s*", lines[i + 1]):
            current_table_header = [line, lines[i + 1]]
        if line.startswith("|"):
            cells = split_table_line(line)
            if cells and (cells[0] == num or (anchor and anchor in line) or f"#{num} " in line):
                if current_table_header:
                    out.extend(current_table_header)
                out.append(f"L{i + 1}: {line}")
        elif re.match(rf"^#{1,6}\s+.*#{re.escape(num)}\b", line):
            out.append(f"L{i + 1}: {line}")
    if not out:
        raise ValueError(f"Item #{num} not found.")
    return "\n".join(out) + "\n"


def find_keyword(lines: list[str], keyword: str) -> str:
    q = keyword.lower()
    hits = [f"L{i + 1} ({len(ln)} chars): {ln[:120]}" for i, ln in enumerate(lines) if q in ln.lower()]
    if not hits:
        return f"No matches for {keyword!r}.\n"
    return "\n".join(hits) + "\n"


def read_lines_range(lines: list[str], spec: str) -> str:
    if "-" in spec:
        a_s, b_s = spec.split("-", 1)
        start, end = int(a_s), int(b_s)
    else:
        start = end = int(spec)
    start = max(1, start)
    end = min(len(lines), end)
    return "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1)) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Context-safe locator for StudyStack Markdown and HTML files.")
    ap.add_argument("path", help="Target Markdown or HTML file.")
    ap.add_argument("--section", default=None, help="Extract section(s) whose heading contains this substring.")
    ap.add_argument("--item", default=None, help="Extract weakness/ledger rows matching numeric ID.")
    ap.add_argument("--find", default=None, help="List line numbers matching substring (case-insensitive).")
    ap.add_argument("--lines", default=None, help="Read specific line range, e.g. 20-60.")
    ap.add_argument("--text", action="store_true", help="For HTML files, extract visible text with styles/scripts/data URIs stripped.")
    ap.add_argument("--max-chars", type=int, default=6000, help="Hard output char cap (default: 6000).")
    args = ap.parse_args(argv)

    path = Path(args.path)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1

    raw = path.read_text(encoding="utf-8")
    is_html = path.suffix.lower() in (".html", ".htm")
    working = html_to_text(raw) if (is_html and args.text) else (redact_data(raw) if is_html else raw)
    lines = working.splitlines()

    try:
        if args.section is not None:
            result = extract_section(lines, args.section)
        elif args.item is not None:
            result = extract_item(lines, args.item)
        elif args.find is not None:
            result = find_keyword(lines, args.find)
        elif args.lines is not None:
            result = read_lines_range(lines, args.lines)
        elif args.text and is_html:
            result = working
        else:
            result = format_outline(path, lines)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if len(result) > args.max_chars:
        print(
            f"Refused: output is {len(result)} chars (exceeds --max-chars {args.max_chars}). "
            f"Fix: narrow with --section, --item, --find, or raise --max-chars explicitly.",
            file=sys.stderr,
        )
        return 2

    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())

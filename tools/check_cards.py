#!/usr/bin/env python3
"""check_cards.py — Universal StudyStack flashcard linter and multi-format exporter.

Validates atomic Markdown flashcards before they enter any spaced-repetition queue (FSRS / Anki / Xiyu):
  Supported card syntax:
    - Single-line pair:  Front question :: Concise answer
    - Multi-line fence:
        :::
        Front question (multi-line allowed)
        ::
        Back answer (bulleted lists / multi-line allowed)
        :::
    - Optional deck tags line:  #tag1 #tag2

  Blocking lint checks (Trust Pyramid):
    1. Unclosed ::: fences or missing :: separator inside a fence
    2. Empty front or empty back
    3. Unbalanced inline math $...$ delimiters
    4. Context-dependent non-self-contained fronts ("as shown above", "in this passage", etc.)
    5. Pipe `|` used as card separator instead of `::`
    6. Bloated single-line backs (>360 chars) violating 1-fact-per-card atomicity
    7. Bare bullet list items outside ::: fences (would split into broken single-sided lines)

  Pluggable export formats (`export` subcommand):
    - anki-tsv   : UTF-8 tab-separated Front\\tBack\\tTags ready for Anki import
    - markdown   : Clean normalized StudyStack Markdown
    - xiyu       : Clean Xiyu Memory Card batch-import Markdown

Pure Python standard library.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys

VAGUE_FRONT_PATTERNS = (
    (re.compile(r"\b(?:above|below|this passage|the text above|mentioned earlier|this problem)\b", re.I),
     "references surrounding context instead of standing alone"),
    (re.compile(r"(?:上面提到的|如上所述|本文中|上题中|见上图)"),
     "references surrounding context instead of standing alone"),
    (re.compile(r"^what do you know about\b", re.I),
     "is too vague to test crisp retrieval"),
)

MAX_SINGLE_BACK_CHARS = 360


@dataclass
class Card:
    front: str
    back: str
    line_no: int
    fenced: bool
    tags: tuple[str, ...] = ()


def _count_unescaped_dollars(text: str) -> int:
    # Remove $$ display math blocks first, then count remaining unescaped single $
    cleaned = re.sub(r"(?<!\\)\$\$", "", text)
    return len(re.findall(r"(?<!\\)\$", cleaned))


def parse_and_check(text: str) -> tuple[list[Card], list[str], list[str]]:
    """Return (cards, blocking_errors, warnings)."""
    cards: list[Card] = []
    errors: list[str] = []
    warnings: list[str] = []
    current_tags: tuple[str, ...] = ()

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        lineno = i + 1

        if not stripped or stripped.startswith("<!--"):
            i += 1
            continue

        # Deck/section heading or tag directive
        if stripped.startswith("#") and not stripped.startswith("##") and "::" not in stripped:
            tag_tokens = [tok.lstrip("#") for tok in stripped.split() if tok.startswith("#") and len(tok) > 1]
            if tag_tokens and all(tok.startswith("#") for tok in stripped.split()):
                current_tags = tuple(tag_tokens)
                i += 1
                continue
        if stripped.startswith("#") and "::" not in stripped:
            i += 1
            continue

        # Multi-line fenced card
        if stripped == ":::":
            start_line = lineno
            i += 1
            buf: list[str] = []
            closed = False
            while i < len(lines):
                if lines[i].strip() == ":::":
                    closed = True
                    i += 1
                    break
                buf.append(lines[i])
                i += 1
            if not closed:
                errors.append(f"Line {start_line}: unclosed ':::' card fence. Fix: add closing ':::' line.")
                break
            sep_indices = [idx for idx, ln in enumerate(buf) if ln.strip() == "::"]
            if len(sep_indices) != 1:
                errors.append(
                    f"Line {start_line}: fenced card must contain exactly one '::' separator line (found {len(sep_indices)}). "
                    "Fix: separate Front and Back with a single '::' line."
                )
                continue
            sep = sep_indices[0]
            front = "\n".join(buf[:sep]).strip()
            back = "\n".join(buf[sep + 1:]).strip()
            cards.append(Card(front=front, back=back, line_no=start_line, fenced=True, tags=current_tags))
            continue

        # Bullet outside fence
        if re.match(r"^[-*]\s+", stripped) and "::" not in stripped:
            errors.append(
                f"Line {lineno}: bullet item outside ':::' fence ({stripped[:45]!r}). "
                "Fix: wrap multi-point cards inside a ':::' fence or convert to 'Front :: Back'."
            )
            i += 1
            continue

        # Single-line card
        if "::" in stripped:
            parts = stripped.split("::", 1)
            front, back = parts[0].strip(), parts[1].strip()
            if "::" in back:
                warnings.append(f"Line {lineno}: multiple '::' found on one line; verify split point.")
            cards.append(Card(front=front, back=back, line_no=lineno, fenced=False, tags=current_tags))
            i += 1
            continue

        # Pipe separator mistake
        if "|" in stripped and not stripped.startswith("|"):
            errors.append(
                f"Line {lineno}: found '|' without '::' ({stripped[:45]!r}). "
                "Fix: use '::' as the card separator (never '|')."
            )
            i += 1
            continue

        warnings.append(f"Line {lineno}: ignored non-card line ({stripped[:45]!r}).")
        i += 1

    if not cards and not errors:
        errors.append("No flashcards found. Fix: author at least one 'Front :: Back' or ':::' fenced card.")

    # Per-card pedagogical & syntax checks
    seen_fronts: set[str] = set()
    for card in cards:
        if not card.front:
            errors.append(f"Line {card.line_no}: empty card front. Fix: write a self-contained retrieval prompt.")
        if not card.back:
            errors.append(f"Line {card.line_no}: empty card back. Fix: write a concise, accurate answer.")
        if not card.fenced and len(card.back) > MAX_SINGLE_BACK_CHARS:
            errors.append(
                f"Line {card.line_no}: single-line back is {len(card.back)} chars (cap {MAX_SINGLE_BACK_CHARS}). "
                "Fix: split into atomic 1-fact cards or use a fenced list only if inseparable."
            )
        if _count_unescaped_dollars(card.front) % 2 != 0:
            errors.append(f"Line {card.line_no}: unbalanced '$' math delimiter on front. Fix: close inline $...$.")
        if _count_unescaped_dollars(card.back) % 2 != 0:
            errors.append(f"Line {card.line_no}: unbalanced '$' math delimiter on back. Fix: close inline $...$.")

        for pat, reason in VAGUE_FRONT_PATTERNS:
            if pat.search(card.front):
                errors.append(
                    f"Line {card.line_no}: front {reason} ({card.front[:55]!r}). "
                    "Fix: restate the object and condition explicitly so the card stands alone."
                )
        norm_front = re.sub(r"\s+", " ", card.front.lower())
        if norm_front in seen_fronts:
            warnings.append(f"Line {card.line_no}: duplicate card front ({card.front[:45]!r}).")
        seen_fronts.add(norm_front)

    return cards, errors, warnings


def export_cards(cards: list[Card], fmt: str) -> str:
    if fmt == "anki-tsv":
        rows = []
        for c in cards:
            front = c.front.replace("\t", " ").replace("\n", "<br>")
            back = c.back.replace("\t", " ").replace("\n", "<br>")
            tags = " ".join(c.tags)
            rows.append(f"{front}\t{back}\t{tags}" if tags else f"{front}\t{back}")
        return "\n".join(rows) + "\n"

    if fmt in ("markdown", "xiyu"):
        blocks: list[str] = []
        last_tags: tuple[str, ...] = ()
        for c in cards:
            if c.tags and c.tags != last_tags:
                blocks.append(" ".join(f"#{t}" for t in c.tags))
                last_tags = c.tags
            if c.fenced or "\n" in c.front or "\n" in c.back:
                blocks.append(f":::\n{c.front}\n::\n{c.back}\n:::")
            else:
                blocks.append(f"{c.front} :: {c.back}")
        return "\n\n".join(blocks) + "\n"

    raise ValueError(f"Unsupported format: {fmt}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint and export StudyStack Markdown flashcards.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="Validate a flashcard Markdown file.")
    p_check.add_argument("path", help="Path to flashcard .md file.")

    p_exp = sub.add_parser("export", help="Validate and export flashcards to anki-tsv, markdown, or xiyu.")
    p_exp.add_argument("path", help="Input flashcard .md file.")
    p_exp.add_argument("--format", choices=("anki-tsv", "markdown", "xiyu"), default="anki-tsv")
    p_exp.add_argument("-o", "--out", required=True, help="Output file path.")

    args = ap.parse_args(argv)
    src = Path(args.path)
    if not src.exists():
        print(f"Error: file not found: {src}", file=sys.stderr)
        return 1

    cards, errors, warnings = parse_and_check(src.read_text(encoding="utf-8"))
    for w in warnings:
        print(f"WARN {w}")
    if errors:
        print(f"BAD  {src} ({len(errors)} blocking errors)")
        for e in errors:
            print(f"   - {e}")
        return 1

    if args.cmd == "check":
        print(f"OK   {src} ({len(cards)} cards validated, 0 blocking errors)")
        return 0

    rendered = export_cards(cards, args.format)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    print(f"OK   exported {len(cards)} cards ({args.format}) -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""check_cards.py — Universal StudyStack flashcard linter and multi-format exporter.

Validates atomic Markdown flashcards before they enter any spaced-repetition queue
(FSRS / Anki / CSV / InkBrook):

  Supported card syntax (`--dialect auto` accepts both canonical and InkBrook):
    - Single-line pair:
        Canonical:  Front question :: Concise answer
        InkBrook:   - Front question :: Concise answer
    - Multi-line fence (`:::`):
        Canonical:
            :::
            Front question
            ::
            Back answer
            :::
        InkBrook (first blank line outside code blocks splits front & back):
            :::
            Front question (optional ```geometry block directly attached)

            Back answer (bulleted lists / code / math allowed)
            :::
    - Optional deck tags line (canonical Markdown / Anki / CSV only; disallowed in InkBrook):
        #tag1 #tag2

  Blocking lint checks (Trust Pyramid):
    1. Unclosed ::: fences or missing front/back separator inside a fence
    2. Empty front or empty back
    3. Unbalanced inline math $...$ delimiters (outside code blocks)
    4. Context-dependent non-self-contained fronts ("as shown above", "in this passage", etc.)
    5. Pipe `|` used as card separator instead of `::`
    6. Bloated single-line backs (>360 chars) violating 1-fact-per-card atomicity
    7. Bare bullet list items outside ::: fences (would split into broken single-sided lines)
    8. Heading line touching `:::` without a blank line (swallows the fence in InkBrook)
    9. InkBrook-strict traps (`--dialect inkbrook`, alias `xiyu`): bare `#tag` without space,
       non-list single-line cards, or literal `::` separator lines inside `:::` fences.

  Pluggable export formats (`export` subcommand):
    - anki-tsv : UTF-8 tab-separated Front\\tBack\\tTags ready for Anki import
    - csv      : RFC-4180 CSV (front,back,tags) for general SRS/spreadsheet tools
    - markdown : Clean normalized StudyStack Markdown
    - inkbrook : InkBrook Markdown (`- Front :: Back` and blank-line `:::` fences, no `#tag`; alias `xiyu`)

Pure Python standard library.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import io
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

LIST_PREFIX_RE = re.compile(r"^(?:[-*+]|\d+\.)\s+")
HEADING_RE = re.compile(r"^#{1,6}\s+")
CODE_FENCE_RE = re.compile(r"^`{3,}")

MAX_SINGLE_BACK_CHARS = 360


@dataclass
class Card:
    front: str
    back: str
    line_no: int
    fenced: bool
    tags: tuple[str, ...] = ()


def _strip_code_blocks(text: str) -> str:
    out: list[str] = []
    in_code = False
    for line in text.splitlines():
        if CODE_FENCE_RE.match(line.strip()):
            in_code = not in_code
            continue
        if not in_code:
            out.append(line)
    return "\n".join(out)


def _count_unescaped_dollars(text: str) -> int:
    # Ignore fenced code blocks (e.g., ```geometry or ```python) and $$ display math delimiters
    cleaned = re.sub(r"(?<!\\)\$\$", "", _strip_code_blocks(text))
    return len(re.findall(r"(?<!\\)\$", cleaned))


def _split_fenced_card(buf: list[str], start_line: int, dialect: str) -> tuple[str | None, str | None, str | None]:
    """Split a ::: block into (front, back, error_message)."""
    colon_indices: list[int] = []
    blank_indices: list[int] = []
    in_code = False

    for idx, ln in enumerate(buf):
        s = ln.strip()
        if CODE_FENCE_RE.match(s):
            in_code = not in_code
            continue
        if in_code:
            continue
        if s == "::":
            colon_indices.append(idx)
        elif s == "":
            blank_indices.append(idx)

    if in_code:
        return None, None, (
            f"Line {start_line}: unclosed code block inside ':::' card fence. "
            "Fix: add closing '```' fence."
        )

    if dialect in ("inkbrook", "xiyu"):
        if colon_indices:
            return None, None, (
                f"Line {start_line}: literal '::' line inside ':::' fence is invalid in InkBrook format "
                "(InkBrook splits fenced cards on the first blank line, so '::' becomes literal text). "
                "Fix: replace the '::' line with a blank line."
            )
        if not blank_indices:
            return None, None, (
                f"Line {start_line}: InkBrook ':::' card has no blank line separating front and back. "
                "Fix: insert one blank line between Front and Back."
            )
        sep = blank_indices[0]
        return "\n".join(buf[:sep]).strip(), "\n".join(buf[sep + 1:]).strip(), None

    if dialect == "standard":
        if len(colon_indices) != 1:
            return None, None, (
                f"Line {start_line}: fenced card must contain exactly one '::' separator line "
                f"(found {len(colon_indices)}). Fix: separate Front and Back with a single '::' line."
            )
        sep = colon_indices[0]
        return "\n".join(buf[:sep]).strip(), "\n".join(buf[sep + 1:]).strip(), None

    # dialect == "auto": prefer explicit '::' separator line; otherwise InkBrook first blank line
    if len(colon_indices) == 1:
        sep = colon_indices[0]
        return "\n".join(buf[:sep]).strip(), "\n".join(buf[sep + 1:]).strip(), None
    if len(colon_indices) > 1:
        return None, None, (
            f"Line {start_line}: fenced card contains {len(colon_indices)} '::' lines. "
            "Fix: use one '::' line (canonical) or one blank line (InkBrook)."
        )
    if blank_indices:
        sep = blank_indices[0]
        return "\n".join(buf[:sep]).strip(), "\n".join(buf[sep + 1:]).strip(), None
    return None, None, (
        f"Line {start_line}: fenced card has neither a '::' line nor a blank line separating front and back. "
        "Fix: separate Front and Back with a single '::' line (canonical) or a blank line (InkBrook)."
    )


def parse_and_check(text: str, dialect: str = "auto") -> tuple[list[Card], list[str], list[str]]:
    """Return (cards, blocking_errors, warnings)."""
    cards: list[Card] = []
    errors: list[str] = []
    warnings: list[str] = []
    current_tags: tuple[str, ...] = ()

    strict_inkbrook = dialect in ("inkbrook", "xiyu")

    if "\r\n" in text or "\r" in text:
        msg = "CRLF line endings detected (breaks blank-line parsing in InkBrook). Fix: convert file to LF."
        if strict_inkbrook:
            errors.append(msg)
        else:
            warnings.append(msg)

    lines = text.splitlines()
    i = 0
    prev_was_heading = False
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        lineno = i + 1

        if not stripped or stripped.startswith("<!--"):
            prev_was_heading = False
            i += 1
            continue

        # Deck/section tag directive (#tag1 #tag2 without space after #)
        if stripped.startswith("#") and not HEADING_RE.match(stripped) and "::" not in stripped:
            tag_tokens = [tok.lstrip("#") for tok in stripped.split() if tok.startswith("#") and len(tok) > 1]
            if tag_tokens and all(tok.startswith("#") for tok in stripped.split()):
                if strict_inkbrook:
                    errors.append(
                        f"Line {lineno}: bare '#tag' line ({stripped[:45]!r}) becomes a broken single-sided card in InkBrook. "
                        "Fix: remove '#tag' lines for InkBrook export or use headings with a space ('# Title')."
                    )
                else:
                    current_tags = tuple(tag_tokens)
                prev_was_heading = False
                i += 1
                continue

        # Markdown heading (# Title)
        if HEADING_RE.match(stripped) and "::" not in stripped:
            prev_was_heading = True
            i += 1
            continue

        # Multi-line fenced card
        if stripped == ":::":
            start_line = lineno
            if prev_was_heading:
                errors.append(
                    f"Line {start_line}: ':::' touches the preceding heading with no blank line "
                    "(InkBrook swallows ':::' into heading body). Fix: insert a blank line before ':::' or move the title inside."
                )
            prev_was_heading = False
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
            front, back, err = _split_fenced_card(buf, start_line, dialect)
            if err:
                errors.append(err)
                continue
            cards.append(Card(front=front or "", back=back or "", line_no=start_line, fenced=True, tags=current_tags))
            continue

        prev_was_heading = False

        # Bullet outside fence without '::'
        if LIST_PREFIX_RE.match(stripped) and "::" not in stripped:
            errors.append(
                f"Line {lineno}: bullet item outside ':::' fence ({stripped[:45]!r}). "
                "Fix: wrap multi-point cards inside a ':::' fence or convert to '- Front :: Back'."
            )
            i += 1
            continue

        # Single-line card (canonical `Front :: Back` or InkBrook `- Front :: Back`)
        if "::" in stripped:
            has_list_prefix = bool(LIST_PREFIX_RE.match(stripped))
            if strict_inkbrook and not has_list_prefix:
                errors.append(
                    f"Line {lineno}: InkBrook single-line card must start with '- ' ({stripped[:45]!r}). "
                    "Fix: prefix with '- ' so InkBrook parses '::' as a two-sided card."
                )
            body = LIST_PREFIX_RE.sub("", stripped, count=1) if has_list_prefix else stripped
            parts = body.split("::", 1)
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

        front_prose = _strip_code_blocks(card.front)
        for pat, reason in VAGUE_FRONT_PATTERNS:
            if pat.search(front_prose):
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

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["front", "back", "tags"])
        for c in cards:
            writer.writerow([c.front, c.back, " ".join(c.tags)])
        return buf.getvalue()

    if fmt == "markdown":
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

    if fmt in ("inkbrook", "xiyu"):
        # InkBrook (溪语记忆卡) import format:
        # - Never emit bare `#tag` lines (parsed as broken single-sided cards)
        # - Single-line cards MUST start with `- `
        # - Multi-line `:::` fenced cards split on the first blank line (never literal `::`)
        blocks = []
        for c in cards:
            if c.fenced or "\n" in c.front or "\n" in c.back:
                # Collapse any accidental blank lines inside front so the first blank line stays the split point
                clean_front = "\n".join(ln for ln in c.front.splitlines() if ln.strip() != "")
                blocks.append(f":::\n{clean_front}\n\n{c.back}\n:::")
            else:
                blocks.append(f"- {c.front} :: {c.back}")
        return "\n\n".join(blocks) + "\n"

    raise ValueError(f"Unsupported format: {fmt}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint and export StudyStack Markdown flashcards.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="Validate a flashcard Markdown file.")
    p_check.add_argument("path", help="Path to flashcard .md file.")
    p_check.add_argument(
        "--dialect",
        choices=("auto", "standard", "inkbrook", "xiyu"),
        default="auto",
        help="Card syntax dialect (default: auto accepts both canonical and InkBrook).",
    )

    p_exp = sub.add_parser("export", help="Validate and export flashcards to anki-tsv, csv, markdown, or inkbrook.")
    p_exp.add_argument("path", help="Input flashcard .md file.")
    p_exp.add_argument(
        "--dialect",
        choices=("auto", "standard", "inkbrook", "xiyu"),
        default="auto",
        help="Input syntax dialect (default: auto).",
    )
    p_exp.add_argument("--format", choices=("anki-tsv", "csv", "markdown", "inkbrook", "xiyu"), default="anki-tsv")
    p_exp.add_argument("-o", "--out", required=True, help="Output file path.")

    args = ap.parse_args(argv)
    src = Path(args.path)
    if not src.exists():
        print(f"Error: file not found: {src}", file=sys.stderr)
        return 1

    cards, errors, warnings = parse_and_check(src.read_text(encoding="utf-8"), dialect=args.dialect)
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

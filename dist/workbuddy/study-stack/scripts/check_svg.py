#!/usr/bin/env python3
"""check_svg.py — Deterministic pre-release SVG health linter for StudyStack diagrams.

Checks every inline <svg> in HTML or standalone .svg files for four blocking visual bugs:
  1. Label-to-label overlap (among labels that can appear on screen simultaneously)
  2. Label colliding with a structural line/polygon edge
  3. Label clipped outside the SVG viewBox
  4. Raw `transform=` attribute on SVG elements (indicates hand-tweaked placement)

Pure Python standard library. Exit code 0 = clean; 1 = blocking errors with Fix hints.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

STRUCTURAL_CLASSES = {"s-side", "s-given", "s-aux", "s-aux2", "s-auxo", "s-auxg"}

_TOOLS_DIR = str(Path(__file__).resolve().parent)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

from _paths import script_dir_label  # noqa: E402
from _svg_geom import (  # noqa: E402
    boxes_overlap as _boxes_overlap,
    font_size as _font_size,
    seg_hits_box as _geom_seg_hits_box,
    text_width as _text_width,
)

_SCRIPT_DIR_LABEL = script_dir_label(__file__)


def _parse_steps(val: str | None) -> frozenset[str] | None:
    if not val:
        return None
    parts = [p.strip() for p in val.split(",") if p.strip()]
    return frozenset(parts) if parts else None


def _co_visible(s1: frozenset[str] | None, s2: frozenset[str] | None) -> bool:
    return s1 is None or s2 is None or bool(s1 & s2)


def _seg_hits_box(a: tuple[float, float], b: tuple[float, float], box: tuple[float, float, float, float], inset: float = 1.5) -> bool:
    return _geom_seg_hits_box(a, b, box, margin=-inset)


class _SVGCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.svgs: list[dict] = []
        self._cur: dict | None = None
        self._cur_text: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = {k.lower(): (v or "") for k, v in attrs}
        if tag == "svg":
            vb_raw = amap.get("viewbox", "0 0 420 240").replace(",", " ").split()
            vb = tuple(float(x) for x in vb_raw[:4]) if len(vb_raw) >= 4 else (0.0, 0.0, 420.0, 240.0)
            self._cur = {
                "index": len(self.svgs) + 1,
                "vb": vb,
                "segments": [],
                "labels": [],
                "transforms": [],
            }
            self.svgs.append(self._cur)
            return

        if self._cur is None:
            return

        if "transform" in amap:
            self._cur["transforms"].append((tag, amap["transform"]))

        cls_set = set(amap.get("class", "").split())
        steps = _parse_steps(amap.get("data-steps"))
        if tag == "line" and (cls_set & STRUCTURAL_CLASSES):
            try:
                a = (float(amap.get("x1", 0)), float(amap.get("y1", 0)))
                b = (float(amap.get("x2", 0)), float(amap.get("y2", 0)))
                self._cur["segments"].append((a, b, steps))
            except ValueError:
                pass
        elif tag == "polygon" and (cls_set & STRUCTURAL_CLASSES):
            pts = []
            for pair in re.findall(r"(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", amap.get("points", "")):
                pts.append((float(pair[0]), float(pair[1])))
            for i in range(len(pts)):
                self._cur["segments"].append((pts[i], pts[(i + 1) % len(pts)], steps))
        elif tag == "text":
            self._cur_text = {
                "x": float(amap.get("x", 0) or 0),
                "y": float(amap.get("y", 0) or 0),
                "cls": amap.get("class", ""),
                "anchor": amap.get("text-anchor", "start"),
                "steps": steps,
                "text": "",
            }

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag == "svg":
            self._cur = None
        elif tag == "text":
            self._cur_text = None

    def handle_data(self, data: str) -> None:
        if self._cur_text is not None:
            self._cur_text["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "text" and self._cur is not None and self._cur_text is not None:
            t = self._cur_text["text"].strip()
            if t:
                fs = _font_size(self._cur_text["cls"])
                w = _text_width(t, fs)
                h = fs * 0.90
                x, y = self._cur_text["x"], self._cur_text["y"]
                anchor = self._cur_text["anchor"]
                if anchor == "middle":
                    x0, x1 = x - w / 2.0, x + w / 2.0
                elif anchor == "end":
                    x0, x1 = x - w, x
                else:
                    x0, x1 = x, x + w
                box = (x0, y - h * 0.78, x1, y + h * 0.20)
                self._cur["labels"].append({
                    "text": t,
                    "box": box,
                    "steps": self._cur_text["steps"],
                })
            self._cur_text = None
        elif tag == "svg":
            self._cur = None


def check_svg_content(content: str) -> list[str]:
    collector = _SVGCollector()
    collector.feed(content)
    collector.close()
    errors: list[str] = []

    for svg in collector.svgs:
        idx = svg["index"]
        vx, vy, vw, vh = svg["vb"]
        for tag, tf in svg["transforms"]:
            errors.append(
                f"SVG #{idx}: <{tag}> uses transform={tf!r}. "
                f"Fix: compute exact coordinates via {_SCRIPT_DIR_LABEL}/figlib.py instead of SVG transform=."
            )

        labels = svg["labels"]
        for i, lbl in enumerate(labels):
            x0, y0, x1, y1 = lbl["box"]
            if x0 < vx - 1.0 or y0 < vy - 1.0 or x1 > vx + vw + 1.0 or y1 > vy + vh + 1.0:
                errors.append(
                    f"SVG #{idx}: label {lbl['text']!r} clips outside viewBox ({vx},{vy},{vw},{vh}). "
                    "Fix: shift label inward or widen viewBox."
                )
            for j in range(i + 1, len(labels)):
                other = labels[j]
                if _co_visible(lbl["steps"], other["steps"]) and _boxes_overlap(lbl["box"], other["box"]):
                    errors.append(
                        f"SVG #{idx}: labels {lbl['text']!r} and {other['text']!r} overlap. "
                        "Fix: separate label coordinates or scope to disjoint data-steps."
                    )
            for seg_a, seg_b, seg_steps in svg["segments"]:
                if _co_visible(lbl["steps"], seg_steps) and _seg_hits_box(seg_a, seg_b, lbl["box"]):
                    errors.append(
                        f"SVG #{idx}: label {lbl['text']!r} collides with structural line. "
                        "Fix: nudge label away from the segment."
                    )

    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint inline or standalone SVGs for overlap, clipping, and transform=.")
    ap.add_argument("files", nargs="+", help="HTML or SVG files to check.")
    args = ap.parse_args(argv)
    total_bad = 0
    for raw in args.files:
        p = Path(raw)
        if not p.exists():
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 1
        errs = check_svg_content(p.read_text(encoding="utf-8"))
        if errs:
            print(f"BAD {p} ({len(errs)} SVG issues)")
            for e in errs:
                print(f"   - {e}")
            total_bad += len(errs)
        else:
            print(f"OK  {p} (0 SVG issues)")
    return 1 if total_bad else 0


if __name__ == "__main__":
    sys.exit(main())

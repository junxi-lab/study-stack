"""_svg_geom.py — Shared SVG text-box and segment-intersection geometry helpers.

Single source of truth imported by both figlib.py (label placement) and
check_svg.py (collision linting) so width estimates and box tests never drift.
Pure Python standard library.
"""
from __future__ import annotations

Point = tuple[float, float]
Box = tuple[float, float, float, float]


def font_size(cls: str) -> float:
    tokens = cls.split()
    if "sm" in tokens:
        return 12.5
    if "lbl2" in tokens:
        return 14.5
    return 17.0


def text_width(text: str, fs: float) -> float:
    w = 0.0
    for ch in text:
        o = ord(ch)
        if o > 0x2000 and ch not in "−×≈":
            w += 1.0
        elif ch == "°":
            w += 0.50
        elif ch == " ":
            w += 0.30
        elif ch in "=+−-()×":
            w += 0.62
        else:
            w += 0.56
    return w * fs


def seg_hits_box(a: Point, b: Point, box: Box, margin: float = 0.0) -> bool:
    """Return True if segment a--b intersects box expanded by `margin` (negative = inset)."""
    x0, y0, x1, y1 = box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin
    if x1 <= x0 or y1 <= y0:
        return False
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 <= t1


def boxes_overlap(a: Box, b: Box, pad: float = 0.0) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])

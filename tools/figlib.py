#!/usr/bin/env python3
"""figlib.py — Programmatic, step-aware vector geometry SVG builder with automatic label avoidance.

Eliminates hand-estimated pixel positions and raw SVG transform= bugs:
  1. Every geometric mark (right-angle square, angle arc, tick mark, tangent point) is computed
     from exact vector math.
  2. `with fig.steps(1, 2):` scopes primitives to specific stepper steps so collision avoidance
     checks only elements that appear on screen simultaneously.
  3. Two-pass automatic label placement checks viewBox margins, structural segments, and other
     labels before committing coordinates.

Pure Python standard library.
"""
from __future__ import annotations

from contextlib import contextmanager
from html import escape
import math

Point = tuple[float, float]


# ---- Vector math helpers ----
def vec(a: Point, b: Point) -> Point:
    return (b[0] - a[0], b[1] - a[1])


def dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def unit(v: Point) -> Point:
    length = math.hypot(v[0], v[1]) or 1e-9
    return (v[0] / length, v[1] / length)


def ang(v: Point) -> float:
    return math.degrees(math.atan2(v[1], v[0]))


def pol(origin: Point, radius: float, deg: float) -> Point:
    rad = math.radians(deg)
    return (origin[0] + radius * math.cos(rad), origin[1] + radius * math.sin(rad))


def mid(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def proj_point_to_line(p: Point, a: Point, b: Point) -> Point:
    ab = vec(a, b)
    denom = ab[0] * ab[0] + ab[1] * ab[1] or 1e-9
    t = ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / denom
    return (a[0] + t * ab[0], a[1] + t * ab[1])


def incenter(a: Point, b: Point, c: Point) -> tuple[Point, float]:
    """Return (incenter_point, inradius) for triangle ABC."""
    la = dist(b, c)
    lb = dist(a, c)
    lc = dist(a, b)
    perim = la + lb + lc
    ix = (la * a[0] + lb * b[0] + lc * c[0]) / perim
    iy = (la * a[1] + lb * b[1] + lc * c[1]) / perim
    area = 0.5 * abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return (ix, iy), area / (perim / 2.0)


def span(vertex: Point, p1: Point, p2: Point) -> tuple[float, float]:
    """Return (start_deg, signed_sweep_deg in [-180, 180]) from vertex to rays p1, p2."""
    a1 = ang(vec(vertex, p1))
    a2 = ang(vec(vertex, p2))
    return a1, (a2 - a1 + 540.0) % 360.0 - 180.0


def _fmt(x: float) -> str:
    return f"{x:.2f}"


def _font_size(cls: str) -> float:
    tokens = cls.split()
    if "sm" in tokens:
        return 12.5
    if "lbl2" in tokens:
        return 14.5
    return 17.0


def _text_width(text: str, fs: float) -> float:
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


def _visible_together(s1: frozenset[int] | None, s2: frozenset[int] | None) -> bool:
    return s1 is None or s2 is None or bool(s1 & s2)


def _seg_hits_box(a: Point, b: Point, box: tuple[float, float, float, float], pad: float = 2.0) -> bool:
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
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


def _boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 2.0) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


class Figure:
    """Composable vector diagram that avoids label collisions and supports Lecture v4 steps."""

    def __init__(self, width: float = 420.0, height: float = 240.0, aria_label: str = "Geometry diagram") -> None:
        self.width = float(width)
        self.height = float(height)
        self.aria_label = aria_label
        self._cur_steps: frozenset[int] | None = None
        self._cur_dim: frozenset[int] | None = None
        self._elements: list[str] = []
        self._segments: list[tuple[Point, Point, frozenset[int] | None]] = []
        self._label_specs: list[dict] = []
        self._placed_boxes: list[tuple[tuple[float, float, float, float], frozenset[int] | None]] = []

    @contextmanager
    def steps(self, *step_nums: int):
        prev = self._cur_steps
        self._cur_steps = frozenset(step_nums)
        try:
            yield
        finally:
            self._cur_steps = prev

    @contextmanager
    def dim_on(self, *step_nums: int):
        prev = self._cur_dim
        self._cur_dim = frozenset(step_nums)
        try:
            yield
        finally:
            self._cur_dim = prev

    def _step_attrs(self, cls: str) -> str:
        full_cls = f"{cls} anno".strip() if self._cur_steps is not None else cls
        parts = [f'class="{full_cls}"'] if full_cls else []
        if self._cur_steps is not None:
            csv = ",".join(str(s) for s in sorted(self._cur_steps))
            parts.append(f'data-steps="{csv}"')
        if self._cur_dim is not None:
            csv = ",".join(str(s) for s in sorted(self._cur_dim))
            parts.append(f'data-dim="{csv}"')
        return " ".join(parts)

    def line(self, a: Point, b: Point, cls: str = "s-side", structural: bool = True) -> None:
        self._elements.append(
            f'<line {self._step_attrs(cls)} x1="{_fmt(a[0])}" y1="{_fmt(a[1])}" '
            f'x2="{_fmt(b[0])}" y2="{_fmt(b[1])}" />'
        )
        if structural:
            self._segments.append((a, b, self._cur_steps))

    def poly(self, pts: list[Point], cls: str = "s-side", structural: bool = True) -> None:
        pstr = " ".join(f"{_fmt(p[0])},{_fmt(p[1])}" for p in pts)
        self._elements.append(f'<polygon {self._step_attrs(cls)} points="{pstr}" />')
        if structural and len(pts) >= 2:
            for i in range(len(pts)):
                self._segments.append((pts[i], pts[(i + 1) % len(pts)], self._cur_steps))

    def circle(self, center: Point, radius: float, cls: str = "s-given") -> None:
        self._elements.append(
            f'<circle {self._step_attrs(cls)} cx="{_fmt(center[0])}" cy="{_fmt(center[1])}" r="{_fmt(radius)}" />'
        )

    def dot(self, pt: Point, radius: float = 3.0, cls: str = "dot") -> None:
        self._elements.append(
            f'<circle {self._step_attrs(cls)} cx="{_fmt(pt[0])}" cy="{_fmt(pt[1])}" r="{_fmt(radius)}" />'
        )

    def right_angle(self, vertex: Point, p1: Point, p2: Point, size: float = 10.0, cls: str = "s-mark") -> None:
        u1 = unit(vec(vertex, p1))
        u2 = unit(vec(vertex, p2))
        q1 = (vertex[0] + u1[0] * size, vertex[1] + u1[1] * size)
        q2 = (q1[0] + u2[0] * size, q1[1] + u2[1] * size)
        q3 = (vertex[0] + u2[0] * size, vertex[1] + u2[1] * size)
        d = f"M {_fmt(q1[0])},{_fmt(q1[1])} L {_fmt(q2[0])},{_fmt(q2[1])} L {_fmt(q3[0])},{_fmt(q3[1])}"
        self._elements.append(f'<path {self._step_attrs(cls)} d="{d}" />')

    def arc(self, vertex: Point, p1: Point, p2: Point, radius: float = 20.0, cls: str = "s-arc") -> None:
        a1, sweep = span(vertex, p1, p2)
        start = pol(vertex, radius, a1)
        end = pol(vertex, radius, a1 + sweep)
        large = 1 if abs(sweep) > 180.0 else 0
        sweep_flag = 1 if sweep >= 0 else 0
        d = f"M {_fmt(start[0])},{_fmt(start[1])} A {_fmt(radius)},{_fmt(radius)} 0 {large} {sweep_flag} {_fmt(end[0])},{_fmt(end[1])}"
        self._elements.append(f'<path {self._step_attrs(cls)} d="{d}" />')

    def tick(self, a: Point, b: Point, count: int = 1, size: float = 5.0, cls: str = "s-mark") -> None:
        u = unit(vec(a, b))
        n = (-u[1], u[0])
        m = mid(a, b)
        gap = 4.0
        for idx in range(count):
            offset = (idx - (count - 1) / 2.0) * gap
            c = (m[0] + u[0] * offset, m[1] + u[1] * offset)
            q1 = (c[0] + n[0] * size, c[1] + n[1] * size)
            q2 = (c[0] - n[0] * size, c[1] - n[1] * size)
            self._elements.append(
                f'<line {self._step_attrs(cls)} x1="{_fmt(q1[0])}" y1="{_fmt(q1[1])}" '
                f'x2="{_fmt(q2[0])}" y2="{_fmt(q2[1])}" />'
            )

    def label(self, anchor: Point, text: str, cls: str = "lbl", offset: float = 16.0, prefer_deg: float | None = None) -> None:
        """Schedule a text label near `anchor`; exact non-colliding placement runs at render time."""
        self._label_specs.append({
            "anchor": anchor,
            "text": text,
            "cls": cls,
            "offset": offset,
            "prefer_deg": prefer_deg,
            "steps": self._cur_steps,
            "dim": self._cur_dim,
        })

    def _box_for(self, cx: float, cy: float, text: str, cls: str) -> tuple[float, float, float, float]:
        fs = _font_size(cls)
        w = _text_width(text, fs)
        h = fs * 0.92
        return (cx - w / 2.0, cy - h * 0.78, cx + w / 2.0, cy + h * 0.22)

    def _place_labels(self) -> list[str]:
        self._placed_boxes = []
        rendered: list[str] = []
        margin = 6.0

        for spec in self._label_specs:
            ax, ay = spec["anchor"]
            text = spec["text"]
            cls = spec["cls"]
            off = spec["offset"]
            steps = spec["steps"]
            dim = spec["dim"]

            angles = []
            if spec["prefer_deg"] is not None:
                angles.append(spec["prefer_deg"])
            for deg in range(0, 360, 30):
                if deg not in angles:
                    angles.append(float(deg))

            best_pt: Point = (ax, ay)
            best_box = self._box_for(ax, ay, text, cls)
            best_score = float("inf")

            for mult in (1.0, 1.35, 1.75):
                for idx_a, deg in enumerate(angles):
                    cx, cy = pol((ax, ay), off * mult, deg)
                    box = self._box_for(cx, cy, text, cls)
                    penalty = idx_a * 0.25 + (mult - 1.0) * 15.0
                    if box[0] < margin or box[1] < margin or box[2] > self.width - margin or box[3] > self.height - margin:
                        penalty += 500.0
                    for seg_a, seg_b, seg_steps in self._segments:
                        if _visible_together(steps, seg_steps) and _seg_hits_box(seg_a, seg_b, box, pad=2.0):
                            penalty += 120.0
                    for prev_box, prev_steps in self._placed_boxes:
                        if _visible_together(steps, prev_steps) and _boxes_overlap(box, prev_box, pad=2.5):
                            penalty += 200.0
                    if penalty < best_score:
                        best_score = penalty
                        best_pt = (cx, cy)
                        best_box = box
                        if penalty < 1.0:
                            break
                if best_score < 1.0:
                    break

            self._placed_boxes.append((best_box, steps))
            full_cls = f"{cls} anno".strip() if steps is not None else cls
            attrs = [f'class="{full_cls}"']
            if steps is not None:
                attrs.append(f'data-steps="{",".join(str(s) for s in sorted(steps))}"')
            if dim is not None:
                attrs.append(f'data-dim="{",".join(str(s) for s in sorted(dim))}"')
            attrs.append(f'x="{_fmt(best_pt[0])}" y="{_fmt(best_pt[1])}" text-anchor="middle"')
            rendered.append(f'<text {" ".join(attrs)}>{escape(text)}</text>')

        return rendered

    def render(self) -> str:
        label_tags = self._place_labels()
        body = "\n  ".join(self._elements + label_tags)
        return (
            f'<svg viewBox="0 0 {int(self.width)} {int(self.height)}" '
            f'role="img" aria-label="{escape(self.aria_label)}">\n  {body}\n</svg>'
        )

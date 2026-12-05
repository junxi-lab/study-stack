from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import check_svg  # noqa: E402
import figlib  # noqa: E402


class FiglibAndSvgTests(unittest.TestCase):
    def test_figlib_right_triangle_passes_check_svg(self):
        fig = figlib.Figure(420, 240, aria_label="Right triangle with incircle")
        A, C, B = (110.0, 55.0), (110.0, 195.0), (296.0, 195.0)
        I, r = figlib.incenter(A, B, C)
        E = figlib.proj_point_to_line(I, A, C)
        F = figlib.proj_point_to_line(I, B, C)

        fig.poly([A, C, B], cls="s-side")
        fig.right_angle(C, A, B, size=10)
        fig.circle(I, r, cls="s-given")
        fig.dot(A); fig.dot(C); fig.dot(B)
        fig.label(A, "A", prefer_deg=-135)
        fig.label(C, "C", prefer_deg=135)
        fig.label(B, "B", prefer_deg=30)

        with fig.steps(1, 2):
            fig.line(I, E, cls="s-auxg")
            fig.line(I, F, cls="s-auxg")
            fig.dot(I, cls="dot-g")
            fig.label(I, "I", cls="lbl2 g sm", offset=14, prefer_deg=-45)
            fig.label(E, "E", cls="lbl2 g sm", offset=16, prefer_deg=180)
            fig.label(F, "F", cls="lbl2 g sm", offset=16, prefer_deg=90)

        svg = fig.render()
        self.assertIn("data-steps=\"1,2\"", svg)
        self.assertNotIn("transform=", svg)
        errs = check_svg.check_svg_content(svg)
        self.assertEqual(errs, [], "\n".join(errs))

    def test_check_svg_catches_overlapping_labels(self):
        bad = '<svg viewBox="0 0 200 100"><text class="lbl" x="50" y="50">AB</text><text class="lbl" x="52" y="50">CD</text></svg>'
        errs = check_svg.check_svg_content(bad)
        self.assertTrue(any("overlap" in e for e in errs), errs)

    def test_check_svg_allows_disjoint_step_labels_at_same_spot(self):
        ok = (
            '<svg viewBox="0 0 200 100">'
            '<text class="lbl" data-steps="0" x="50" y="50">Old</text>'
            '<text class="lbl" data-steps="1" x="50" y="50">New</text>'
            '</svg>'
        )
        self.assertEqual(check_svg.check_svg_content(ok), [])

    def test_check_svg_catches_label_colliding_with_line(self):
        bad = (
            '<svg viewBox="0 0 200 100">'
            '<line class="s-side" x1="10" y1="50" x2="190" y2="50" />'
            '<text class="lbl" x="90" y="54">Hit</text>'
            '</svg>'
        )
        errs = check_svg.check_svg_content(bad)
        self.assertTrue(any("collides with structural line" in e for e in errs), errs)

    def test_check_svg_catches_clipped_label_and_transform(self):
        bad = '<svg viewBox="0 0 100 100"><g transform="rotate(10)"><text class="lbl" x="98" y="50">Overflow</text></g></svg>'
        errs = check_svg.check_svg_content(bad)
        self.assertTrue(any("transform" in e for e in errs), errs)
        self.assertTrue(any("clips outside viewBox" in e for e in errs), errs)

    def test_flagship_demo_passes_check_svg(self):
        demo = REPO_ROOT / "examples" / "demo-lecture-right-triangle-circles.html"
        errs = check_svg.check_svg_content(demo.read_text(encoding="utf-8"))
        self.assertEqual(errs, [], "\n".join(errs))


if __name__ == "__main__":
    unittest.main()

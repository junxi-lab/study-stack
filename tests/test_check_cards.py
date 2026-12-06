import csv
import io
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import check_cards  # noqa: E402


class CheckCardsTests(unittest.TestCase):
    def test_example_cards_pass_and_export_all_formats(self):
        deck = REPO_ROOT / "examples" / "self-learner-vault" / "calculus" / "cards-mvt.md"
        cards, errors, _ = check_cards.parse_and_check(deck.read_text(encoding="utf-8"))
        self.assertEqual(errors, [])
        self.assertEqual(len(cards), 3)

        tsv = check_cards.export_cards(cards, "anki-tsv")
        self.assertIn("\t", tsv)
        self.assertIn("calculus mean-value-theorem", tsv)

        csv_out = check_cards.export_cards(cards, "csv")
        rows = list(csv.reader(io.StringIO(csv_out)))
        self.assertEqual(rows[0], ["front", "back", "tags"])
        self.assertEqual(len(rows), 4)

        inkbrook = check_cards.export_cards(cards, "inkbrook")
        self.assertNotIn("#calculus", inkbrook)
        self.assertIn("- ", inkbrook)
        self.assertIn(":::", inkbrook)
        self.assertNotIn("\n::\n", inkbrook)
        # Round-trip exported InkBrook cards strictly under --dialect inkbrook (and legacy xiyu alias)
        rt_cards, rt_errors, _ = check_cards.parse_and_check(inkbrook, dialect="inkbrook")
        self.assertEqual(rt_errors, [])
        self.assertEqual(len(rt_cards), 3)
        self.assertEqual(check_cards.export_cards(cards, "xiyu"), inkbrook)
        _, alias_errors, _ = check_cards.parse_and_check(inkbrook, dialect="xiyu")
        self.assertEqual(alias_errors, [])

    def test_parses_real_xiyu_blank_line_fence_with_geometry_block(self):
        sample = (
            ":::\n"
            "What is the apothem of a regular hexagon with centre O?\n"
            "```geometry\n"
            "point O 0 0\n"
            "point A 2 0\n"
            "segment O A\n"
            "label O \"O\" above\n"
            "label A \"A\" below\n"
            "```\n"
            "\n"
            "The perpendicular distance from centre O to any side ($OH \\perp AB$).\n"
            ":::\n"
            "\n"
            "- Right-triangle circumradius formula? :: $R = c / 2$ (half the hypotenuse).\n"
        )
        cards, errors, _ = check_cards.parse_and_check(sample, dialect="xiyu")
        self.assertEqual(errors, [])
        self.assertEqual(len(cards), 2)
        self.assertTrue(cards[0].fenced)
        self.assertIn("```geometry", cards[0].front)
        self.assertFalse(cards[1].fenced)
        self.assertEqual(cards[1].front, "Right-triangle circumradius formula?")

    def test_xiyu_dialect_rejects_bare_tags_literal_colons_and_heading_touching_fence(self):
        bad_tags = "#math #geometry\n- Formula? :: $a^2+b^2=c^2$\n"
        _, errors, _ = check_cards.parse_and_check(bad_tags, dialect="xiyu")
        self.assertTrue(any("bare '#tag'" in e for e in errors), errors)

        bad_fence = ":::\nFront\n::\nBack\n:::\n"
        _, errors, _ = check_cards.parse_and_check(bad_fence, dialect="xiyu")
        self.assertTrue(any("literal '::'" in e for e in errors), errors)

        bad_single = "Formula? :: $R = c/2$\n"
        _, errors, _ = check_cards.parse_and_check(bad_single, dialect="xiyu")
        self.assertTrue(any("must start with '- '" in e for e in errors), errors)

        bad_heading = "# Title\n:::\nFront\n\nBack\n:::\n"
        _, errors, _ = check_cards.parse_and_check(bad_heading, dialect="xiyu")
        self.assertTrue(any("touches the preceding heading" in e for e in errors), errors)

    def test_rejects_vague_context_dependent_front(self):
        _, errors, _ = check_cards.parse_and_check("In the passage above, why does MVT fail? :: Cusp at x=0.")
        self.assertTrue(any("standing alone" in e for e in errors), errors)

    def test_rejects_pipe_delimiter(self):
        _, errors, _ = check_cards.parse_and_check("Circumradius of a right triangle | Half the hypotenuse c/2")
        self.assertTrue(any("'|'" in e for e in errors), errors)

    def test_rejects_unbalanced_math_dollar(self):
        _, errors, _ = check_cards.parse_and_check("Formula for right-triangle inradius? :: $r = (a + b - c)/2")
        self.assertTrue(any("unbalanced '$'" in e for e in errors), errors)

    def test_rejects_bullet_outside_fence(self):
        _, errors, _ = check_cards.parse_and_check("- Condition 1: continuous on [a,b]\n- Condition 2: differentiable")
        self.assertTrue(any("bullet item outside" in e for e in errors), errors)

    def test_rejects_bloated_single_line_back(self):
        long_back = "x" * 400
        _, errors, _ = check_cards.parse_and_check(f"State the core rule? :: {long_back}")
        self.assertTrue(any("cap 360" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()

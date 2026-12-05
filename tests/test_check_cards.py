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

        xiyu = check_cards.export_cards(cards, "xiyu")
        self.assertIn(":::", xiyu)
        self.assertIn(" :: ", xiyu)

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

import itertools
import unittest

from fuzzy import VARIABLES, category, evaluate, rule_base, trapezoid


class FuzzyTests(unittest.TestCase):
    def test_known_anchors(self):
        good = evaluate(dict(durasi=8, latensi=10, terbangun=0, kantuk=0))
        bad = evaluate(dict(durasi=3, latensi=90, terbangun=8, kantuk=10))
        self.assertEqual((good.score, good.category), (100, "Baik"))
        self.assertEqual((bad.score, bad.category), (0, "Buruk"))

    def test_overlap_hand_calculation(self):
        result = evaluate(dict(durasi=6, latensi=10, terbangun=0, kantuk=0))
        self.assertEqual(len(result.active_rules), 2)
        self.assertAlmostEqual(result.denominator, 1)
        self.assertAlmostEqual(result.score, 82.5)

    def test_full_rule_base(self):
        rules = rule_base()
        self.assertEqual(len(rules), 81)
        self.assertEqual(len({r["labels"] for r in rules}), 81)
        self.assertTrue(all(0 <= r["z"] <= 100 for r in rules))

    def test_coverage_at_all_breakpoints_and_midpoints(self):
        samples = []
        for spec in VARIABLES.values():
            points = sorted({x for bounds in spec["sets"].values() for x in bounds})
            points = sorted(set(points + [(a + b) / 2 for a, b in zip(points, points[1:])]))
            for x in points:
                degrees = [trapezoid(x, *bounds) for bounds in spec["sets"].values()]
                self.assertGreater(max(degrees), 0)
                self.assertTrue(all(0 <= d <= 1 for d in degrees))
            samples.append(points)
        for values in itertools.product(*samples):
            result = evaluate(dict(zip(VARIABLES, values)))
            self.assertGreater(result.denominator, 0)
            self.assertTrue(0 <= result.score <= 100)

    def test_invalid_input(self):
        for invalid in [-1, 15, float("nan"), float("inf"), "7", True]:
            with self.assertRaises(ValueError):
                evaluate(dict(durasi=invalid, latensi=20, terbangun=1, kantuk=3))
        with self.assertRaises(ValueError):
            evaluate({})

    def test_category_boundaries(self):
        self.assertEqual([category(x) for x in [0, 39.9999, 40, 69.9999, 70, 100]],
                         ["Buruk", "Buruk", "Sedang", "Sedang", "Baik", "Baik"])


if __name__ == "__main__":
    unittest.main()

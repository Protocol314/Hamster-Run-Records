"""Check the archived run without Playwright or network access."""

import json
import unittest

from tools.analyze_trace import EVIDENCE, final_turn, fit_presses, trajectory


class CollisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trace = json.loads((EVIDENCE / "trace.json").read_text(encoding="utf-8"))
        cls.segment, cls.elapsed = final_turn(trace)

    def test_counts_and_score_agree(self):
        result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["reason"], "collision")
        self.assertIsNone(result["goal"])
        self.assertEqual(result["score"], self.segment[-1][0])
        self.assertEqual(self.segment[0][0], 315713)
        self.assertEqual(len(self.segment), 46)
        self.assertAlmostEqual(self.elapsed[-1], 0.3749)

    def test_two_ticks_explain_the_trace(self):
        fits = fit_presses(self.segment, self.elapsed)
        self.assertEqual(min(fits).ticks, 2)
        self.assertLess(fits[2].rmse, 1e-6)
        self.assertTrue(all(f.rmse > 0.15 for f in fits if f.ticks != 2))
        reference = trajectory(self.segment[0][1], self.elapsed, 18, fits[2].phase, fits[2].round_up)
        self.assertGreater(reference[-1], 3.14)
        self.assertAlmostEqual(self.segment[-1][1], 0.35, places=5)

    def test_reject_a_discontinuous_countdown(self):
        with self.assertRaises(ValueError):
            final_turn(self.segment + [self.segment[0]])

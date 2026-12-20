"""Check the archived A press without a browser or network access."""

import unittest

from tools.analyze_stop import HZ, align, load_run, predict


class StopTests(unittest.TestCase):
    def setUp(self):
        self.trace, self.events, self.result = load_run()

    def test_last_press_and_motion(self):
        segment, elapsed, phase = align(self.trace, self.events, self.result)
        self.assertEqual((segment[0][0], segment[-1][0]), (451910, 451932))
        self.assertEqual(len(segment), 15)
        self.assertAlmostEqual(elapsed[-1], 0.1166)
        self.assertAlmostEqual(phase, 0.256)
        ticks = int(phase + elapsed[-1] * HZ)
        self.assertEqual(ticks, 14)
        observed = [frame[1] for frame in segment]
        left = predict(observed[0], elapsed, phase, ticks)
        self.assertEqual(len(left), len(observed))
        self.assertLess(max(abs(a - b) for a, b in zip(left, observed)), 1e-8)
        neutral = predict(observed[0], elapsed, phase, 0)
        self.assertAlmostEqual(neutral[-1], 0.000150485)
        self.assertAlmostEqual(observed[-1], -1.890903436)

    def test_missing_press(self):
        with self.assertRaisesRegex(ValueError, "trusted A press"):
            align(self.trace, self.events[:-1], self.result)

    def test_discontinuous_countdown(self):
        self.trace[-1][4][0]["first"] = self.trace[-2][4][0]["first"]
        with self.assertRaisesRegex(ValueError, "continuous countdown"):
            align(self.trace, self.events, self.result)

"""Check the archived A presses without a browser or network access."""

import unittest

from tools.analyze_stop import HZ, align, load_run, locate_press, predict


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

    def test_long_session_stop(self):
        trace, events, result = load_run(4083899)
        release, press = locate_press(trace, events, result)
        self.assertEqual((trace[release][0], trace[press][0]), (4083785, 4083841))
        self.assertAlmostEqual(events[-1]["ms"] - events[-2]["ms"], 327.4, places=3)
        self.assertEqual(len(trace) - press - 1, 39)
        self.assertEqual(result["score"] - trace[press][0], 58)
        self.assertAlmostEqual(trace[press][1], 0.030022554)
        self.assertAlmostEqual(trace[-1][1], -4.675812945)

    def test_long_session_uses_next_approaching_group(self):
        trace, events, result = load_run(4083899)
        _, press = locate_press(trace, events, result)
        rows = trace[press][4]
        self.assertLess(rows[0]["last"], 0)
        rows[1]["free"] = [0]
        with self.assertRaisesRegex(ValueError, "only the center open"):
            locate_press(trace, events, result)

    def test_discontinuous_countdown(self):
        self.trace[-1][4][0]["first"] = self.trace[-2][4][0]["first"]
        with self.assertRaisesRegex(ValueError, "continuous countdown"):
            align(self.trace, self.events, self.result)

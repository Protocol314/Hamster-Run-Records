"""Offline checks for steering calibration."""

import unittest

from evolution import evolve


class EvolutionTests(unittest.TestCase):
    def setUp(self):
        self.policy = {"lead": 0.4, "speed": 20.0, "extra": "unchanged"}
        self.move = {"travel": 3.5, "error": 0.28, "elapsed": 0.18}

    def test_overshoot_and_measured_speed(self):
        result = evolve(self.policy, [self.move] * 4)
        self.assertAlmostEqual(result["lead"], 0.54)
        self.assertAlmostEqual(result["speed"], 20.5)
        self.assertEqual(result["extra"], "unchanged")
        self.assertEqual(self.policy["lead"], 0.4)
        self.assertEqual(self.policy["speed"], 20.0)

    def test_one_undershoot_has_less_influence_than_a_full_batch(self):
        short = {"travel": 3.5, "error": -0.3, "elapsed": 0.17}
        one = evolve(self.policy, [short])
        many = evolve(self.policy, [short] * 4)
        for key in ("lead", "speed"):
            self.assertLess(many[key], one[key])
            self.assertLess(one[key], self.policy[key])

    def test_bad_samples_and_small_taps_are_ignored(self):
        bad = [
            {}, None,
            {**self.move, "error": float("nan")},
            {**self.move, "travel": float("inf")},
            {**self.move, "elapsed": 0},
            {**self.move, "travel": 0.15},
            {**self.move, "error": -4},
        ]
        for samples in ([], bad):
            result = evolve(self.policy, samples)
            self.assertEqual(result, self.policy)
            self.assertIsNot(result, self.policy)

    def test_outlier_does_not_change_median(self):
        outlier = {"travel": 3.5, "error": 2.0, "elapsed": 0.05}
        batch = [self.move] * 4
        self.assertEqual(evolve(self.policy, batch), evolve(self.policy, batch + [outlier]))

    def test_repeated_updates_remain_bounded(self):
        for error, elapsed, lead, speed in [(2, 0.1, 1.25, 26), (-2, 0.2, 0, 15)]:
            policy = self.policy
            moves = [{"travel": 3.5, "error": error, "elapsed": elapsed}] * 8
            for _ in range(12):
                policy = evolve(policy, moves)
            self.assertEqual(policy["lead"], lead)
            self.assertEqual(policy["speed"], speed)


if __name__ == "__main__":
    unittest.main()

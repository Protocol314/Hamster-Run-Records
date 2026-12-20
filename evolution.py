"""Calibrate arrow-key steering from settled movements in previous runs."""

from math import isfinite
from statistics import median


def _clip(value, low, high):
    return max(low, min(value, high))


def evolve(policy, samples):
    """Return a new policy. Distances are in metres and times are in seconds.

    Each error is measured along the direction of the key press, so a positive
    error means the hamster overshot and the key should be released earlier.
    """
    errors, speeds = [], []
    for sample in samples:
        try:
            error = float(sample["error"])
            travel = float(sample["travel"])
            elapsed = float(sample["elapsed"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not all(map(isfinite, (error, travel, elapsed))):
            continue
        # Very short taps are dominated by frame timing and release latency.
        if travel < 1.0 or elapsed < 0.04 or travel + error <= 0:
            continue
        errors.append(error)
        speeds.append((travel + error) / elapsed)

    updated = policy.copy()
    if not errors:
        return updated

    # Trust a batch of four or more moves more than a single observation.
    gain = min(0.5, len(errors) / 8)
    lead, speed = policy["lead"], policy["speed"]
    lead_step = _clip(median(errors), -0.5, 0.5)
    speed_step = _clip(median(speeds) - speed, -3.0, 3.0)
    updated["lead"] = _clip(lead + gain * lead_step, 0.0, 1.25)
    updated["speed"] = _clip(speed + gain * speed_step, 15.0, 26.0)
    return updated

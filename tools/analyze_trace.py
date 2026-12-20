"""Reconstruct the final right turn of the 315,779 m run, without the game."""

import argparse
import json
import math
from pathlib import Path
from typing import NamedTuple

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "315779"
HZ = 120
STEP = 21 / HZ
GAIN = 28 / HZ
LANE_TARGET = 3.15


class Fit(NamedTuple):
    rmse: float
    ticks: int
    phase: float
    round_up: bool


def final_turn(trace):
    """Select consecutive right commands with the same upcoming traffic row."""
    start = len(trace)
    for _, _, held, lane, rows in reversed(trace):
        if held != 1 or lane != 2 or not rows or rows[0]["free"] != [2]:
            break
        start -= 1
    segment = trace[start:]
    if len(segment) < 3:
        raise ValueError("Expected the final right turn with only the right lane open")
    # Closing speeds are constant here. The countdown to the same car is a
    # finer simulation clock than the integer distance counter.
    eta = [row[4][0]["first"] for row in segment]
    elapsed = [eta[0] - t for t in eta]
    if any(b <= a for a, b in zip(elapsed, elapsed[1:])):
        raise ValueError("The first vehicle changed or the countdown stopped")
    return segment, elapsed


def trajectory(x0, elapsed, ticks, phase, round_up):
    """Model a single right press followed by no net lateral input.

    The centered hamster is still settling at the first observation. Undo
    the renderer's interpolation between two steps with a zero target.
    """
    previous = x0 / (1 - phase * GAIN)
    positions = [previous, previous * (1 - GAIN)]
    times = [phase + t * HZ for t in elapsed]
    for step in range(1, math.floor(times[-1]) + 1):
        # One tick is 17.5 cm. Test both possible half-centimetre roundings.
        half_cm = 35 * min(step, ticks)
        target = ((half_cm + int(round_up)) // 2) / 100
        x = positions[-1]
        positions.append(x + GAIN * (target - x))
    result = []
    for t in times:
        i = math.floor(t)
        result.append(positions[i] + (t - i) * (positions[i + 1] - positions[i]))
    return result


def fit_presses(segment, elapsed):
    """Test every duration from zero to one complete 3.15 m command."""
    xs = [row[1] for row in segment]
    fits = []
    for ticks in range(round(LANE_TARGET / STEP) + 1):
        best = None
        for up in (False, True):
            for i in range(1000):
                predicted = trajectory(xs[0], elapsed, ticks, i / 1000, up)
                mse = sum((a - b) ** 2 for a, b in zip(predicted, xs)) / len(xs)
                candidate = Fit(math.sqrt(mse), ticks, i / 1000, up)
                if best is None or candidate < best:
                    best = candidate
        fits.append(best)
    return fits


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plot", action="store_true", help="Regenerate the chart in docs/315779")
    args = cli.parse_args()
    trace = json.loads((EVIDENCE / "trace.json").read_text(encoding="utf-8"))
    segment, elapsed = final_turn(trace)
    fits = fit_presses(segment, elapsed)
    best = min(fits)
    print(f"{segment[0][0]:,} to {segment[-1][0]:,} m, {len(segment)} samples, "
          f"{elapsed[-1] * 1000:.1f} ms of game time")
    print(f"Final x = {segment[-1][1]:.9f} m, requested x = {LANE_TARGET:.2f} m")
    print("Effective right ticks | Duration (ms) | Target (m) | RMSE (m)")
    for fit in fits:
        print(f"{fit.ticks:21} | {fit.ticks * 1000 / HZ:13.2f} | "
              f"{fit.ticks * STEP:10.3f} | {fit.rmse:.6g}")
    print(f"Best fit = {best.ticks} ticks, phase = {best.phase:.3f}, "
          f"half-centimetre ties rounded {'up' if best.round_up else 'down'}")
    print("This identifies effective motion. The trace contains no keyboard or focus events.")
    if args.plot:
        reference = trajectory(segment[0][1], elapsed, 18, best.phase, best.round_up)
        write_chart(elapsed, [row[1] for row in segment], reference)


def write_chart(elapsed, observed, reference):
    """Render the two curves as a self-contained SVG for the case study."""
    def points(xs):
        return " ".join(f"{70 + 1800 * t:.1f},{278 - 64 * x:.1f}" for t, x in zip(elapsed, xs))

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="950" height="348" viewBox="0 0 950 348" '
        'role="img" aria-labelledby="title desc">',
        '<title id="title">The final turn at 315,713 m</title>',
        '<desc id="desc">The observed position approaches 0.35 m. A modeled 150 ms hold '
        'approaches the right lane target at 3.15 m.</desc>',
        '<rect width="950" height="348" rx="12" fill="#f8fafc"/>',
        '<g font-family="Arial, sans-serif" font-size="15" fill="#46566e">',
        '<text x="24" y="32" font-weight="bold" font-size="18">Lateral position (m)</text>',
    ]
    for y in range(4):
        level = 278 - 64 * y
        svg.append(f'<path d="M70 {level}H745" stroke="#ced9e6"/>')
        svg.append(f'<text x="48" y="{level + 5}" text-anchor="end">{y}</text>')
    for ms in range(0, 376, 75):
        svg.append(f'<text x="{70 + 1.8 * ms}" y="302" text-anchor="middle">{ms}</text>')
    svg.append('<text x="408" y="332" text-anchor="middle">Game time since the right command (ms)</text>')
    for xs, label, color, dash in [(reference, "150 ms model", "#2167b1", "9 6"),
                                   (observed, "Recorded", "#a3410a", "none")]:
        y = 278 - 64 * xs[-1]
        svg.extend([
            f'<polyline points="{points(xs)}" fill="none" stroke="{color}" '
            f'stroke-dasharray="{dash}" stroke-width="4" stroke-linejoin="round"/>',
            f'<circle cx="745" cy="{y:.1f}" r="5" fill="{color}"/>',
            f'<text x="766" y="{y - 5:.1f}" fill="{color}" font-weight="bold">{label}</text>',
            f'<text x="766" y="{y + 17:.1f}" fill="{color}">{xs[-1]:.2f} m</text>',
        ])
    svg.append("</g></svg>")
    (EVIDENCE / "turn.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

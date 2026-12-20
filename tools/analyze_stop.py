"""Check both manual stops offline and model the 451,932 m run's final turn."""

import json
import math
from pathlib import Path

if __package__:
    from .analyze_trace import HZ, trajectory
else:
    from analyze_trace import HZ, trajectory

EVIDENCE = Path(__file__).resolve().parents[1] / "docs"


def load_run(score=451932):
    return tuple(json.loads((EVIDENCE / str(score) / f"{name}.json").read_text(encoding="utf-8"))
                 for name in ("trace", "events", "result"))


def locate_press(trace, events, result):
    """Locate the controller's release and the player's press by HUD distance."""
    event = events[-1]
    if not (event["trusted"] and event["type"] == "keydown" and event["code"] == "KeyA"):
        raise ValueError("Expected a final trusted A press")
    if result["reason"] != "collision" or result["score"] != trace[-1][0]:
        raise ValueError("Trace and collision result disagree")
    matches = [i for i, frame in enumerate(trace) if frame[0] == event["distance"]]
    if len(matches) != 1 or matches[0] == len(trace) - 1:
        raise ValueError("Cannot align the A press with the trace")
    start = matches[0]
    release = start
    while release and trace[release - 1][2] == 0:
        release -= 1
    if start - release < 2:
        raise ValueError("Need a neutral coast before the A press")
    if len(events) < 2:
        raise ValueError("Missing the controller's Left release")
    previous = events[-2]
    if (previous["code"] != "ArrowLeft" or previous["type"] != "keyup" or
            previous["trusted"] or previous["distance"] != trace[release][0]):
        raise ValueError("Expected the controller's Left release before the A press")
    for _, _, held, lane, rows in trace[release:]:
        upcoming = next((row for row in rows if row["last"] >= 0), None)
        if held != 0 or lane != 1 or not upcoming or upcoming["free"] != [1]:
            raise ValueError("Expected a neutral controller and only the center open")
    return release, start


def align(trace, events, result):
    """Estimate the interpolation phase for the 451,932 m run."""
    release, start = locate_press(trace, events, result)

    # Follow one approaching row at constant speed. Its countdown measures
    # simulation time. The event clock and the rounded HUD cannot do that.
    eta = [frame[4][0]["first"] for frame in trace[release:]]
    if any(not 0.5 < (a - b) * HZ < 1.5 for a, b in zip(eta, eta[1:])):
        raise ValueError("Expected one continuous countdown at about 120 Hz")

    # Fit the interpolation phase only on the coast, before any leftward motion.
    coast = trace[release:start + 1]
    times = [eta[0] - t for t in eta[:len(coast)]]

    def coast_error(phase):
        xs = trajectory(coast[0][1], times, 0, phase, False)
        return sum((x - row[1]) ** 2 for x, row in zip(xs, coast))

    initial = min((i / 1000 for i in range(1000)), key=coast_error)
    phase = (initial + times[-1] * HZ) % 1
    elapsed = [eta[start - release] - t for t in eta[start - release:]]
    return trace[start:], elapsed, phase


def predict(x0, elapsed, phase, ticks):
    """Mirror the right-turn model, rounding half-centimetres away from zero."""
    # Assume the collision frame shows the current physics position in full.
    # Sample the end of that interpolation interval without changing the trace.
    end = math.floor(phase + elapsed[-1] * HZ)
    times = elapsed[:-1] + [(end + 1 - phase) / HZ]
    return [-x for x in trajectory(-x0, times, ticks, phase, True)]


def main():
    # The nearest group changes in the longer trace. Use recorded positions
    # directly here because one countdown no longer spans the whole turn.
    trace, events, result = load_run(4083899)
    release, start = locate_press(trace, events, result)
    delay = events[-1]["ms"] - events[-2]["ms"]
    print(f'{result["score"]:,} m | Left released at {trace[release][0]:,} m, '
          f'A pressed at {trace[start][0]:,} m ({delay:.1f} ms later)')
    print(f'{len(trace) - start - 1} later samples, {trace[-1][0] - trace[start][0]} m '
          f'to collision, x = {trace[start][1]:+.3f} to {trace[-1][1]:+.3f} m')

    print("\n451,932 m | Single-group motion model")
    segment, elapsed, phase = align(*load_run())
    ticks = math.floor(phase + elapsed[-1] * HZ)
    observed = [frame[1] for frame in segment]
    print(f"Recorded A press at {segment[0][0]:,} m, final x = {observed[-1]:+.9f} m")
    print(f"{len(segment)-1} later samples, {elapsed[-1]*1000:.1f} ms of inferred game time, "
          f"estimated phase {phase:.3f}")
    for name, duration in [("Continuous left", ticks), ("Neutral", 0)]:
        xs = predict(observed[0], elapsed, phase, duration)
        errors = [a - b for a, b in zip(xs[1:], observed[1:])]
        rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
        print(f"{name} model ({duration} left ticks), final x = {xs[-1]:+.9f} m, "
              f"RMSE = {rmse:.6g} m")


if __name__ == "__main__":
    main()

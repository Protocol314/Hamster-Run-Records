# Why the last turn stopped at 0.35 m

[Project](../../README.md) · [한국어](ko.md) · [Screenshot](result.png) · [Result](result.json) · [Trace](trace.json)

The controller chose the only open lane in time. It then **continued to
report Right while the hamster stopped moving sideways**. Its position matches
two effective rightward updates, about 16.7 ms of input, followed by a fixed
lateral target. The controller had no check for a held key that stopped
producing motion.

![The observed position levels off at 0.35 m. An uninterrupted 150 ms command would approach 3.15 m.](turn.svg)

## What the last 46 samples show

The [90-frame trace](trace.json) stores each observation as
`[distance, x, held, lane, rows]`. Distance and lateral position are in metres.
The controller stores its intended key as −1, 0 or +1 and its target lane as
0, 1 or 2 from left to right. Each row reports the first and last predicted
vehicle arrivals in seconds and the lanes left open.

From sample 44 through 89, counting from zero, `held` stayed at +1 and
`lane` at 2. Only the right lane was open in the first row. At the decision
point, the nearest car was about 410 ms away. Its countdown fell by 374.9 ms
across the samples, in increments of 8.1–8.5 ms. These are **simulation
intervals**, inferred from the same approaching row at constant closing speed.
The trace contains no wall-clock timestamps.

| Distance | Game time from decision | Recorded x | Model with 150 ms of input |
| ---: | ---: | ---: | ---: |
| 315,713 m | 0 ms | −0.000016 m | −0.000016 m |
| 315,716 m | 16.4 ms | 0.080497 m | 0.080497 m |
| 315,730 m | 99.8 ms | 0.331133 m | 1.4746 m |
| 315,739 m | 150.0 ms | 0.346194 m | 2.5073 m |
| 315,779 m | 374.9 ms | 0.349997 m | 3.1495 m |

The forecast describes when a vehicle's centre reaches the player. The front
of the vehicle can make contact earlier. The comparison curve is a model
using the same starting position, not a second live run.

## Why two updates fit

The [game page](https://keifurukawafunnych.com/games/bakusou-hamster/) advances
the keyboard target at 21 m/s on a 120 Hz clock. Its [motion code](https://keifurukawafunnych.com/games/bakusou-hamster/core.js)
moves the hamster partway toward that target each step. The game target and
the controller's requested lane position are separate quantities.

- One effective tick advances the keyboard target by 21 / 120 = 0.175 m.
- Two ticks advance it by 0.35 m. A fixed target then leaves 23/30 of the
  distance still to travel after each step. This explains the gradual plateau.
- The requested 3.15 m needs 18 ticks, or 150 ms. The final gap to that
  position was 2.80 m, well above the controller's roughly 0.73 m release
  threshold for the observed cadence.

Run `python tools/analyze_trace.py` from the project root. The
[offline model](../../tools/analyze_trace.py) tests one continuous right
command of 0–18 ticks followed by neutral steering. It fits the unknown
fraction of a physics step at the first sample in increments of 0.001 and
tries both ways of rounding half-centimetres. It compares interpolated
positions with all 46 observations.

| Effective ticks | Position RMSE |
| ---: | ---: |
| 1 | 0.15461 m |
| **2** | **4.85 × 10⁻⁸ m** |
| 3 | 0.15099 m |
| 18 | 2.17838 m |

The winning fit has a phase of 0.596 and rounds half-centimetres down.
The small residual measures agreement within this model. It does not
identify which browser event interrupted the input. Use
`python tools/analyze_trace.py --plot` to regenerate the figure.

## Why steering did not recover

In the original controller, `steer()` sent key events on changes
of direction. The `held` field recorded the last requested direction. The
controller did not query the game's pressed-key set. With an unchanged
lane choice and a large distance still left to travel, it neither released
nor reissued Right through the normal steering path. The final unfinished
movement was never a settled calibration sample.

The updated [controller](../../browser/drive.js) checks lateral progress
while an arrow is held. The [offline test](../../tests/test_drive.js)
replays the recorded positions with a simulated loss of input after two
updates. It retries Right at 315,724 m and reaches the open lane in the
model. This does not establish what interrupted the original turn.

The original recording has no raw key, pointer, blur or visibility events.
A key release, opposing input or an input reset could produce indistinguishable
movement. A simple focus loss is especially uncertain because unlimited mode
already reissues a held key on blur. No specific user action or browser event
can be attributed from this run.

The [451,932 m follow-up](../451932/README.md) used [input diagnostics](../guide.md#diagnostics)
and ended when the player pressed A to investigate a gray screen.
The original 315,779 m screenshot shows a
submission error in the game UI. It documents the displayed distance only.
No leaderboard placement is claimed.

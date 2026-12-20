# 451,932 m · Manual stop

[Project](../../README.md) · [한국어](ko.md) · [Screenshot](result.png) · [Result](result.json) · [Final inputs](events.json) · [Last 90 samples](trace.json)

**The player pressed A to end the run and investigate a gray screen first
noticed around 400,000 m.** The game recorded a collision at 451,932 m.
The run ended under manual control, so this distance does not establish
how far the controller could have gone on its own.

![The result panel shows 451,932 m while the road, vehicles and hamster are missing from the gray background.](result.png)

## What continued after 400 km

The visible, muted run started with the [315,779 m calibration](../315779/result.json),
no distance limit and input diagnostics enabled. It lasted 47 min 41 s.
There were 3,039 steering attempts, 3,031 settled moves and zero recovery retries.

The player supplied the approximate onset distance. Using 400 km as a
reference point, the movement log shows similar activity on either side.

| Distance | Settled moves | Median key hold | Median absolute end error |
| --- | ---: | ---: | ---: |
| 390–400 km | 73 | 150 ms | 7.29 mm |
| 400–410 km | 72 | 150 ms | 6.92 mm |

The log contains 354 settled moves from 400 km up to the first recorded
A press. The [observer](../../browser/observe.js) reads the game's scene
objects and distance counter directly. It can still track vehicles and
steer when the player cannot see the road.

The screenshot shows the result panel over a flat gray background.
Neither mid-run images nor WebGL context events were recorded. The exact
onset and cause of the missing scene remain unknown.

The [4,083,899 m follow-up](../4083899/README.md) recorded no gray
screenshots or WebGL context losses. The player ended that run because
it had lasted nearly eight hours.

## How the run ended

| Distance | Input and observed movement |
| ---: | --- |
| 451,568–451,598 m | The first recorded A press lasted 176.1 ms. Automatic steering continued. |
| 451,859 m | The controller pressed Left to move from the right lane to the open center. |
| 451,886 m | The controller released Left at +0.698 m and coasted toward center. |
| 451,910 m | The player pressed A again, 144.6 ms after release. Position was +0.008 m. |
| 451,932 m | The last sampled position was −1.891 m, toward the occupied left lane. The game reported a collision. |

The [11 final events](events.json) distinguish browser-trusted A presses
from controller-generated arrows. Distances refer to the most recent
counter reading. No A release was recorded after the last press.
The controller remained neutral with the center as its target. Only that
lane was open in both approaching groups.

## Motion check

Run `python tools/analyze_stop.py` from the project root to compare the
14 position samples after the last A press. The [model](../../tools/analyze_stop.py)
uses the preceding coast to estimate interpolation, the nearest group's
countdown to estimate 116.6 ms of game time, and the full physics position
for the last sample.

| Input model | Final position | Root mean square error |
| --- | ---: | ---: |
| Left for 14 ticks | −1.890903 m | < 0.000001 m |
| Neutral | +0.000150 m | 0.972716 m |

The observed motion matches sustained left input. In the [earlier run](../315779/README.md),
the controller was still requesting Right when movement stalled at 0.35 m.

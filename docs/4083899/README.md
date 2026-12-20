# 4,083,899 m · Manual stop after nearly eight hours

[Project](../../README.md) · [한국어](ko.md) · [Result](result.json) · [Summary](summary.json) · [Final inputs](events.json) · [Last 90 samples](trace.json)

**The player decided the session had run long enough and pressed A to end it.**
The game recorded a collision 58 m later. The player supplied the reason for
stopping. The recorded distance leaves the controller's unaided limit unknown.

![The game shows 4,083,899 m with the hamster on a truck and the road still visible.](result.png)

## The last 58 metres

The controller targeted the center lane throughout the final 90 samples.
It had already released Left when the player pressed A. The next group
of vehicles occupied the left and right lanes.

| Distance | Position from center | What happened |
| ---: | ---: | --- |
| 4,083,785 m | +0.742 m | The controller released Left and coasted toward center. |
| 4,083,841 m | +0.030 m | The player pressed A, 327.4 ms after the release. |
| 4,083,844 m | −0.024 m | The hamster crossed into the left half of the road. |
| 4,083,899 m | −4.676 m | The last sample placed the hamster on the occupied left side. The game recorded a collision. |

The [last three input events](events.json) show the controller's Left press
and release followed by a browser-trusted A press. No A release was recorded
before logging ended. In all 39 subsequent samples the controller remained
neutral. Its target stayed at the open center lane.

Run `python tools/analyze_stop.py` from the project root to verify the
timing and positions. The nearest traffic group changed during this turn,
so the check follows the next approaching group in each sample.

## Display diagnostics

The earlier [451,932 m run](../451932/README.md) ended so the player could
investigate a gray screen. This time the road remained visible in the
[400,109 m screenshot](400109.jpg) and the [result screen](result.png).

| Coverage | WebGL samples | Screenshots | Context losses | Gray captures |
| --- | ---: | ---: | ---: | ---: |
| Full session | 54,040 | 1,176 | 0 | 0 |
| 350–450 km | 922 | 200 | 0 | 0 |

The [diagnostics](../guide.md#gray-screen-investigation) did not reproduce
the earlier symptom. Periodic captures can miss brief changes between images.
The cause of the earlier gray screen remains unknown.

## Run totals

The muted, unlimited run started from the [451,932 m calibration](../451932/result.json).
Over **7 h 56 min 5 s**, the controller made 27,423 steering attempts.
It recorded 27,380 settled moves, 26,321 calibration updates and zero
input recovery retries. The move totals exclude the player's final turn.

# Running and testing Hamster Run

[Project](../README.md) · [Long session](4083899/README.md) · [Gray screen](451932/README.md) · [Steering interruption](315779/README.md)

## Run modes

From the project root, install Playwright with `python -m pip install -r requirements.txt`.
Chrome is the default. Choose `--browser msedge` for an installed Edge browser.
For Playwright's Chromium, run `python -m playwright install chromium` first
and pass `--browser chromium`.

| Command | Behavior |
| --- | --- |
| `python run.py --runs 1 --goal 5000` | Run one muted attempt and release the keys at 5,000 m if reached. |
| `python run.py --baseline --runs 3 --goal 95000` | Start with short-range steering. Carry calibration into up to two predictive attempts. |
| `python run.py --visible --resume benchmark.json --until-crash --keep-open` | Watch one unlimited attempt. Close the window after inspecting the result. |
| `python run.py --visible --resume docs/315779/result.json --until-crash --diagnostics --keep-open` | Use the starting calibration and diagnostic settings of the 451,932 m run. |
| `python run.py --visible --resume docs/451932/result.json --until-crash --diagnostics --keep-open` | Use the starting calibration and graphics diagnostics of the 4,083,899 m run. |

By default the runner stops after reaching 95,000 m or making three attempts.
At a distance goal the player coasts until the game ends, so the score may be
higher. Unlimited mode stops at the first collision. The two options are
mutually exclusive. Use `--standings` for a single read-only screenshot of the
all-time standings after the session.

A visible game tab needs regular frames. Keep it on screen. Minimizing the
window can slow rendering. A distance-limited run stops on focus loss.
An unlimited run reissues any held arrow on blur. The controller sends events
to the game tab only. It never submits the score.

## Reading a run

Each attempt writes to `runs/<session>/<attempt>/`, ignored by Git.
Use `--resume` with a result or progress file to load just `policy.lead`
(metres of motion after release) and `policy.speed` (lateral metres per second).
The traffic pattern and the previous position are not restored.

| File | Contents |
| --- | --- |
| `progress.json` | Latest checkpoint, updated approximately every 2,500 m and at the end of steering |
| `result.json`, `result.png` | The displayed score, steering summary and a local screenshot |
| `moves.jsonl` | Settled steering samples with signed error, requested travel and key duration |
| `trace.json` | Last 90 observations in the [documented format](315779/README.md#what-the-last-46-samples-show) |
| `policy.json` | Calibration history for distance-limited attempts |
| `start.json`, `policy.jsonl` | Starting values and streamed updates for unlimited attempts |
| `events.json`, `recoveries.jsonl` | With diagnostics enabled, recent input events and any retries or confirmed recoveries |
| `webgl.jsonl`, `screenshots/` | With diagnostics enabled, renderer samples, context events and timestamped capture records linked to game screenshots |

Open `docs/index.html` locally to compare all three runs. The charts group
settled moves by the nearer requested distance, one lane (3.15 m) or two
(6.30 m). Lateral travel sums requested distance plus signed end error
for these moves. It excludes the unfinished motion after the last A press.
The traffic diagram covers the final 90 observations of each run.

### Diagnostics

Add `--diagnostics` to record the last 128 steering, focus and visibility
events in a local `events.json` file. This is off by default. Recording starts
with the run and stops when steering ends. Only the two horizontal arrows
and the game's A/D controls are considered. Text fields are excluded.

Each event includes elapsed browser milliseconds, the most recent distance,
visibility and the previous frame's intended key direction. The `trusted` flag
helps distinguish browser events from synthetic ones. An event reaching the
window does not prove that the game retained the key. Compare the events to
the position trace before attributing a failure. Keep personal logs local.

An unexpected arrow release or too little sideways movement while steering
can trigger up to three retries per move. The progress check expects 0.4 m
of lateral motion within roughly 60 ms of forward travel. A further 0.4 m in
the requested direction confirms recovery. The runner counts retries and
confirmed recoveries separately. It skips retried moves during calibration.

The game records a collision even when the player presses A to end a run.
The player stopped at [4,083,899 m](4083899/README.md) because the session
had run long enough and at [451,932 m](451932/README.md) to investigate
a gray screen. The latter run predates graphics diagnostics. The raw results
preserve the game's outcome. The analyses record the player's intent.

### Gray screen investigation

With `--diagnostics`, the runner samples the game's WebGL renderer about
twice a second. Each `sample` includes distance, elapsed browser milliseconds,
visibility, canvas and drawing buffer sizes, frame number and draw calls.
The `lost` field is null if the renderer is unavailable. The browser reports
`webglcontextlost`, `webglcontextrestored` and `webglcontextcreationerror`
separately, even when a loss and restoration occur between samples.

The first poll, context changes and distance checkpoints trigger game-tab
screenshots. The normal interval is 5 km or 30 seconds, whichever comes first.
From 350 to 450 km it is 500 m or 5 seconds. Each `capture` records the
distances before and after the screenshot, file name and duration, or an error.

Pillow samples the sky and road away from the inset and score panel.
`flatGray` flags a near-neutral median color when at least 95% of the sampled
pixels are within six levels of it in each RGB channel. Compare the last
normal image and first gray image with the surrounding context events and
frame counts. A gray screenshot alone cannot identify the cause.

## Development

- [run.py](../run.py) launches a fresh browser, batches observations and saves results.
- [browser/observe.js](../browser/observe.js) locates the hamster and cars.
  Updates to the game's Three.js objects can break this detection.
- [browser/drive.js](../browser/drive.js) predicts arrivals, evaluates routes
  and sends the arrow commands.
- [evolution.py](../evolution.py) updates steering parameters from bounded
  corrections to batch medians.

Run the [offline tests](../tests/) before submitting changes.

~~~sh
python -m unittest -v
node --check browser/observe.js
node --test tests/test_drive.js
~~~

The tests use archived traces and synthetic events. They never visit the game.
Run `python tools/analyze_stop.py` to check the final A input in both manual
stops. It reports the observed positions for the long session and models
the shorter run's final turn. Use `python tools/analyze_trace.py --plot` to
regenerate the earlier turn chart.

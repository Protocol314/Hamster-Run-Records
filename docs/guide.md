# Running and testing Hamster Run

[Project](../README.md) · [Collision analysis](315779/README.md)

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

The test suite reads a small [case archive](315779/) and uses synthetic
events. It never visits the game. Use `python tools/analyze_trace.py --plot`
to regenerate the chart after changes to the analysis.

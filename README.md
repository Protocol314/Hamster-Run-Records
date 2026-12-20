# Hamster-Run-Records

**[View the interactive run dashboard →](https://protocol314.github.io/Hamster-Run-Records/)**

[![Offline checks](https://github.com/Protocol314/Hamster-Run-Records/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Protocol314/Hamster-Run-Records/actions/workflows/checks.yml)
[![Manual stop at 4,083,899 m](https://img.shields.io/badge/Manual_stop-4%2C083%2C899_m-526CDB)](docs/4083899/README.md)
[![Controller only: 315,779 m](https://img.shields.io/badge/Controller_only-315%2C779_m-E76F2E)](docs/315779/README.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](#watch-a-run)
[![Playwright 1.58+](https://img.shields.io/badge/Playwright-1.58%2B-2E8540)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-526CDB)](LICENSE)

Achieving the Highest Score in the Hamster Run Game 🐹

A muted, arrow-key controller for [Street Racer Ham (走り屋ハム)](https://keifurukawafunnych.com/games/bakusou-hamster/).
It reads vehicle positions from Three.js scene objects, predicts gaps in
three lanes, and adjusts key-release timing from the error after each move.

**4,083,899 m · Manual stop after 7 h 56 min 5 s.** The player decided the
session had run long enough and pressed **A** at 4,083,841 m. The game
recorded a collision 58 m later. The controller's unaided limit remains unknown.

[Run analysis](docs/4083899/README.md) · [한국어 분석](docs/4083899/ko.md) · [Final inputs](docs/4083899/events.json) · [Diagnostics](docs/4083899/summary.json)

![The game shows 4,083,899 m after the player ended the session](docs/4083899/result.png)

**451,932 m · Gray screen investigation.** The player pressed A to stop
after the scene turned gray around 400 km. The subsequent 4,083,899 m run
recorded no WebGL context losses or gray frames in 1,176 screenshots.
[Analysis](docs/451932/README.md) · [한국어 분석](docs/451932/ko.md) · [Screenshot](docs/451932/result.png)

**315,779 m · Steering interruption.** In the earlier run, the last right
turn covered only 0.35 m of a 3.15 m lane change.
[Collision analysis](docs/315779/README.md) · [한국어 분석](docs/315779/ko.md) · [Screenshot](docs/315779/result.png)

These are **local, unranked results**. The controller never submits a score.
Please keep automated runs off the public leaderboard and follow the
[site rules](https://keifurukawafunnych.com/terms).

## Watch a run

Use Python 3.10+ and Google Chrome. From the project root, run the following
in a virtual environment.

~~~sh
python -m pip install -r requirements.txt
python run.py --visible --resume benchmark.json --until-crash --keep-open
~~~

This opens a fresh, muted browser window for one attempt. Keep the game tab
visible to avoid frame throttling. The window stays open after the collision.
The [starting calibration](benchmark.json) contains the earlier run's release
distance and lateral speed. The 95,000 m goal stored alongside them does
not limit this command. Traffic and browser timing vary between runs.

## How the controller improved

| Run | Steering strategy | Distance |
| --- | --- | ---: |
| Baseline | React within 210 ms of the first vehicle | 3,662 m |
| Distance target | Plan up to 2.6 s ahead, release the keys at 95,000 m | 95,059 m |
| Until collision | Resume the earlier calibration and keep steering | **315,779 m** |
| Manual stop to investigate a gray screen | Resume the 315,779 m calibration with input recovery and diagnostics enabled | **451,932 m** |
| Manual stop after nearly eight hours | Resume the 451,932 m calibration with WebGL monitoring and periodic screenshots | **4,083,899 m** |

The latest run produced 27,380 settled movements and 26,321 calibration updates.
The recovery check triggered zero retries.
The controller switched from short-range to predictive steering by configuration.
The two parameters it learns are how far the hamster coasts after key release
and how fast it moves sideways.

[Run options, logs and development guide](docs/guide.md)

## Verify offline

Use Python 3.10+ and Node.js 20+. Install the requirements above to include
the image and capture tests. These commands do not launch the game.

~~~sh
python tools/analyze_trace.py
python tools/analyze_stop.py
python -m unittest -v
node --test tests/test_drive.js
~~~

## Credits and license

The original controller and analysis code are available under the [MIT License](LICENSE).
[Street Racer Ham](https://keifurukawafunnych.com/games/bakusou-hamster/) is a game
by Kei Furukawa. The game, artwork and third-party material visible in the
screenshots remain the property of their respective creators.
This independent project includes no copy of the game.

# Hamster-Run-Records

**[View the interactive run dashboard →](https://protocol314.github.io/Hamster-Run-Records/)**

[![Offline checks](https://github.com/Protocol314/Hamster-Run-Records/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Protocol314/Hamster-Run-Records/actions/workflows/checks.yml)
[![Manual stop at 451,932 m](https://img.shields.io/badge/Manual_stop-451%2C932_m-526CDB)](docs/451932/README.md)
[![Controller only: 315,779 m](https://img.shields.io/badge/Controller_only-315%2C779_m-E76F2E)](docs/315779/README.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](#watch-a-run)
[![Playwright 1.58+](https://img.shields.io/badge/Playwright-1.58%2B-2E8540)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-526CDB)](LICENSE)

Achieving the Highest Score in the Hamster Run Game 🐹

A muted, arrow-key controller for [Street Racer Ham (走り屋ハム)](https://keifurukawafunnych.com/games/bakusou-hamster/).
It reads vehicle positions from Three.js scene objects, predicts gaps in
three lanes, and adjusts key-release timing from the error after each move.

**451,932 m · Manual stop.** The player noticed a gray screen around
400,000 m and pressed **A** to end the run and investigate. The last press
at 451,910 m steered the hamster left out of the open center lane.
The game recorded a collision 22 m later. The controller's unaided limit
remains unknown.

[Manual stop analysis](docs/451932/README.md) · [한국어 분석](docs/451932/ko.md) · [Final inputs](docs/451932/events.json)

![The 451,932 m result panel over a gray game scene](docs/451932/result.png)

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
| Manual stop | Resume the 315,779 m calibration with input recovery and diagnostics enabled | **451,932 m** |

The last run produced 3,031 settled movements and 2,852 calibration updates.
The recovery check triggered zero retries.
The controller switched from short-range to predictive steering by configuration.
The two parameters it learns are how far the hamster coasts after key release
and how fast it moves sideways.

[Run options, logs and development guide](docs/guide.md)

## Verify offline

Python's standard library and Node.js 20+ are sufficient for the analysis and
tests. These commands do not launch the game.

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
player-supplied screenshots remain the property of their respective creators.
This independent project includes no copy of the game.

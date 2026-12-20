# Hamster-Run-Records

Achieving the Highest Score in the Hamster Run Game 🐹

A muted, arrow-key controller for [Street Racer Ham (走り屋ハム)](https://keifurukawafunnych.com/games/bakusou-hamster/).
It reads vehicle positions from the rendered Three.js scene, predicts gaps in
three lanes, and adjusts key-release timing from the error after each move.

**315,779 m in one continuous run.** The controller made 2,079 steering
attempts before its first collision. The last turn moved the hamster only
0.35 m toward a target 3.15 m away.

[Run dashboard](docs/index.html) · [Collision analysis](docs/315779/README.md) · [한국어 분석](docs/315779/ko.md) · [Recorded data](docs/315779/trace.json)

![Street Racer Ham result showing 315,779 metres, with the hamster on the truck](docs/315779/result.png)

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

The last run produced 2,074 settled movements and 2,000 calibration updates.
The controller switched from short-range to predictive steering by configuration.
The two parameters it learns are how far the hamster coasts after key release
and how fast it moves sideways.

[Run options, logs and development guide](docs/guide.md)

## Verify offline

Python's standard library and Node.js 20+ are sufficient for the analysis and
tests. These commands do not launch the game.

~~~sh
python tools/analyze_trace.py
python -m unittest -v
node --test tests/test_drive.js
~~~

## Credits and license

The original controller and analysis code are available under the [MIT License](LICENSE).
[Street Racer Ham](https://keifurukawafunnych.com/games/bakusou-hamster/) is a game
by Kei Furukawa. The game, artwork and third-party material visible in the
player-supplied screenshot remain the property of their respective creators.
This independent project includes no copy of the game.

"""Run an unranked, muted driving session in a fresh browser profile."""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from diagnostics import GraphicsLog
from evolution import evolve

ROOT = Path(__file__).resolve().parent
BROWSER = ROOT / "browser"
GAME = "https://keifurukawafunnych.com/games/bakusou-hamster/"
INITIAL = {"lead": 0.4, "speed": 20.0}


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_policy(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))["policy"]
        lead, speed = float(data["lead"]), float(data["speed"])
        if 0 <= lead <= 1.25 and 15 <= speed <= 26:
            return dict(lead=lead, speed=speed)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        raise argparse.ArgumentTypeError(f"Invalid steering file: {exc}") from exc
    raise argparse.ArgumentTypeError("Steering parameters outside the supported range")


def play(page, folder, policy, goal, baseline, diagnostics=False):
    folder.mkdir(parents=True)
    graphics = GraphicsLog(folder) if diagnostics else None
    page.wait_for_function("() => window.readHighway()?.().distance === 0", timeout=10000)
    options = dict(policy=policy, goal=goal, baseline=baseline, diagnostics=diagnostics)
    page.evaluate("options => drive(options)", options)
    started = last_progress = time.monotonic()
    previous = -1
    checkpoint = 0
    history = [dict(distance=0, **policy)]
    if goal is None:
        save(folder / "start.json", dict(goal=None, policy=policy, diagnostics=diagnostics,
                                         started=datetime.now().isoformat()))
    while True:
        page.wait_for_timeout(500)
        status = page.evaluate("""() => {
            const { distance, moves, done, error, reason, samples, retries, resumed, recoveries } = window.pilot;
            const graphics = window.pilot.events ? window.readGraphics() : null;
            return { distance, moves, done, error, reason, retries, resumed, graphics,
                     samples: samples.splice(0), recoveries: recoveries.splice(0) };
        }""")
        if status["recoveries"]:
            with (folder / "recoveries.jsonl").open("a", encoding="utf-8") as f:
                for event in status["recoveries"]:
                    f.write(json.dumps(event) + "\n")
        if diagnostics and (status["done"] or status["distance"] >= checkpoint or status["recoveries"]):
            save(folder / "events.json", page.evaluate("window.pilot.events"))
        if graphics:
            graphics.observe(page, status["graphics"], status["done"])
        if status["error"]:
            raise RuntimeError(status["error"])
        distance = status["distance"]
        if distance != previous:
            previous, last_progress = distance, time.monotonic()
        if goal is not None and time.monotonic() - last_progress > 30:
            raise RuntimeError("Distance stopped updating")
        if status["samples"]:
            with (folder / "moves.jsonl").open("a", encoding="utf-8") as f:
                for sample in status["samples"]:
                    f.write(json.dumps(sample) + "\n")
            policy = evolve(policy, status["samples"])
            update = dict(distance=distance, **policy)
            if goal is None:
                with (folder / "policy.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(update) + "\n")
            else:
                history.append(update)
            page.evaluate("p => window.pilot.policy = p", policy)
        if distance >= checkpoint or status["done"]:
            print(f"{distance:6} m | {status['moves']:4} moves | lead {policy['lead']:.3f} m", flush=True)
            checkpoint += 2500
            save(folder / "progress.json", dict(distance=distance, moves=status["moves"], policy=policy,
                                                retries=status["retries"], resumed=status["resumed"],
                                                goal=goal, seconds=round(time.monotonic() - started, 2)))
        if status["done"]:
            break
    save(folder / "trace.json", page.evaluate("window.pilot.trace"))
    if goal is not None:
        save(folder / "policy.json", history)
    # At the target, release the keys and let traffic end the run naturally.
    page.locator("#result").wait_for(state="visible", timeout=30000)
    if graphics:
        graphics.observe(page, page.evaluate("window.readGraphics()"), done=True)
    score = page.locator("#rDist").evaluate('el => parseInt(el.textContent.replaceAll(",", ""), 10)')
    if not isinstance(score, int) or score < distance:
        raise RuntimeError(f"Inconsistent result. HUD {distance} m, result {score} m")
    result = dict(score=score, moves=status["moves"], baseline=baseline, goal=goal,
                  retries=status["retries"], resumed=status["resumed"],
                  reason=status["reason"], policy=policy)
    save(folder / "result.json", result)
    print(result, flush=True)
    page.screenshot(path=folder / "result.png")
    return result


def capture_standings(page, folder):
    """Open the read-only trophy view after the last attempt."""
    page.set_viewport_size({"width": 1120, "height": 720})
    page.locator("#rankBtn").click()
    page.locator("#tabAll").click()
    page.wait_for_function(r"""() => document.querySelector("#tabAll").classList.contains("on")
        && document.querySelector("#rkList").innerText.match(/[\d,]+m/g)?.length >= 10""",
        timeout=15000)
    page.screenshot(path=folder / "all-time.png")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    limit = cli.add_mutually_exclusive_group()
    limit.add_argument("--goal", type=int, default=95000, help="Release the keys at this distance in metres")
    limit.add_argument("--until-crash", action="store_true", help="Drive one run until the first collision")
    cli.add_argument("--runs", type=int, default=3, help="Maximum attempts, including the baseline")
    cli.add_argument("--baseline", action="store_true", help="Use short-range steering in the first run")
    cli.add_argument("--visible", action="store_true")
    cli.add_argument("--keep-open", action="store_true", help="Leave the visible result open until you close it")
    cli.add_argument("--browser", choices=["chrome", "msedge", "chromium"], default="chrome")
    cli.add_argument("--standings", action="store_true", help="Save the all-time leaderboard after the session")
    cli.add_argument("--diagnostics", action="store_true",
                     help="Record steering, focus, WebGL status and periodic game screenshots locally")
    cli.add_argument("--resume", type=lambda s: read_policy(Path(s)),
                     help="Load steering parameters from a previous result.json or progress.json")
    args = cli.parse_args()
    if min(args.runs, args.goal) < 1:
        cli.error("Runs and goal must be positive")
    if args.keep_open and not args.visible:
        cli.error("--keep-open requires --visible")
    if args.until_crash:
        args.goal = None
        args.runs = 1
    policy = args.resume or INITIAL
    folder = ROOT / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    print(folder, flush=True)
    with sync_playwright() as p:
        flags = ["--mute-audio", "--enable-gpu"]
        if args.visible:
            flags.append("--window-size=1280,800")
        browser = p.chromium.launch(channel=args.browser, headless=not args.visible, args=flags)
        try:
            size = {"no_viewport": True} if args.visible else {"viewport": {"width": 960, "height": 540}}
            page = browser.new_page(**size, locale="en-US")
            page.add_init_script(path=BROWSER / "observe.js")
            if args.diagnostics:
                page.add_init_script(path=BROWSER / "diagnostics.js")
            page.goto(GAME, wait_until="domcontentloaded")
            page.wait_for_function("window.BH_READY", timeout=45000)
            page.add_script_tag(path=BROWSER / "drive.js")
            for n in range(1, args.runs + 1):
                if n > 1:
                    page.locator("#again").click()
                    page.locator("#result").wait_for(state="hidden")
                result = play(page, folder / str(n), policy, args.goal, args.baseline and n == 1,
                              diagnostics=args.diagnostics)
                policy = result["policy"]
                if args.goal is None or result["score"] >= args.goal:
                    break
            if args.standings:
                capture_standings(page, folder)
            if args.keep_open and not page.is_closed():
                page.wait_for_event("close", timeout=0)
        finally:
            browser.close()


if __name__ == "__main__":
    main()

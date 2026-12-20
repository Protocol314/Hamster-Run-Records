"""Record renderer state and browser screenshots independently of steering."""

import json
import time
from io import BytesIO
from statistics import median


def scene_color(jpeg):
    """Sample sky and road, excluding the HUD, inset and result panel."""
    from PIL import Image

    with Image.open(BytesIO(jpeg)) as source:
        source.draft("RGB", (320, 180))
        image = source.convert("RGB")
        w, h = image.size
        pixels = [image.getpixel((w * x // 100, h * y // 100))
                  for y in range(15, 86, 5) for x in range(5, 66, 3)]
    rgb = [median(channel) for channel in zip(*pixels)]
    similar = sum(all(abs(a - b) <= 6 for a, b in zip(pixel, rgb)) for pixel in pixels)
    return dict(rgb=rgb, uniform=round(similar / len(pixels), 3),
                flatGray=similar >= 0.95 * len(pixels) and max(rgb) - min(rgb) <= 16)


class GraphicsLog:
    def __init__(self, folder):
        self.folder = folder
        (folder / "screenshots").mkdir(exist_ok=True)
        self.next_distance = self.next_time = 0
        self.last_lost = self.last_gray = None
        self.number = 0

    def write(self, record):
        with (self.folder / "webgl.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")

    def observe(self, page, sample, done=False):
        from playwright.sync_api import Error

        events = sample.pop("events")
        for event in events:
            self.write(event)
            print(f"{event['distance']:6} m | {event['type']} | WebGL lost={event['lost']}")
        distance = sample["distance"]
        changed = sample["lost"] != self.last_lost
        self.last_lost = sample["lost"]
        self.write({"type": "sample", **sample})
        if done and not events and not changed:
            return
        now = time.monotonic()
        if not events and not changed and distance < self.next_distance and now < self.next_time:
            return

        # The time fallback still fires if the distance counter freezes.
        step, seconds = (500, 5) if 350_000 <= distance < 450_000 else (5_000, 30)
        self.next_distance = (distance // step + 1) * step
        self.next_time = now + seconds
        self.number += 1
        name = f"screenshots/{self.number:05d}-{distance:09d}m.jpg"
        capture = {"type": "capture", "distance": distance, "ms": sample["ms"],
                   "lost": sample["lost"], "frame": sample.get("frame")}
        try:
            jpeg = page.screenshot(type="jpeg", quality=80, scale="css", timeout=2500)
            capture["endDistance"] = page.evaluate("window.pilot.distance")
            (self.folder / name).write_bytes(jpeg)
            capture["file"] = name
            capture.update(scene_color(jpeg))
            if capture["flatGray"] != self.last_gray:
                print(f"{distance:6} m | flatGray={capture['flatGray']} | {name}")
                if self.last_gray is not None or capture["flatGray"]:
                    self.next_time = now + 1
                self.last_gray = capture["flatGray"]
        except (Error, OSError) as exc:
            # A failed capture must not interrupt the in-page controller.
            capture["error"] = str(exc).splitlines()[0]
            self.next_time = now + 5
        capture["durationMs"] = round((time.monotonic() - now) * 1000)
        self.write(capture)

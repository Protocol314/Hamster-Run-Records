"""Check the archived images and capture scheduling without starting a browser."""

import json
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import Mock, patch

from diagnostics import GraphicsLog, scene_color

DOCS = Path(__file__).resolve().parents[1] / "docs"


@unittest.skipUnless(find_spec("PIL"), "Install Pillow to compare archived screenshots")
class GraphicsTests(unittest.TestCase):
    def test_archived_images(self):
        for path, expected in [
            ("315779/result.png", False),
            ("451932/result.png", True),
            ("4083899/400109.jpg", False),
            ("4083899/result.png", False),
        ]:
            with self.subTest(path=path):
                self.assertEqual(scene_color((DOCS / path).read_bytes())["flatGray"], expected)

    @unittest.skipUnless(find_spec("playwright"), "Install Playwright to test capture handling")
    @patch("diagnostics.time.monotonic", return_value=10)
    def test_capture_intervals_and_timeout(self, clock):
        with tempfile.TemporaryDirectory() as folder:
            log = GraphicsLog(Path(folder))
            page = Mock()
            page.screenshot.return_value = (DOCS / "315779" / "result.png").read_bytes()

            def poll(distance, lost=False):
                page.evaluate.return_value = distance
                log.observe(page, dict(distance=distance, ms=1000, lost=lost, events=[]))

            poll(349000)
            poll(349999)
            poll(350000)
            poll(350499)
            poll(350500)
            self.assertEqual(page.screenshot.call_count, 3)
            clock.return_value += 5
            poll(350500)
            page.screenshot.side_effect = TimeoutError("capture failed")
            poll(350510, lost=True)
            records = [json.loads(line) for line in (Path(folder) / "webgl.jsonl").read_text().splitlines()]
            shots = [r for r in records if r["type"] == "capture"]
            self.assertEqual([r["distance"] for r in shots], [349000, 350000, 350500, 350500, 350510])
            self.assertEqual(shots[-1]["error"], "capture failed")
            self.assertEqual(len(list((Path(folder) / "screenshots").glob("*.jpg"))), 4)

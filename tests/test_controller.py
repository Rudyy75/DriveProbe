import json
import math
import unittest

from driveprobe.cases import HEALTHY
from driveprobe.controller import replay
from driveprobe.handout import ROOT
from driveprobe.plant import Wheel
from driveprobe.pose import advance, heading_error_deg

CONFIG = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))


class ControllerTests(unittest.TestCase):
    def test_motion(self):
        for speeds, expected in [
            ((0.2, 0.2), (0.2, 0, 0)),
            ((-0.2, 0.2), (0, 0, 1)),
            ((0, 0.4), (0.2 * math.sin(1), 0.2 * (1 - math.cos(1)), 1)),
            ((0.4, 0), (0.2 * math.sin(1), -0.2 * (1 - math.cos(1)), -1)),
        ]:
            pose = (0, 0, 0)
            for _ in range(20):
                pose = advance(pose, speeds, CONFIG)
            for value, want in zip(pose, expected):
                self.assertAlmostEqual(value, want)
        self.assertAlmostEqual(heading_error_deg(math.radians(359), math.radians(1)), 2)

    def test_brake_and_reverse(self):
        wheels = Wheel(0.9, 0.05, 0.6, 0.2), Wheel()
        repair = dict(left=dict(gain=0.9, dead_zone=0.05, response=0.6),
                      right=dict(gain=1, dead_zone=0, response=0))
        requests = [(v, -v) for v in (0.1, 0.1, 0, 0, -0.1, 0)]
        rows = list(replay(wheels, repair, requests, CONFIG))
        self.assertLess(rows[2]["raw"][0], 0)
        self.assertEqual(rows[3]["raw"], (0, 0))
        for row in rows:
            for actual, target in zip(row["physical"], row["target"]):
                self.assertAlmostEqual(actual, target)

    def test_clipping_preserves_raw(self):
        extreme = dict(gain=0.8, dead_zone=0.1, response=0.7)
        requests = [(v, -v) for v in (0.1, 0.2, 0.3, 0.4, 0.45, 0.55)]
        row = list(replay(HEALTHY, dict(left=extreme, right=extreme), requests, CONFIG))[-1]
        self.assertGreater(row["raw"][0], 1)
        self.assertLess(row["raw"][1], -1)
        self.assertEqual(row["physical"], (1, -1))

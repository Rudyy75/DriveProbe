import json
import random
import unittest

from driveprobe.cases import B_TWINS, HEALTHY
from driveprobe.handout import ROOT
from driveprobe.plant import Wheel, recording


CONFIG = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))


class TwinTests(unittest.TestCase):
    def test_independent_measurement(self):
        for wheels, expected in zip((*B_TWINS, HEALTHY), (0.12, 0.24, 0.30)):
            trace = recording(wheels, [(0.3, 0.3)], CONFIG, "right")
            encoder = 0.3 if wheels == HEALTHY else 0.096
            self.assertEqual(trace["rows"][0], [0.05, 0.3, 0.3, 0.3, encoder, expected])

    def test_public_equivalence(self):
        rng = random.Random(42)
        for commands in (
            [(0.3, 0.3)] * 40 + [(0, 0)] * 20,
            [(-0.25, -0.25)] * 40 + [(-0.55, -0.55)] * 40,
            [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(120)],
        ):
            for side in (None, "left"):
                a, b = [recording(pair, commands, CONFIG, side) for pair in B_TWINS]
                self.assertEqual(set(a), {"columns", "rows"})
                self.assertEqual(json.dumps(a), json.dumps(b))
            for _, wheel in B_TWINS:
                previous = 0
                for x, y in wheel.run(u for _, u in commands):
                    previous = wheel.b * previous + (1 - wheel.b) * x
                    self.assertAlmostEqual(y, previous, places=14)

    def test_signed_dead_zone_and_reset(self):
        wheel = Wheel(gain=0.9, dead_zone=0.05, a=0.5)
        self.assertEqual(next(wheel.run([0.05])), (0, 0))
        for sign in (1, -1):
            self.assertAlmostEqual(next(wheel.run([sign * 0.25]))[0], sign * 0.09)

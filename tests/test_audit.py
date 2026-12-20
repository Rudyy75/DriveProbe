import json
import random
import unittest

from baselines.observed import act
from baselines.schedules import oracle
from driveprobe.cases import compound
from driveprobe.cli import settings
from driveprobe.env import Episode
from driveprobe.grade import grade
from driveprobe.plant import Wheel


class AuditTests(unittest.TestCase):
    def test_development_draws(self):
        rng = random.Random(0)
        cfg = settings("04")
        rejected = []
        for seed in range(100):
            ranges = ((0.12, 0.25), (0.48, 0.62), (0.90, 1), (0.02, 0.06))
            params = [round(rng.uniform(a, b), 4) for a, b in ranges]
            try:
                cases = compound(*params)
            except ValueError as exc:
                self.assertEqual(str(exc), "overlapping_first_tick")
                rejected.append(seed)
                continue
            for wheels in cases:
                env = Episode(wheels, cfg, seed)
                history = [env.reset()]
                for i in range(3):
                    raw = json.dumps(act(*history)).encode()
                    history.append(env.step(str(i), raw)[0])
                self.assertTrue(env.result["passed"])
                self.assertTrue(grade(wheels, oracle(wheels), cfg, seed)["passed"])
                for p in env.result["profiles"].values():
                    self.assertLess(max(p["peak_mps"]), 1.33e-8)
        self.assertEqual(len(rejected), 19)

    def test_single_point_fit(self):
        gain = Wheel(gain=0.9)
        zone = Wheel(dead_zone=0.08)
        for w in (gain, zone):
            self.assertAlmostEqual(next(w.run([0.8]))[0], 0.72)
        first, second = zone.run([0.8 / 0.9, 0.2 / 0.9])
        self.assertLess(abs(first[0] - 0.8), 0.01)
        self.assertGreater(abs(second[0] - 0.2), 0.01)

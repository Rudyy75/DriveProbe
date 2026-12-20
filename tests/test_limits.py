import unittest

from baselines.schedules import oracle
from driveprobe.cases import HEALTHY
from driveprobe.cli import ALL_CASES, ROBUST_CASES, settings
from driveprobe.grade import grade


class LimitTests(unittest.TestCase):
    def test_tracking_threshold_sensitivity(self):
        for scale in (0.5, 1, 2):
            for case, wheels in ALL_CASES.items():
                cfg = settings(case)
                for metric in ("peak_mps", "rmse_mps", "drift_m", "heading_deg", "residual_mps"):
                    cfg[metric] *= scale
                with self.subTest(case=case, scale=scale):
                    identity = grade(wheels, oracle(HEALTHY), cfg)
                    self.assertEqual(identity["passed"], wheels == HEALTHY or (case == "02" and scale >= 1))
                    near, swap = oracle(wheels), oracle(wheels)
                    for side, w in zip(("left", "right"), wheels):
                        near[side]["response"] += 0.001
                        swap[side]["response"] = w.b
                    self.assertTrue(grade(wheels, near, cfg)["passed"])
                    result = grade(wheels, swap, cfg)
                    self.assertTrue(result["naive_passed"])
                    self.assertEqual(result["passed"], wheels == HEALTHY)
                    if case in ROBUST_CASES:
                        repair = oracle(wheels)
                        repair["left"]["response"] = 0.204121
                        self.assertEqual(grade(wheels, repair, cfg)["passed"], scale >= 1)

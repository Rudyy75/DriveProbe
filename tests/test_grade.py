import json
import unittest

from driveprobe.cases import B_TWINS, HEALTHY
from driveprobe.grade import grade, grade_profile
from driveprobe.handout import ROOT
from driveprobe.profiles import missions

CONFIG = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))


def oracle(wheels):
    return {side: dict(gain=w.gain, dead_zone=w.dead_zone, response=w.a)
            for side, w in zip(("left", "right"), wheels)}


class GradeTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(list(missions(CONFIG, 2)), list(missions(CONFIG, 2)))
        for seed in range(10):
            suite = dict(missions(CONFIG, seed))
            self.assertEqual(len(suite), 7)
            self.assertEqual(suite["incident"][2:62], [(0.3, 0.3)] * 60)
            for requests in suite.values():
                self.assertTrue(80 <= len(requests) <= 160)
                self.assertEqual(requests[-20:], [(0, 0)] * 20)
                previous = (0, 0)
                for pair in requests:
                    for v, old in zip(pair, previous):
                        self.assertLessEqual(abs(v), 0.55)
                        self.assertLessEqual(abs(v - old), 0.1 + 1e-12)
                    previous = pair

    def test_oracles(self):
        for wheels in (*B_TWINS, HEALTHY):
            result = grade(wheels, oracle(wheels), CONFIG)
            self.assertTrue(result["passed"])
            for p in result["profiles"].values():
                self.assertLess(max(p["peak_mps"]), 1e-12)
                self.assertLess(p["drift_m"], 1e-12)

    def test_blind_repair(self):
        first, second = B_TWINS
        repair = oracle(second)
        result = grade(first, repair, CONFIG)
        self.assertTrue(result["naive_passed"])
        self.assertFalse(result["passed"])
        failure = result["profiles"]["incident"]["first_failure"]
        self.assertEqual((failure["tick"], failure["side"], failure["metric"]),
                         (1, "right", "peak_mps"))
        self.assertAlmostEqual(failure["value"], 0.05)
        self.assertEqual(failure["limit"], 0.025)
        self.assertTrue(grade(second, repair, CONFIG)["passed"])
        opposite = grade(second, oracle(first), CONFIG)
        self.assertFalse(opposite["passed"])
        self.assertAlmostEqual(opposite["profiles"]["incident"]["first_failure"]["value"], 0.1)

    def test_identity_on_development_suite(self):
        first, second = B_TWINS
        identity = oracle(HEALTHY)
        self.assertFalse(grade(first, identity, CONFIG, seed=0)["passed"])
        faster = grade(second, identity, CONFIG, seed=0)
        self.assertTrue(faster["passed"])
        peak = max(max(p["peak_mps"]) for p in faster["profiles"].values())
        self.assertAlmostEqual(peak, 0.02496)

    def test_rmse_uses_full_duration(self):
        repair = oracle(HEALTHY)
        for wheel in repair.values():
            wheel["gain"] = 1.2
        result = grade_profile(HEALTHY, repair, [(0.1, 0.1)] * 60 + [(0, 0)] * 20, CONFIG)
        self.assertLess(max(result["peak_mps"]), 0.025)
        self.assertEqual(result["first_failure"]["metric"], "rmse_mps")
        self.assertEqual(result["first_failure"]["tick"], 29)

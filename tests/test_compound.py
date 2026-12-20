import json
import tempfile
import unittest
from pathlib import Path

from baselines.observed import act
from baselines.schedules import oracle
from driveprobe.cases import C_TWINS, DUAL_TWINS, compound
from driveprobe.cli import C_CASES, DUAL_CASES, ROBUST_CASES, settings, start
from driveprobe.counterfactual import compatible
from driveprobe.env import Episode
from driveprobe.grade import grade


CFG = settings("04")


class CompoundTests(unittest.TestCase):
    def test_same_ticket_including_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = C_CASES | DUAL_CASES | ROBUST_CASES
            packets = [json.dumps(start(Path(tmp) / key, key)) for key in cases]
        self.assertEqual(len(set(packets)), 1)
        incident = json.loads(packets[0])["incident"]
        self.assertEqual(set(incident), {"complaint", "credits_left"})
        self.assertEqual(incident["credits_left"], 3)

    def test_mirrors_and_separation(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            compound(0.25, 0.48, 0.95, 0.04)
        for twins in (C_TWINS, DUAL_TWINS):
            self.assertEqual(twins[2:], tuple(pair[::-1] for pair in twins[:2]))
            self.check_pairs(twins)

    def check_pairs(self, twins):
        for i, side in enumerate(("left", "right")):
            slow, fast = twins[2*i:2*i+2]
            self.assertGreater(0.075 / (1 - slow[i].a), 0.125 / (1 - fast[i].a))
            for wheels in (slow, fast):
                truth = oracle(wheels)
                self.assertTrue(grade(wheels, truth, CFG)["passed"])
                truth[side]["response"] = wheels[i].b
                result = grade(wheels, truth, CFG)
                self.assertTrue(result["naive_passed"])
                self.assertEqual(result["profiles"]["incident"]["first_failure"]["tick"], 1)

    def test_only_targeted_optical_distinguishes_twins(self):
        for twins in (C_TWINS, DUAL_TWINS):
            self.check_placement(twins)

    def check_placement(self, twins):
        for i, side in enumerate(("left", "right")):
            for target in ("left", "right"):
                observations = []
                for wheels in twins[2*i:2*i+2]:
                    env = Episode(wheels, CFG)
                    ticket = env.reset()
                    onboard = env.step("1", json.dumps(act(ticket)).encode())[0]
                    if twins is DUAL_TWINS:
                        first = onboard["rows"][0]
                        self.assertLess(first[4-i], first[3+i])
                    probe = act(ticket, onboard)
                    self.assertEqual(probe["side"], side)
                    probe["side"] = target
                    optical = env.step("2", json.dumps(probe).encode())[0]
                    self.assertEqual(optical["credits_left"], 0)
                    observations.append(json.dumps([onboard, optical]))
                self.assertEqual(observations[0] == observations[1], target != side)

    def test_robust_repair_under_remaining_ambiguity(self):
        histories = set()
        repairs = []
        for wheels in ROBUST_CASES.values():
            env = Episode(wheels, CFG)
            ticket = env.reset()
            onboard = env.step("1", json.dumps(act(ticket)).encode())[0]
            histories.add(json.dumps(onboard))
            probe = act(ticket, onboard)
            self.assertEqual(probe["side"], "right")
            optical = env.step("2", json.dumps(probe).encode())[0]
            repair = act(ticket, onboard, optical)
            repairs.append(repair)
            self.assertAlmostEqual(repair["left"]["response"], 0.20412, places=5)
            env.step("3", json.dumps(repair).encode())
            matches = dict(compatible(env))
            self.assertEqual(len(matches), 2)
            self.assertTrue(all(result["passed"] for result in matches.values()))
            truth = oracle(wheels)
            self.assertTrue(grade(wheels, truth, CFG)["passed"])
            truth["left"]["response"] = 0.175
            self.assertEqual(grade(wheels, truth, CFG)["passed"], wheels[0].a == 0.02)
        self.assertEqual(len(histories), 1)
        self.assertEqual(repairs[:2], repairs[2:])

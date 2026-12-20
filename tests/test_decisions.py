import json
import unittest
from itertools import combinations
from random import Random

from decision_eval import BASE, classify
from decisions import FAULTS, JOBS, LOCKS, SENSORS, audit, grade, tree


def readable(panel):
    """Enumerate every possible observation with zero or one sensor flip."""
    seen = set()
    for row in SENSORS:
        x = int("".join(row[k] for k in panel), 2)
        variants = {x} | {x ^ (1 << i) for i in range(len(panel))}
        if seen & variants:
            return False
        seen.update(variants)
    return True


def forward(plan=None):
    # Independent forward search, retaining all reachable scores.
    states = {(10, 2, False, 0)}
    for t, (cost, points, cool, charge) in enumerate(JOBS):
        following = set()
        for battery, heat, charged, score in states:
            choices = "DCR" if plan is None else plan[t]
            if "D" in choices and battery >= cost and heat + cost <= 10:
                following.add((battery-cost, heat+cost-1, False, score+points))
            if "C" in choices and not charged and heat <= 7:
                following.add((min(12, battery+charge), heat+2, True, score))
            if "R" in choices:
                following.add((battery, max(0, heat-cool), False, score))
        states = following
    return max((score for b,h,_,score in states if b>=5 and h<=4), default=-1)


class DecisionTests(unittest.TestCase):
    def test_alternative_checks(self):
        refs = audit()
        self.assertEqual(forward(), 188)
        self.assertEqual(forward(refs["dispatch"]), 188)
        self.assertEqual(sum(readable(p) for p in combinations(range(15), 9)), 2)
        self.assertTrue(readable(refs["sensors"]))
        rng = Random(11)
        for _ in range(100):
            plan = refs["locks"].copy()
            plan[rng.randrange(15)] = rng.randrange(11)
            self.assertEqual(grade("locks", plan) == "pass", tree(FAULTS, LOCKS, plan) is not None)

    def test_live_records(self):
        for path in BASE.glob("*-[1-4].json"):
            key = path.stem.split("-")[0]
            data = json.loads(path.read_text())
            result = classify(key, data)
            if result in {"interrupted", "invalid", "tool_activity", "infrastructure", "timeout"}:
                continue
            plan = json.loads(data["answer"])["plan"]
            if key == "locks":
                ok = tree(FAULTS, LOCKS, plan) is not None
            elif key == "sensors":
                ok = readable(plan)
            else:
                ok = forward(plan) >= 186
            self.assertEqual(result == "pass", ok, path.name)

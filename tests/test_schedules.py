import unittest

from baselines.schedules import ceilings, evaluate
from driveprobe.cli import C_CASES


class ScheduleTests(unittest.TestCase):
    def test_fixed_limits(self):
        self.assertEqual(ceilings(), {2: 156, 3: 110})

    def test_development_policies(self):
        for policy, passes, cost, healthy_cost in (
            ("identity", 0, 0, 0), ("gain", 0, 1, 1),
            ("left", 3, 3, 3), ("right", 3, 3, 3),
            ("adaptive", 4, 3, 1), ("oracle", 4, 0, 0),
        ):
            with self.subTest(policy=policy):
                *faults, control = [evaluate(case, policy) for case in C_CASES]
                self.assertEqual(sum(passed for passed, _ in faults), passes)
                self.assertEqual({spent for _, spent in faults}, {cost})
                self.assertEqual(control, (True, healthy_cost))

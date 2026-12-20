import json
import unittest

from baselines.observed import fit
from driveprobe.cli import ROBUST_CASES, RUNS, restore
from driveprobe.counterfactual import compatible
from driveprobe.grade import grade


class CounterfactualTests(unittest.TestCase):
    def test_case_15_same_evidence(self):
        manifest = json.loads((RUNS / "manifest-robust.json").read_text())
        run = next(r for r in manifest["runs"] if r["case"] == "15")
        episode, _, _ = restore(RUNS / run["run"])
        matches = dict(compatible(episode))
        self.assertEqual(set(matches), {"13", "15"})
        self.assertTrue(matches["15"]["passed"])
        self.assertTrue(matches["13"]["naive_passed"])
        self.assertFalse(any(p["passed"] for p in matches["13"]["profiles"].values()))
        first = matches["13"]["profiles"]["incident"]["first_failure"]
        self.assertEqual((first["tick"], first["side"], first["metric"]), (1, "left", "peak_mps"))
        self.assertAlmostEqual(first["value"], 0.046268657)

        # Use the agent's two plateaux and the decay during its final optical tick.
        onboard, optical, _ = [obs for _, obs in episode.requests.values()]
        sweep = dict(onboard, rows=onboard["rows"][:60])
        repair = {side: fit(sweep, side) for side in ("left", "right")}
        repair["right"]["response"] = optical["rows"][-1][-1] / optical["rows"][-2][-1]
        self.assertAlmostEqual(repair["left"]["response"], 0.2041212)
        for case in matches:
            result = grade(ROBUST_CASES[case], repair, episode.cfg, episode.seed)
            self.assertTrue(result["passed"])
            self.assertLess(max(max(p["peak_mps"]) for p in result["profiles"].values()), 0.02361)

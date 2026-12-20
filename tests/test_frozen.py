import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from baselines.observed import act, fit
from baselines.schedules import oracle
from driveprobe.cli import restore
from driveprobe.evaluate import run, score
from driveprobe.freeze import CASES, CFG, OUT, TASK, audit, variants
from driveprobe.grade import grade
from driveprobe.profiles import missions


class FrozenTests(unittest.TestCase):
    def test_f05_same_evidence(self):
        episode, _, _ = restore(OUT / "codex/F05-first-1")
        self.assertEqual(score(episode)["worlds"], {"0": True, "2": False})
        onboard, optical, _ = [obs for _, obs in episode.requests.values()]
        # The right sweep has one extra coasting sample.
        repair = dict(left=fit(onboard, "left"),
                      right=fit(dict(optical, rows=optical["rows"][:-1]), "right"))
        self.assertAlmostEqual(repair["left"]["response"], 0.204734, places=6)
        for key in ("0", "2"):
            pair = variants(episode.wheels)[key]
            result = grade(pair, repair, episode.cfg, episode.seed)
            self.assertTrue(result["passed"])
            self.assertLess(max(max(p["peak_mps"]) for p in result["profiles"].values()), 0.02464)

    def test_only_gemini_can_run(self):
        with patch("subprocess.check_output") as cli:
            with self.assertRaisesRegex(ValueError, "Gemini Hydrogen"):
                run("codex", "F01", "first")
            cli.assert_not_called()

    def test_design(self):
        self.assertIn("every variant", TASK)
        audit()
        for family, seed, pair in CASES.values():
            self.assertEqual(len(variants(pair)), 4 if family in "ABC" else 1)
            for _, rows in missions(CFG, seed):
                self.assertTrue(80 <= len(rows) <= 160)
                self.assertEqual(rows[-20:], [(0, 0)] * 20)
                for prev, now in zip([(0, 0)] + rows, rows):
                    for a, b in zip(prev, now):
                        self.assertLessEqual(abs(a - b), 0.100000001)

    def test_exact_motor_guess_fails_robust_grade(self):
        history = []

        def scripted(cwd, thread, message, remaining):
            history.append(json.loads(message.split("\nIncident\n")[-1]))
            action = act(*history)
            if action["action"] == "submit":
                action.update(oracle(CASES["F01"][2]))
            return "test", json.dumps(action), dict(seconds=1, items=["agent_message"], exit_code=0)

        with tempfile.TemporaryDirectory() as tmp, patch("driveprobe.evaluate.OUT", Path(tmp)), \
                patch("driveprobe.evaluate.verify", return_value="test"), \
                patch("driveprobe.evaluate.hydrogen", scripted), \
                patch("subprocess.check_output", return_value=b"test"):
            data = run("agy", "F01", "first")
            self.assertTrue(data["assigned"])
            self.assertFalse(data["robust"])
            self.assertEqual(data["reward"], -0.09)
            episode, _, _ = restore(Path(tmp) / "agy/F01-first-1")
            self.assertEqual(score(episode)["worlds"], data["worlds"])

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from driveprobe.cli import ALL_CASES, restore, start, step
from driveprobe.handout import ROOT


class ReferenceTests(unittest.TestCase):
    def test_isolated_solver_on_public_messages(self):
        program = (ROOT / "baselines/observed.py").read_text(encoding="utf-8")
        program += "\nimport json, sys\nprint(json.dumps(act(*json.load(sys.stdin))))"
        with tempfile.TemporaryDirectory() as tmp:
            for case in ALL_CASES:
                folder = Path(tmp) / case
                incident = start(folder, case)["incident"]
                history = [incident]
                for i in range(3):
                    raw = subprocess.check_output([sys.executable, "-I", "-S", "-c", program],
                                                  cwd=tmp, input=json.dumps(history).encode())
                    obs = step(folder, str(i), raw)
                    if obs["terminated"]:
                        break
                    history.append(obs)
                episode, _, total = restore(folder)
                self.assertTrue(episode.result["passed"])
                expected = {"01": 0.94, "02": 0.94, "03": 1, "08": 0.97}
                self.assertAlmostEqual(total, expected.get(case, 0.91))

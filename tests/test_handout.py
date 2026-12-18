import json
import unittest

from driveprobe.handout import ROOT, render


class HandoutTests(unittest.TestCase):
    def test_public_copy_matches_config(self):
        settings = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))
        public = (ROOT / "public/task.md").read_text(encoding="utf-8")
        self.assertEqual(render(settings), public)
        self.assertEqual(render(dict(settings, seed="PRIVATE", answer="PRIVATE")), public)
        self.assertIn("peak speed error ≤0.017 m/s", render(dict(settings, peak_mps=0.017)))
        self.assertNotRegex(public.lower(), r"seed|twin|oracle|operator procedure|frozen|0\.096")

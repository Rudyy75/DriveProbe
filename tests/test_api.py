import json
import tempfile
import unittest
from pathlib import Path

from driveprobe.cli import start, step, restore
from driveprobe.env import commands
from driveprobe.handout import ROOT
from driveprobe.schema import parse, MAX_BYTES

CFG = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))
PROBE = b'{"action":"probe","stand":"optical","side":"right","profile":"step"}'
UNIT = b'{"gain":1,"dead_zone":0,"response":0}'
SUBMIT = b'{"action":"submit","left":' + UNIT + b',"right":' + UNIT + b'}'


class ApiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "one"
        self.packet = start(self.folder, "01")

    def send(self, key, raw):
        return step(self.folder, key, raw)

    def test_identical_packets_and_retry(self):
        self.assertEqual(self.packet, start(self.folder.parent / "two", "02"))
        obs = self.send("a", PROBE)
        self.assertEqual(obs["credits_left"], 0)
        self.assertEqual(obs, self.send("a", PROBE))
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.send("a", PROBE.replace(b"right", b"left"))
        rejected = self.send("b", PROBE)
        self.assertNotIn("rows", rejected)
        self.assertEqual(rejected["error"], "insufficient_credits")
        done = self.send("c", SUBMIT)
        self.assertEqual(done, dict(credits_left=0, submitted=True, terminated=True))
        self.assertEqual(done, self.send("c", SUBMIT))
        with self.assertRaisesRegex(ValueError, "closed"):
            self.send("d", SUBMIT)
        episode, count, reward = restore(self.folder)
        self.assertEqual(count, 4)
        self.assertEqual(reward, -0.06)
        self.assertFalse(episode.result["passed"])

    def test_invalid_and_lock(self):
        lock = self.folder / ".busy"
        lock.touch()
        with self.assertRaises(FileExistsError):
            self.send("1", PROBE)
        lock.unlink()
        error = self.send("1", b"{")
        self.assertEqual(error, self.send("1", b"{"))
        self.assertFalse(error["terminated"])
        self.assertTrue(self.send("2", b"!" * (MAX_BYTES + 1))["terminated"])
        self.assertIsNone(restore(self.folder)[0].result)

    def test_schema(self):
        custom = dict(action="probe", stand="onboard", profile="custom")
        invalid = [b'null', b'{"action":"submit","action":"probe"}',
                   PROBE.replace(b"optical", b"onboard"),
                   SUBMIT.replace(b'"gain":1', b'"gain":1,"gain":1')]
        for v in (b"true", b"NaN", b"Infinity", b"1e500", b"0.79", b"1.21"):
            invalid.append(SUBMIT.replace(b'"gain":1', b'"gain":' + v))
        for pairs in ([], [[1, 1]] * 121, [[True, 0]], [[0, -1.1]], [[0]]):
            invalid.append(json.dumps(dict(custom, commands=pairs)).encode())
        for raw in invalid:
            with self.assertRaises(ValueError):
                parse(raw, CFG)
        pairs = [[-1, 1]] * 120
        self.assertEqual(parse(json.dumps(dict(custom, commands=pairs)).encode(), CFG)["commands"], pairs)

    def test_standard_probes(self):
        for name, size, first, last in [
            ("step", 60, 0.3, 0), ("ramp", 51, 0, 0.5), ("sweep", 80, 0.25, 0.55),
            ("reverse", 80, -0.25, -0.55), ("coast", 80, 0.4, 0),
        ]:
            pairs = commands({"profile": name}, CFG)
            self.assertEqual((len(pairs), pairs[0], pairs[-1]), (size, (first, first), (last, last)))

    def test_repeated_onboard(self):
        raw = b'{"action":"probe","stand":"onboard","profile":"ramp"}'
        first = self.send("1", raw)
        second = self.send("2", raw)
        self.assertEqual(first["rows"], second["rows"])
        self.assertEqual((first["credits_left"], second["credits_left"]), (1, 0))

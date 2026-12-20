"""Replay robust pilot submissions on every cart consistent with the public logs."""

import json

from .cli import ROBUST_CASES, RUNS, restore
from .env import Episode


def compatible(episode, cases=ROBUST_CASES):
    if episode.result is None:
        raise ValueError("expected_submission")
    for case, wheels in cases.items():
        other = Episode(wheels, episode.cfg, episode.seed)
        for key, (raw, expected) in episode.requests.items():
            actual = other.step(key, raw)[0]
            if json.dumps(actual) != json.dumps(expected):
                break
        else:
            yield case, other.result


if __name__ == "__main__":
    for path in sorted(RUNS.glob("manifest-robust*.json")):
        for run in json.loads(path.read_text())["runs"]:
            if run["status"] != "submitted":
                continue
            episode, _, reward = restore(RUNS / run["run"])
            print(path.name, run["case"], run["run"], "reward", reward)
            matches = dict(compatible(episode))
            assert matches[run["case"]]["passed"] == run["passed"] and reward == run["reward"]
            for case, result in matches.items():
                profiles = result["profiles"]
                worst = max(profiles, key=lambda p: max(profiles[p]["peak_mps"]))
                print(" ", case, "pass" if result["passed"] else "fail",
                      "peak", worst, max(profiles[worst]["peak_mps"]),
                      "incident failure", profiles["incident"]["first_failure"])

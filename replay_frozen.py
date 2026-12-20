"""Offline verification. Write one CSV row per recorded attempt to stdout."""
import csv
import json
import sys
from hashlib import sha256

from driveprobe.cli import restore
from driveprobe.counterfactual import compatible
from driveprobe.evaluate import score
from driveprobe.freeze import CASES, CFG, OUT, TASK, variants, verify

DIGEST = "9174c75c5225fb388fbb54bc49943c923859b03ce07cdbccde1af0f79d617966"


def replay(path):
    folder = path.parent
    record = json.loads(path.read_text())
    case = record["case"]
    family, seed, wheels = CASES[case]
    episode, _, _ = restore(folder)
    events = [json.loads(s) for s in (folder / "events.jsonl").read_text().splitlines()]
    opening = events[0]["response"]
    prompt = TASK + "\nIncident\n" + json.dumps(opening["incident"])
    if record["phase"] == "provided":
        prompt += "\nThe following probes have already been run and charged. Use their results.\n"
        for e in events[1:]:
            if e["id"].startswith("provided"):
                prompt += e["action"] + "\n" + json.dumps(e["response"]) + "\n"
    if (record["freeze"] != DIGEST or episode.wheels != wheels or episode.seed != seed
            or episode.cfg != CFG or opening["task"] != TASK or family != record["family"]
            or sha256(prompt.encode()).hexdigest() != record["prompt_sha256"]):
        raise ValueError(f"Frozen input mismatch in {path}")
    row = dict(product=folder.parent.name, run=folder.name, family=family,
               status=record["status"], seconds=round(sum(t["seconds"] for t in record["turns"]), 3),
               credits=CFG["credits"] - episode.credits, optical="", assigned="", robust="", reward="",
               worlds="", worst_world="", profile="", peak_mps="", drift_m="", heading_deg="",
               residual_mps="", first_failure="", left_response="", right_response="")
    if episode.result is None:
        if record["status"] == "submitted":
            raise ValueError(f"Missing submission in {path}")
        return row
    computed = score(episode)
    if record["status"] != "submitted" or any(record[k] != v for k, v in computed.items()):
        raise ValueError(f"Frozen grade mismatch in {path}")
    row.update(computed)
    row["worlds"] = json.dumps(computed["worlds"])
    for e in events[1:]:
        if "rows" in e["response"]:
            row["optical"] = json.loads(e["action"]).get("side", row["optical"])
    repair = json.loads(events[-1]["action"])
    for side in ("left", "right"):
        row[side + "_response"] = repair[side]["response"]
    profiles = [(world, name, p) for world, grade in compatible(episode, variants(wheels))
                for name, p in grade["profiles"].items()]
    world, name, worst = max(profiles, key=lambda t: (not t[2]["passed"], max(t[2]["peak_mps"])))
    row.update(worst_world=world, profile=name, first_failure=json.dumps(worst["first_failure"]),
               peak_mps=max(max(p["peak_mps"]) for _, _, p in profiles),
               drift_m=max(p["drift_m"] for _, _, p in profiles),
               heading_deg=max(p["heading_deg"] for _, _, p in profiles),
               residual_mps=max(max(p["residual_mps"]) for _, _, p in profiles))
    return row


if __name__ == "__main__":
    if verify() != DIGEST:
        raise ValueError("Freeze digest mismatch")
    rows = [replay(p) for p in sorted(OUT.glob("*/*/result.json"))]
    if not rows:
        raise SystemExit("No attempts found")
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

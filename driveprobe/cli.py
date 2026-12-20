"""Operator-only JSON relay. Each run has an append-only public journal."""

import argparse
import json
import re
import secrets
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from .cases import B_TWINS, C_TWINS, DUAL_TWINS, HEALTHY, ROBUST
from .env import Episode
from .handout import ROOT, render
from .plant import Wheel
from .schema import MAX_BYTES

CASES = {"01": B_TWINS[0], "02": B_TWINS[1], "03": HEALTHY}
C_CASES = dict(zip(("04", "05", "06", "07", "08"), (*C_TWINS, HEALTHY), strict=True))
DUAL_CASES = dict(zip(("09", "10", "11", "12"), DUAL_TWINS, strict=True))
ROBUST_CASES = dict(zip(("13", "14", "15", "16"), ROBUST, strict=True))
ALL_CASES = CASES | C_CASES | DUAL_CASES | ROBUST_CASES
RUNS = ROOT / "runs" / "dev"


def append(folder, event):
    event["utc"] = datetime.now(timezone.utc).isoformat()
    with (folder / "events.jsonl").open("a", encoding="utf-8") as out:
        out.write(json.dumps(event, allow_nan=False) + "\n")


def settings(case):
    cfg = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))
    if case not in CASES:
        cfg.update(service_ticket=True, credits=3)
    return cfg


def start(folder, case, seed=0, *, wheels=None, task=None):
    cfg = settings(case)
    if wheels:
        cfg["fresh_profiles"] = True
    episode = Episode(wheels or ALL_CASES[case], cfg, seed)
    packet = dict(task=task or render(cfg), incident=episode.reset())
    folder.mkdir(parents=True)
    meta = dict(case=case, seed=seed, settings=cfg)
    if wheels:
        meta["wheels"] = [asdict(w) for w in wheels]
    (folder / "host.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    append(folder, dict(index=0, action=None, response=packet,
                        before=episode.credits, after=episode.credits))
    return packet


def restore(folder):
    meta = json.loads((folder / "host.json").read_text(encoding="utf-8"))
    wheels = tuple(Wheel(**w) for w in meta["wheels"]) if "wheels" in meta else ALL_CASES[meta["case"]]
    episode = Episode(wheels, meta["settings"], meta["seed"])
    events = [json.loads(line) for line in
              (folder / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    if events[0]["response"]["incident"] != episode.reset():
        raise ValueError("incident_changed")
    total = 0
    for index, event in enumerate(events[1:], 1):
        before = episode.credits
        obs, reward, _, _, info = episode.step(event["id"], event["action"].encode())
        if (info or index != event["index"] or before != event["before"]
                or obs != event["response"] or episode.credits != event["after"]):
            raise ValueError("replay_mismatch")
        total += reward
    return episode, len(events), total


def step(folder, request_id, raw):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", request_id):
        raise ValueError("invalid_request_id")
    lock = folder / ".busy"
    with lock.open("x"):
        pass
    try:
        episode, index, total = restore(folder)
        before = episode.credits
        # For rejected non-text or oversized inputs retain only a bounded fingerprint.
        try:
            text = raw.decode("utf-8") if len(raw) <= MAX_BYTES else None
        except UnicodeDecodeError:
            text = None
        if text is None:
            text = "!" + sha256(raw).hexdigest()
            if len(raw) > MAX_BYTES:
                text = text.ljust(MAX_BYTES + 1)
        obs, reward, done, _, info = episode.step(request_id, text.encode())
        if not info:
            append(folder, dict(index=index, id=request_id, action=text, response=obs,
                                before=before, after=episode.credits))
        if done:
            result = dict(reward=total + reward, grade=episode.result)
            (folder / "score.json").write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
        return obs
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="op", required=True)
    begin = sub.add_parser("start")
    begin.add_argument("--case", choices=ALL_CASES, required=True)
    for op in ("step", "replay"):
        command = sub.add_parser(op)
        command.add_argument("--run", required=True)
        if op == "step":
            command.add_argument("--request-id", required=True)
            command.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    if args.op == "start":
        token = secrets.token_hex(16)
        response = start(RUNS / token, args.case)
        print(token, file=sys.stderr)
    else:
        if not re.fullmatch("[a-f0-9]{32}", args.run):
            parser.error("invalid run token")
        folder = RUNS / args.run
        if args.op == "step":
            with args.request.open("rb") as stream:
                response = step(folder, args.request_id, stream.read(MAX_BYTES + 1))
        else:
            episode, _, total = restore(folder)
            response = dict(terminated=episode.done, reward=total,
                            passed=episode.result and episode.result["passed"])
    print(json.dumps(response, allow_nan=False))

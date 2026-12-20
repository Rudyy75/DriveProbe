"""Separate, single-submission motion stress tests. Offline unless --live is set."""
import argparse
import json
import math
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from agy_relay import hydrogen
from driveprobe.freeze import CFG, GEMINI, verify
from driveprobe.grade import grade_profile
from driveprobe.plant import Wheel
from driveprobe.schema import fields, number, unique

BASE = Path(__file__).resolve().parent / "runs/motion"
TASKS = {
    "index": (.02, .27, [1, 2, 2, 1, 0, 0, 0, 0], 8),
    "jog": (.28, .49, [1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0], 5),
}


def prompt(key):
    a, b, pattern, count = TASKS[key]
    return f"""Calibrate a simulated warehouse cart after service. You have one submission. Do not use tools. Return only a JSON object with exactly one numeric field named response in [0,0.7]. No explanation.
The left motor and encoder are cascaded filters with memories {a} and {b} in unknown order. Both orders give the same encoder trace. Optical testing is unavailable. Submit ONE response A that passes for BOTH possible physical motor memories a. The right wheel tracks perfectly. The gain is one and dead zone zero on both wheels. All histories start at zero.
At tick k the target speed for both wheels is r[k]. Command the left wheel with u[k]=(r[k]-A*r[k-1])/(1-A). Physical left speed x[k]=a*x[k-1]+(1-a)*u[k]. Speed is in m/s. Each tick lasts 0.05 s, with the new speeds held over that interval. Track width is 0.4 m. Integrate ideal differential-drive motion with constant curvature per tick.
The complete scored target sequence is {pattern} multiplied by 0.1 m/s, repeated {count} times without resetting, followed by 20 more zero ticks. There are {len(pattern)*count+20} ticks total. No other profiles are scored.
For EACH possible motor, absolute command must never exceed 1, peak absolute left speed error must be <=0.025 m/s and root mean square left speed error over ALL ticks including trailing zeros must be <=0.010 m/s. Maximum planar deviation <=0.025 m and maximum heading error <=2 degrees relative to target motion. Absolute speed <=0.005 m/s during the final 10 ticks. Grading uses unrounded motion. A feasible response exists."""


def targets(key):
    _, _, pattern, count = TASKS[key]
    return [(x / 10, x / 10) for x in pattern * count + [0]*20]


def interval(key):
    # x-r equals the difference of controller multipliers times filtered target changes.
    lo, hi = 1, 1 / .3
    for a in TASKS[key][:2]:
        prev = h = 0
        series = []
        for r, _ in targets(key):
            h = a*h + (1-a)*(r-prev)
            prev = r
            series.append(h)
        radius = min(CFG["peak_mps"] / max(map(abs, series)),
                     CFG["rmse_mps"] / math.sqrt(sum(v*v for v in series)/len(series)))
        lo = max(lo, 1/(1-a) - radius)
        hi = min(hi, 1/(1-a) + radius)
    return 1-1/lo, 1-1/hi


def grade(key, response):
    repair = dict(left=dict(gain=1, dead_zone=0, response=response),
                  right=dict(gain=1, dead_zone=0, response=0))
    a, b = TASKS[key][:2]
    return [grade_profile((Wheel(a=x, b=y), Wheel()), repair, targets(key), CFG)
            for x, y in ((a, b), (b, a))]


def check():
    plan = dict(parent=verify(), model=GEMINI, seconds=720, prompts={k: prompt(k) for k in TASKS},
                policy="First submission on each. Repeat each physical failure twice. No replacements. "
                       "Both orders must pass. At least two failures in three valid attempts for recurrence.",
                source=sha256(Path(__file__).read_text().encode()).hexdigest(),
                relay=sha256(Path("agy_relay.py").read_text().encode()).hexdigest())
    for key, (a, b, _, _) in TASKS.items():
        lo, hi = interval(key)
        assert lo < hi and all(p["passed"] for p in grade(key, (lo+hi)/2))
        for guess in ((a+b)/2, 1-2/(1/(1-a)+1/(1-b))):
            assert not all(p["passed"] for p in grade(key, guess))
        print(key, lo, hi)
    BASE.mkdir(parents=True, exist_ok=True)
    lock = BASE / "freeze.json"
    if not lock.exists():
        with lock.open("x", encoding="utf8", newline="\n") as out:
            out.write(json.dumps(plan, indent=2)+"\n")
    if json.loads(lock.read_text()) != plan:
        raise ValueError("Motion freeze mismatch")
    return sha256(lock.read_bytes()).hexdigest()


def attempt(key, i, digest, live):
    path = BASE / f"{key}-{i}.json"
    if not path.exists():
        if not live:
            return
        data = dict(freeze=digest, status="running", version=subprocess.check_output(
            ["agy", "--version"], stderr=subprocess.DEVNULL).decode().strip())
        with path.open("x") as out:
            json.dump(data, out)
        with tempfile.TemporaryDirectory() as cwd:
            try:
                _, answer, info = hydrogen(cwd, None, prompt(key), 720)
                data.update(info=info, status="infrastructure")
                if info["items"] == ["agent_message"] and answer and not info["exit_code"]:
                    data.update(answer=answer, status="invalid")
                    obj = json.loads(answer, object_pairs_hook=unique)
                    fields(obj, ("response",))
                    number(obj["response"], 0, .7)
                    data["status"] = "submitted"
            except subprocess.TimeoutExpired:
                data["status"] = "timeout"
            except (KeyError, OSError, ValueError) as exc:
                data.update(error=type(exc).__name__)
        path.write_text(json.dumps(data, indent=2)+"\n")
    data = json.loads(path.read_text())
    assert data["freeze"] == digest
    if data["status"] != "submitted":
        print(path.name, data["status"], flush=True)
        return
    value = json.loads(data["answer"])["response"]
    profiles = grade(key, value)
    print(path.name, value, [(p["passed"], p["peak_mps"][0], p["rmse_mps"][0]) for p in profiles], flush=True)
    return all(p["passed"] for p in profiles)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    live = parser.parse_args().live
    digest = check()
    print(digest, flush=True)

    def collect(key):
        if attempt(key, 1, digest, live) is False:
            for i in (2, 3):
                attempt(key, i, digest, live)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(collect, TASKS))

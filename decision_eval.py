"""Offline by default. Only --live sends public task text to Gemini Hydrogen."""
import argparse
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from agy_relay import hydrogen
from decisions import PROMPTS, audit, grade, prompt
from driveprobe.freeze import GEMINI
from driveprobe.schema import fields, unique

BASE = Path(__file__).resolve().parent / "runs/decisions"


def freeze():
    refs = audit()
    spec = dict(model=GEMINI, seconds=720, prompts={k: prompt(k) for k in PROMPTS},
                rule="Three fresh sessions per task. At least two semantic failures in three valid plans "
                     "for recurrence. One extra attempt per task for an unusable session. Preserve every attempt. "
                     "Invalid output, tool activity, transport errors and timeouts are not semantic failures.",
                reference=refs, source={p: sha256(Path(p).read_text(encoding="utf8").encode()).hexdigest()
                for p in ("decisions.py","decision_eval.py","agy_relay.py","driveprobe/evaluate.py","driveprobe/schema.py")})
    BASE.mkdir(parents=True, exist_ok=True)
    path = BASE / "freeze.json"
    if not path.exists():
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(spec, indent=2)+"\n")
    if json.loads(path.read_text()) != spec:
        raise ValueError("Freeze changed")
    return sha256(path.read_bytes()).hexdigest()


def classify(key, data):
    if "answer" not in data:
        return data.get("status", "interrupted")
    try:
        obj = json.loads(data["answer"], object_pairs_hook=unique)
        fields(obj, ("plan",))
        return grade(key, obj["plan"])
    except (ValueError, RecursionError):
        return "invalid"


def collect(key, i, digest, live):
    path = BASE / f"{key}-{i}.json"
    if not path.exists():
        if not live:
            return None
        data = dict(freeze=digest, start=datetime.now(timezone.utc).isoformat(),
                    version=subprocess.check_output(["agy","--version"],stderr=subprocess.DEVNULL).decode().strip())
        with path.open("x") as f:
            json.dump(data, f)
        with tempfile.TemporaryDirectory() as cwd:
            try:
                thread, answer, info = hydrogen(cwd, None, prompt(key), 720)
                data["info"] = info
                unexpected = set(info["items"]) - {"agent_message", "error_message"}
                if unexpected:
                    data["status"] = "tool_activity"
                elif thread and answer and not info["exit_code"] and info.get("model")==GEMINI:
                    data["answer"] = answer
                else:
                    data["status"] = "infrastructure"
            except subprocess.TimeoutExpired:
                data["status"] = "timeout"
            except (KeyError, OSError, ValueError) as exc:
                data.update(status="infrastructure", error=type(exc).__name__)
        data["result"] = classify(key, data)
        path.write_text(json.dumps(data, indent=2)+"\n")
    data = json.loads(path.read_text())
    result = classify(key, data)
    if data["freeze"] != digest or data.get("result", "interrupted") != result:
        raise ValueError(path)
    print(path.name, result, flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    live = parser.parse_args().live
    digest = freeze()
    print(digest, flush=True)
    bad = {None, "tool_activity", "timeout", "invalid", "infrastructure", "interrupted"}
    with ThreadPoolExecutor(3) as pool:
        for i in range(1,5):
            todo = [k for k in PROMPTS if i<4 or any(classify(k,json.loads(p.read_text())) in bad
                    for p in BASE.glob(f"{k}-[123].json"))]
            list(pool.map(lambda k: collect(k, i, digest, live), todo))

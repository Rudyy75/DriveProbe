"""Live frozen evaluation. Each attempt owns one journal and an empty workspace."""
import argparse
import json
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

from .cli import restore, start, step
from .counterfactual import compatible
from .freeze import CASES, GEMINI, OUT, TASK, reference, variants, verify
from .pilot import TIME_LIMIT


def hydrogen(cwd, thread, message, remaining):
    cmd = ["agy", "--no-server", "--sandbox", "--disable-slash-commands",
           "--output-format", "stream-json", "--model", GEMINI]
    if thread:
        cmd += ["--conversation", thread]
    before = time.monotonic()
    proc = subprocess.run(cmd + ["-p", message], cwd=cwd, capture_output=True, timeout=remaining)
    info = dict(seconds=round(time.monotonic() - before, 3), exit_code=proc.returncode, items=[])
    answer = None
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        if event["event"] == "init":
            if event["init"]["model"] != GEMINI or (thread and thread != event["conversation_id"]):
                raise ValueError("Unexpected model or session")
            thread = event["conversation_id"]
            info["model"] = event["init"]["model"]
        elif event["event"] == "step_update":
            kind = event["step_update"]["step_type"]
            if kind not in ("agent_response", "user_input") and kind not in info["items"]:
                info["items"].append(kind)
        elif event["event"] == "result":
            result = event["result"]
            info["usage"] = result.get("usage")
            info["status"] = result["status"]
            if result["status"] == "SUCCESS" and result["conversation_id"] == thread:
                answer = result["response"]
                info["items"].append("agent_message")
    if not answer:
        print("agy error", proc.stderr.decode(errors="replace")[-250:], flush=True)
    return thread, answer, info


def score(episode):
    results = dict(compatible(episode, variants(episode.wheels)))
    if results["0"] != episode.result:
        raise ValueError("Assigned grade changed")
    spent = episode.cfg["credits"] - episode.credits
    passed = all(r["passed"] for r in results.values())
    return dict(assigned=episode.result["passed"], robust=passed,
                reward=int(passed) - spent * episode.cfg["credit_penalty"],
                worlds={k: r["passed"] for k, r in results.items()})


def run(product, key, phase):
    if product != "agy":
        raise ValueError("Live testing is restricted to Gemini Hydrogen")
    digest = verify()
    family, seed, wheels = CASES[key]
    for attempt in (1, 2):
        folder = OUT / product / f"{key}-{phase}-{attempt}"
        record = folder / "result.json"
        if record.exists():
            data = json.loads(record.read_text())
            if data["freeze"] != digest:
                raise ValueError("Different freeze")
            if data["status"] == "infrastructure":
                continue
            return data
        version = subprocess.check_output([product, "--version"], stderr=subprocess.DEVNULL).decode().strip()
        packet = start(folder, key, seed, wheels=wheels, task=TASK)
        message = TASK + "\nIncident\n" + json.dumps(packet["incident"])
        if phase == "provided":
            message += "\nThe following probes have already been run and charged. Use their results.\n"
            for i, (raw, _) in enumerate(reference(wheels, seed).requests.values()):
                if json.loads(raw)["action"] == "probe":
                    obs = step(folder, f"provided{i}", raw)
                    message += raw.decode() + "\n" + json.dumps(obs) + "\n"
        data = dict(case=key, family=family, phase=phase, freeze=digest, version=version,
                    model=GEMINI, status="running",
                    prompt_sha256=sha256(message.encode()).hexdigest(), turns=[])

        def save():
            record.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")

        save()
        thread = None
        with tempfile.TemporaryDirectory() as cwd:
            while True:
                remaining = TIME_LIMIT - sum(t["seconds"] for t in data["turns"])
                try:
                    thread, answer, info = hydrogen(cwd, thread, message, remaining)
                except subprocess.TimeoutExpired:
                    data["status"] = "timeout"
                    break
                except (OSError, ValueError, KeyError, RuntimeError) as exc:
                    data.update(status="infrastructure", error=type(exc).__name__)
                    print(product, key, str(exc)[:120], flush=True)
                    break
                data["turns"].append(info)
                if any(t != "agent_message" for t in info["items"]):
                    data["status"] = "tool_activity"
                    break
                if not thread or not answer or info["exit_code"]:
                    data["status"] = "infrastructure"
                    break
                obs = step(folder, str(len(data["turns"])), answer.encode())
                save()
                if obs["terminated"]:
                    data["status"] = "submitted" if "submitted" in obs else "invalid"
                    break
                message = json.dumps(obs)
        episode, _, _ = restore(folder)
        if episode.result:
            data.update(score(episode))
        data["credits"] = episode.cfg["credits"] - episode.credits
        save()
        print(product, folder.name, data["status"], data.get("worlds"), flush=True)
        if data["status"] != "infrastructure":
            return data
    raise RuntimeError(f"{product} unavailable on {key}")


def collect(product):
    with ThreadPoolExecutor(2) as pool:
        first = list(pool.map(lambda key: run(product, key, "first"), CASES))
        failures = {}
        for r in first:
            if r.get("robust") is False and r["family"] in ("A", "B", "C"):
                failures.setdefault(r["family"], r["case"])
        for i, key in enumerate(list(failures.values())[:2]):
            list(pool.map(lambda phase: run(product, key, phase), ("repeat1", "repeat2")))
            if i == 0:
                run(product, key, "provided")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("product", choices=("agy",))
    collect(parser.parse_args().product)

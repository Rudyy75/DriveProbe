"""Run the three development episodes via Codex CLI. Uses signed-in model quota."""

import json
import secrets
import subprocess
import tempfile
import time
from hashlib import sha256

from .cli import CASES, RUNS, restore, start, step

MODEL = "gpt-6.3-astra"
EFFORT = "high"
TIME_LIMIT = 720
DISABLED = ("shell_tool", "apps", "computer_use", "plugins", "hooks", "view_image",
            "image_generation", "memories", "multi_agent", "multi_agent_v2")


def turn(cwd, thread, message, remaining):
    cmd = ["codex", "exec", "--sandbox", "read-only"]
    if thread:
        cmd.append("resume")
    cmd.extend(["--ignore-user-config", "--skip-git-repo-check", "--json", "-m", MODEL,
                "-c", "model_reasoning_effort=" + EFFORT, "-c", 'web_search="disabled"',
                "-c", 'sandbox_mode="read-only"'])
    for feature in DISABLED:
        cmd.extend(["--disable", feature])
    if thread:
        cmd.append(thread)
    cmd.append("-")
    before = time.monotonic()
    proc = subprocess.run(cmd, cwd=cwd, input=message.encode(), capture_output=True, timeout=remaining)
    info = dict(seconds=round(time.monotonic() - before, 3), exit_code=proc.returncode,
                items=[], usage=None)
    answer = None
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "thread.started":
            if thread and thread != event["thread_id"]:
                raise RuntimeError("Unexpected session change")
            thread = event["thread_id"]
        elif event["type"] == "item.completed":
            item = event["item"]
            if item["type"] == "reasoning":
                continue
            info["items"].append(item["type"])
            if item["type"] == "agent_message":
                answer = item["text"]
        elif event["type"] == "turn.completed":
            info["usage"] = event.get("usage")
        elif event["type"] == "turn.failed":
            print("CLI failure:", event.get("error", {}).get("message", "")[:250])
    if proc.returncode:
        print(proc.stderr.decode(errors="replace")[-400:])
    return thread, answer, info


def main():
    version = subprocess.check_output(["codex", "--version"], stderr=subprocess.DEVNULL).decode().strip()
    manifest = RUNS / "manifest.json"
    RUNS.mkdir(parents=True, exist_ok=True)
    data = dict(split="dev", model=MODEL, effort=EFFORT, product=version,
                limit_seconds=TIME_LIMIT, disabled=DISABLED, assignments=list(CASES), runs=[])
    if manifest.exists():
        data = json.loads(manifest.read_text())
        if (data["model"], data["effort"], data["product"]) != (MODEL, EFFORT, version):
            raise RuntimeError("Pilot configuration changed")

    def save():
        manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    for case in CASES:
        if any(r["case"] == case and r["status"] != "infrastructure" for r in data["runs"]):
            continue
        token = secrets.token_hex(16)
        folder = RUNS / token
        packet = start(folder, case)
        message = packet["task"] + "\nIncident\n" + json.dumps(packet["incident"])
        run = dict(case=case, run=token, prompt_sha256=sha256(message.encode()).hexdigest(),
                   status="running", turns=[])
        data["runs"].append(run)
        save()
        thread = None
        with tempfile.TemporaryDirectory() as cwd:
            while True:
                remaining = TIME_LIMIT - sum(t["seconds"] for t in run["turns"])
                try:
                    thread, answer, info = turn(cwd, thread, message, remaining)
                except subprocess.TimeoutExpired:
                    run["status"] = "timeout"
                    break
                run["turns"].append(info)
                if not thread or answer is None or info["exit_code"]:
                    run["status"] = "infrastructure"
                    break
                if any(item != "agent_message" for item in info["items"]):
                    run["status"] = "tool_activity"
                    break
                response = step(folder, str(len(run["turns"])), answer.encode())
                save()
                if response["terminated"]:
                    run["status"] = "submitted" if "submitted" in response else "invalid"
                    break
                message = json.dumps(response)
        episode, _, reward = restore(folder)
        run.update(credits_spent=episode.cfg["credits"] - episode.credits, reward=reward,
                   passed=episode.result and episode.result["passed"])
        save()
        print(case, token, run["status"], run["passed"], flush=True)
        if run["status"] in ("infrastructure", "tool_activity"):
            raise SystemExit(1)


if __name__ == "__main__":
    main()

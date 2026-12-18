"""Run python -m driveprobe.handout to refresh the public task."""

import json
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]


def render(settings):
    template = Path(__file__).with_name("task.md.in").read_text(encoding="utf-8")
    return Template(template).substitute(settings)


if __name__ == "__main__":
    settings = json.loads((ROOT / "config/pilot.json").read_text(encoding="utf-8"))
    (ROOT / "public").mkdir(exist_ok=True)
    (ROOT / "public/task.md").write_text(render(settings), encoding="utf-8", newline="\n")

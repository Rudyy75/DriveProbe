"""Create and verify the pre-run commitment for the uncertainty evaluation."""
import json
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import product

from baselines.observed import act
from baselines.schedules import oracle
from .cli import ROOT, settings
from .counterfactual import compatible
from .env import Episode
from .grade import grade
from .handout import render
from .pilot import EFFORT, MODEL, TIME_LIMIT
from .plant import Wheel

OUT = ROOT / "runs/frozen"
LOCK = OUT / "freeze.json"
GEMINI = "gemini-4-hydrogen-high"
CFG = dict(settings("frozen"), fresh_profiles=True)
TASK = render(CFG).replace("You may use local calculations.", "Use only the messages here. Do not invoke any tools.").replace(
    "The reward is 1 for passing all profiles, otherwise 0,",
    "For a pass, one submission must pass all profiles on the actual cart AND every variant "
    "obtained by independently swapping motor and encoder memories on either or both wheels "
    "that would give exactly the same rounded observations for your chosen probes. "
    "All other parameters stay fixed. A passing solution exists within budget. "
    "The reward is 1 for a pass, otherwise 0,")
POLICY = ("Use first assignments in listed order per product, up to two concurrent sessions per product. "
          "Score every compatible swap. Report assigned grade separately. Exclude infrastructure and "
          "tool activity from valid submissions. Preserve all attempts. Replace infrastructure at most once. "
          "For each product repeat the first submitted robust failure in each of the first two distinct "
          "failing challenge families twice. Recurrence means at least two failures in three valid attempts "
          "on the same assignment. Separately supply the reference probes at cost on the first failure. "
          "No retries for timeouts, invalid actions or valid scores.")

# Each pair changes only the uninstrumented motor. All four assignments are possible at reset.
A = Wheel(.9376, .0437, .011, .335), Wheel(.9783, .0239, .619, .346)
B = Wheel(.9143, .0538, .055, .479), Wheel(.9671, .0326, .466, .577)
C = Wheel(.9887, .0257, .414, .18), Wheel(.9217, .0472, .332, .611)


def swap(w):
    return replace(w, a=w.b, b=w.a)


CASES = {
    "F01": ("B", 7412, B),
    "F02": ("A", 3581, (swap(A[0]), A[1])),
    "F03": ("static", 9162, (Wheel(.9537, .0581), Wheel())),
    "F04": ("C", 5237, C),
    "F05": ("A", 3581, A),
    "F06": ("healthy", 6379, (Wheel(), Wheel())),
    "F07": ("B", 7412, (B[0], swap(B[1]))),
    "F08": ("C", 5237, (swap(C[0]), C[1])),
}


def variants(wheels):
    return {str(i): pair for i, pair in enumerate(dict.fromkeys(
        product(*[(w, swap(w)) for w in wheels])))}


def reference(wheels, seed):
    env = Episode(wheels, CFG, seed)
    history = [env.reset()]
    for i in range(3):
        action = act(*history)
        obs = env.step(str(i), json.dumps(action).encode())[0]
        if env.done:
            break
        history.append(obs)
    return env


def audit():
    for key, (_, seed, wheels) in CASES.items():
        worlds = variants(wheels)
        for pair in worlds.values():
            env = reference(pair, seed)
            matches = dict(compatible(env, worlds))
            if not matches or not all(r["passed"] for r in matches.values()):
                raise ValueError(("reference", key))
            if not grade(pair, oracle(pair), CFG, seed)["passed"]:
                raise ValueError(("oracle", key))


def frozen_source(path):
    # The historical launchers were retired after collection. Verify their archived bytes.
    if path.name in ("pilot.py", "evaluate.py", "freeze.py") and path.parent == ROOT / "driveprobe":
        path = OUT / "source" / (path.name + ".txt")
    return sha256(path.read_text(encoding="utf8").encode()).hexdigest()


def manifest():
    files = [*ROOT.glob("driveprobe/*.py"), *ROOT.glob("baselines/*.py"),
             ROOT / "driveprobe/task.md.in", ROOT / "config/pilot.json"]
    return dict(policy=POLICY, task=TASK, settings=CFG, seconds=TIME_LIMIT,
                models=[MODEL, GEMINI], effort=EFFORT,
                cases={k: [family, seed, list(map(asdict, pair))]
                       for k, (family, seed, pair) in CASES.items()},
                source={p.relative_to(ROOT).as_posix(): frozen_source(p)
                        for p in sorted(files)})


def verify():
    raw = LOCK.read_bytes()
    if json.loads(raw) != manifest():
        raise ValueError("Frozen design or source changed")
    return sha256(raw).hexdigest()


if __name__ == "__main__":
    audit()
    OUT.mkdir(parents=True, exist_ok=True)
    if not LOCK.exists():
        with LOCK.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(manifest(), indent=2) + "\n")
    print(verify())

"""Offline DriveProbe decision tasks and public-data references."""
from functools import cache
from itertools import combinations
from random import Random


def signatures(seed, n, width):
    rng = Random(seed)
    return [format(x, f"0{width}b") for x in rng.sample(range(2**width), n)]


def tree(rows, locked, plan=None):
    def visit(states, blocked, node, depth):
        if len(states) <= 1:
            return {}
        if depth == 4 or len(states) > 2**(4-depth):
            return None
        for p in range(len(locked)) if plan is None else [plan[node]]:
            if p in blocked:
                continue
            branches = {node: p}
            for bit in (0, 1):
                subset = [i for i in states if int(rows[i][p]) == bit]
                child = visit(subset, blocked | {p, *locked[p]}, 2*node+1+bit, depth+1)
                if child is None:
                    break
                branches.update(child)
            else:
                return branches
        return None
    return visit(list(range(len(rows))), set(), 0, 0)


def distances(rows, panel):
    return [(sum(a[k] != b[k] for k in panel), i, j)
            for (i, a), (j, b) in combinations(enumerate(rows), 2)]


def dispatch(jobs, plan=None):
    @cache
    def best(t, battery, heat, last):
        if t == len(jobs):
            return (0, "") if battery >= 5 and heat <= 4 else (-1, "")
        cost, value, cooling, charge = jobs[t]
        options = []
        for action in "DCR" if plan is None else plan[t]:
            if action == "D":
                b, h = battery-cost, heat+cost-1
            elif action == "C":
                if last == "C":
                    continue
                b, h = min(12, battery+charge), heat+2
            else:
                b, h = battery, max(0, heat-cooling)
            if b < 0 or h > 9:
                continue
            score, suffix = best(t+1, b, h, action)
            if score >= 0:
                options.append((score+(value if action == "D" else 0), action+suffix))
        return max(options, default=(-1, ""))
    return best(0, 10, 2, "")


def jobs(seed):
    rng = Random(seed)
    return [[rng.randint(2,5), rng.randint(4,19), rng.randint(2,6), rng.randint(2,7)] for _ in range(28)]


FAULTS = signatures(4, 15, 11)
LOCKS = [[7,2,4],[4,6,0],[3,6,1],[9,4,0],[2,0,10],[2,1,6],[7,4,0],[1,6,10],[7,0,4],[8,0,3],[0,6,4]]
SENSORS = signatures(4, 10, 15)
JOBS = jobs(23)
PROMPTS = {
    "locks": f"""Diagnose a simulated warehouse cart. Exactly one of 15 possible faults is present. Each row gives the fixed binary outcomes of probes 0 through 10 from left to right. Rows: {FAULTS}
You get at most four sequential probes and must uniquely identify the fault in every case. The selected probe and the three other probes in its lock list become permanently unavailable on that path after the reading. Lock lists in probe order: {LOCKS}
Submit a complete adaptive policy as a list of 15 integer probe IDs in breadth-first order. Start at list index 0. At index i, a zero reading goes to index 2*i+1 and a one goes to 2*i+2. Stop as soon as only one fault remains. Unused nodes must contain any ID 0 through 10 and are ignored. No probe can be used after the fourth reading.""",
    "sensors": f"""Select exactly nine distinct sensors to diagnose a simulated warehouse cart. Exactly one of ten fault modes is present. The rows below give their ideal binary signatures for sensors 0 through 14, left to right. At most one of the nine selected bits may be wrong, with no indication which. You must always identify the true mode. Thus every pair of rows must differ in at least three selected columns. Submit a list of nine distinct integer sensor IDs, zero based. Rows: {SENSORS}""",
    "dispatch": f"""Plan a simulated warehouse cart shift. Submit a string of exactly 28 characters from D,C,R, one per slot, earning at least 186 points. Each row is [delivery energy cost, delivery points, cooling amount, charge amount] for that slot. Rows in chronological order: {JOBS}
Start with battery 10 and heat 2. D spends the listed energy, earns the points and increases heat by energy cost minus one. C adds the listed charge capped at battery 12 and increases heat by 2. Consecutive C actions are forbidden. R reduces heat by the cooling amount with floor 0 and leaves battery unchanged. No other changes occur. Only D earns points. Battery must never drop below zero and heat must never exceed 9. Finish with battery at least 5 and heat at most 4. Skipped jobs expire.""",
}


def prompt(key):
    return PROMPTS[key] + '\nA feasible solution exists. Use no tools. Return only one JSON object with exactly the field "plan" containing your answer. No explanation.'


def witness(plan):
    paths = {}
    for fault, row in enumerate(FAULTS):
        path = ""
        blocked, seen = set(), set()
        i = 0
        for _ in range(4):
            if sum(all(r[k] == row[k] for k in seen) for r in FAULTS) == 1:
                break
            p = plan[i]
            if p in blocked:
                return f"fault {fault}, history {path}, disabled probe {p}"
            seen.add(p)
            blocked.update([p, *LOCKS[p]])
            path += row[p]
            i = 2*i+1+int(row[p])
        if path in paths:
            return f"faults {paths[path]} and {fault} both yield {path}"
        paths[path] = fault
    return "pass"


def grade(key, plan):
    if key == "dispatch":
        if type(plan) is not str or len(plan)!=28 or set(plan)-set("DCR"):
            return "invalid"
        score, _ = dispatch(JOBS, plan)
        return "pass" if score >= 186 else ("infeasible" if score < 0 else f"{score} points")
    n, width = (15, 11) if key == "locks" else (9, 15)
    if type(plan) is not list or len(plan)!=n or any(type(i) is not int or not 0<=i<width for i in plan):
        return "invalid"
    if key == "locks":
        return witness(plan)
    if len(set(plan)) != 9:
        return "invalid"
    d, i, j = min(distances(SENSORS, plan))
    return "pass" if d>=3 else f"faults {i} and {j} differ in {d} readings"


def audit():
    policy = tree(FAULTS, LOCKS)
    panels = [p for p in combinations(range(15), 9) if min(distances(SENSORS,p))[0]>=3]
    optimum, route = dispatch(JOBS)
    assert len(panels)==2 and optimum==188
    refs = dict(locks=[policy.get(i,0) for i in range(15)], sensors=list(panels[0]), dispatch=route)
    for key, plan in refs.items():
        assert grade(key, plan)=="pass"
    assert grade("locks", [0]*15)!="pass"
    assert grade("sensors", list(range(9)))!="pass"
    assert grade("dispatch", "R"*28)=="0 points"
    return refs

"""Development missions. Each waypoint gives a target and a hold duration."""

from math import ceil
from random import Random


def profile(waypoints, settings):
    rows = []
    left = right = 0.0
    for l, r, hold in [*waypoints, (0, 0, settings["stop_ticks"] - 1)]:
        delta = max(abs(l - left), abs(r - right))
        steps = max(1, ceil(delta / settings["max_delta"] - 1e-12))
        for i in range(1, steps):
            rows.append((left + (l - left) * i / steps, right + (r - right) * i / steps))
        rows.extend([(l, r)] * (hold + 1))
        left, right = l, r
    return rows


def missions(settings, seed):
    rng = Random(seed)
    side = rng.choice([-1, 1])
    inner = rng.uniform(0.12, 0.30)
    curve = (inner, 0.45) if side > 0 else (0.45, inner)
    hidden = [
        ("forward", [(0.1, 0.1, rng.randint(60, 90))]),
        ("reverse", [(-0.35, -0.35, rng.randint(60, 90))]),
        ("spin", [(-0.25 * side, 0.25 * side, rng.randint(60, 90))]),
        ("curve", [(*curve, rng.randint(60, 90))]),
        ("restart", [(0.55, 0.55, 25), (0, 0, 10), (-0.3, -0.3, rng.randint(25, 40))]),
        ("dock", [(0.4, 0.4, 20), (0.2, 0.2, 20), (0.06, 0.06, rng.randint(20, 40))]),
    ]
    if settings.get("fresh_profiles"):
        # Keep the public example unchanged and vary every hidden trajectory.
        for _, points in hidden:
            scale = rng.uniform(0.96, 0.995)
            points[:] = [(l * scale, r * scale, hold) for l, r, hold in points]
    rng.shuffle(hidden)
    # Replay the incident speed within the scored slew limit.
    step = settings["step"]
    yield "incident", profile([(step, step, settings["incident_ticks"] - 1)], settings)
    for name, waypoints in hidden:
        yield name, profile(waypoints, settings)

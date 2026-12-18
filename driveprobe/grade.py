"""Private physical diagnostics for validated repairs."""

from math import dist, sqrt

from .controller import replay
from .pose import advance, heading_error_deg
from .profiles import missions


def grade_profile(wheels, repair, requests, settings):
    n = len(requests)
    target_pose = actual_pose = (0, 0, 0)
    peak = [0.0, 0.0]
    squared = [0.0, 0.0]
    residual = [0.0, 0.0]
    drift = heading = effort = 0.0
    first = None
    rows = []

    def check(tick, metric, value, side=None):
        nonlocal first
        limit = settings[metric]
        if first is None and value > limit + 1e-12:
            first = dict(tick=tick, metric=metric, value=value, limit=limit, side=side)

    for row in replay(wheels, repair, requests, settings):
        k = row["tick"]
        target_pose = advance(target_pose, row["target"], settings)
        actual_pose = advance(actual_pose, row["physical"], settings)
        row.update(target_pose=target_pose, actual_pose=actual_pose)
        rows.append(row)
        for i, side in enumerate(("left", "right")):
            raw = abs(row["raw"][i])
            effort = max(effort, raw)
            check(k, "effort_limit", raw, side)
            speed = row["physical"][i]
            error = abs(speed - row["target"][i])
            peak[i] = max(peak[i], error)
            squared[i] += error ** 2
            check(k, "peak_mps", error, side)
            # Even perfect tracking on all remaining ticks cannot lower this bound.
            check(k, "rmse_mps", sqrt(squared[i] / n), side)
            if k > n - settings["stop_window"]:
                residual[i] = max(residual[i], abs(speed))
                check(k, "residual_mps", abs(speed), side)
        drift = max(drift, dist(actual_pose[:2], target_pose[:2]))
        heading = max(heading, heading_error_deg(actual_pose[2], target_pose[2]))
        check(k, "drift_m", drift)
        check(k, "heading_deg", heading)

    if len(rows) != n:
        raise ValueError("Incomplete replay")
    return dict(passed=first is None, first_failure=first, peak_mps=peak,
                rmse_mps=[sqrt(total / n) for total in squared], residual_mps=residual,
                drift_m=drift, heading_deg=heading, max_effort=effort, rows=rows)


def grade(wheels, repair, settings, seed=0):
    profiles = {name: grade_profile(wheels, repair, requests, settings)
                for name, requests in missions(settings, seed)}
    # Weak comparison checks only the last moving sample of the incident plateau.
    steady = next(row for row in reversed(profiles["incident"]["rows"])
                  if row["target"] == (settings["step"], settings["step"]))
    naive = all(abs(v - settings["step"]) <= settings["steady_mps"] + 1e-12
                for v in steady["physical"])
    return dict(passed=all(p["passed"] for p in profiles.values()),
                naive_passed=naive, profiles=profiles)

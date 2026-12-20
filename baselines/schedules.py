"""Offline comparison on the five sequential development cases."""

import json
from collections import Counter

from driveprobe.cases import HEALTHY
from driveprobe.cli import C_CASES, settings
from driveprobe.env import Episode
from driveprobe.schema import PROFILES

from .observed import SIDES, act


def oracle(wheels):
    return {side: dict(gain=w.gain, dead_zone=w.dead_zone, response=w.a)
            for side, w in zip(SIDES, wheels, strict=True)}


def schedules(cfg, credits):
    yield ()
    for side in (None, *SIDES):
        stand = "optical" if side else "onboard"
        cost = cfg[stand + "_cost"]
        if cost <= credits:
            for profile in PROFILES:
                if profile == "custom":
                    continue
                probe = dict(action="probe", stand=stand, profile=profile)
                if side:
                    probe["side"] = side
                for tail in schedules(cfg, credits - cost):
                    yield (probe, *tail)


def ceilings():
    """Count distinguishable outcomes within each separated twin pair."""
    cfg = settings("04")
    counts = Counter()
    for schedule in schedules(cfg, cfg["credits"]):
        histories = []
        for case in ("04", "05", "06", "07"):
            env = Episode(C_CASES[case], cfg)
            history = [env.step(str(i), json.dumps(probe).encode())[0]
                       for i, probe in enumerate(schedule)]
            histories.append(json.dumps(history))
        left = histories[0] != histories[1]
        right = histories[2] != histories[3]
        counts[2 + left + right] += 1
    return counts


def evaluate(case, policy):
    cfg = settings(case)
    env = Episode(C_CASES[case], cfg)
    ticket = env.reset()

    def send(action):
        obs = env.step(str(len(env.requests)), json.dumps(action).encode())[0]
        if "error" in obs:
            raise ValueError(obs["error"])
        return obs

    repair = dict(action="submit", **oracle(env.wheels if policy == "oracle" else HEALTHY))
    if policy not in ("oracle", "identity"):
        onboard = send(act(ticket))
        if policy == "gain":
            for i, side in enumerate(SIDES):
                row = next(row for row in reversed(onboard["rows"]) if row[1+i])
                repair[side]["gain"] = row[3+i] / row[1+i]
        elif policy in SIDES:
            sweep = send(dict(action="probe", stand="optical", side=policy, profile="sweep"))
            repair = act(ticket, onboard, sweep)
        elif policy == "adaptive":
            repair = act(ticket, onboard)
            if repair["action"] == "probe":
                repair = act(ticket, onboard, send(repair))
        else:
            raise ValueError(policy)
    send(repair)
    return env.result["passed"], cfg["credits"] - env.credits


if __name__ == "__main__":
    print("Fixed schedules by upper bound on passes out of four:", ceilings())
    for policy in ("identity", "gain", *SIDES, "adaptive", "oracle"):
        print(policy, [evaluate(case, policy) for case in C_CASES])

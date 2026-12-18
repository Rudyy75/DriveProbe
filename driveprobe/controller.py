"""Replay a validated calibration against a sequence of wheel speed requests."""

from math import copysign


def efforts(requests, calibration, settings):
    previous = 0.0
    a = calibration["response"]
    for speed in requests:
        z = (speed - a * previous) / (1 - a)
        previous = speed
        if abs(z) < settings["zero_epsilon"]:
            yield 0.0
        else:
            yield copysign(abs(z) / calibration["gain"] + calibration["dead_zone"], z)


def replay(wheels, repair, requests, settings):
    limit = settings["effort_limit"]
    left, right = zip(*requests)
    raw = list(zip(efforts(left, repair["left"], settings),
                   efforts(right, repair["right"], settings), strict=True))
    applied = [tuple(max(-limit, min(limit, u)) for u in pair) for pair in raw]
    commands = zip(*applied)
    samples = [wheel.run(inputs) for wheel, inputs in zip(wheels, commands, strict=True)]
    for k, (target, effort, command, l, r) in enumerate(
        zip(requests, raw, applied, *samples, strict=True), 1
    ):
        yield {"tick": k, "time_s": k * settings["tick_s"], "target": target,
               "raw": effort, "command": command, "physical": (l[0], r[0])}

from math import cos, sin, degrees, remainder, tau


def advance(pose, speeds, settings):
    """Integrate one tick of constant wheel speeds, with heading in radians."""
    x, y, heading = pose
    left, right = speeds
    dt = settings["tick_s"]
    half_turn = (right - left) * dt / (2 * settings["track_m"])
    distance = (left + right) * dt / 2
    chord = distance * sin(half_turn) / half_turn if half_turn else distance
    direction = heading + half_turn
    return x + chord * cos(direction), y + chord * sin(direction), heading + 2 * half_turn


def heading_error_deg(actual, target):
    return abs(degrees(remainder(actual - target, tau)))

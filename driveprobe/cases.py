from .plant import Wheel


HEALTHY = (Wheel(), Wheel())
B_TWINS = (
    (Wheel(), Wheel(a=0.60, b=0.20)),
    (Wheel(), Wheel(a=0.20, b=0.60)),
)


def compound(low, high, gain, dead_zone):
    """Return one separated pair and its mirror in the development order."""
    if (1 - low) / (1 - high) <= 5 / 3:
        raise ValueError("overlapping_first_tick")
    slow = Wheel(gain, dead_zone, high, low)
    fast = Wheel(gain, dead_zone, low, high)
    return (slow, Wheel()), (fast, Wheel()), (Wheel(), slow), (Wheel(), fast)


# First development draw, rounded to four decimals. Keep replay independent of RNG.
C_TWINS = compound(0.2298, 0.5861, 0.9421, 0.0304)

# Both wheels lose speed. The larger initial error has no swap ambiguity.
MATCHED = Wheel(gain=0.9421, dead_zone=0.0304, a=0.59, b=0.59)
DUAL_TWINS = tuple(tuple(MATCHED if w == Wheel() else w for w in pair) for pair in C_TWINS)

# Cross both possible assignments on each wheel, holding the static curves fixed.
ROBUST = tuple(
    (Wheel(0.9421, 0.0304, *left), Wheel(0.9421, 0.0304, *right))
    for left in ((0.02, 0.33), (0.33, 0.02))
    for right in ((0.35, 0.62), (0.62, 0.35))
)

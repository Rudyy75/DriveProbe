from dataclasses import dataclass
from math import copysign


@dataclass(frozen=True)
class Wheel:
    gain: float = 1.0
    dead_zone: float = 0.0
    a: float = 0.0
    b: float = 0.0

    def run(self, commands):
        """Yield physical and encoder speeds from rest."""
        x = intermediate = y = 0.0
        # Fix filter order for telemetry so roundoff cannot reveal the swap.
        first, second = sorted((self.a, self.b))
        for u in commands:
            speed = self.gain * copysign(max(abs(u) - self.dead_zone, 0.0), u)
            x = self.a * x + (1 - self.a) * speed
            intermediate = first * intermediate + (1 - first) * speed
            y = second * y + (1 - second) * intermediate
            yield x, y


def recording(wheels, commands, settings, side=None):
    """Record a validated sequence of open-loop command pairs."""
    columns = ["time_s", "u_left", "u_right", "enc_left_mps", "enc_right_mps"]
    if side is not None:
        columns.append(f"optical_{side}_mps")
    left, right = zip(*commands)
    samples = zip(wheels[0].run(left), wheels[1].run(right))
    rows = []
    for k, ((xl, yl), (xr, yr)) in enumerate(samples, 1):
        row = [k * settings["tick_s"], left[k-1], right[k-1], yl, yr]
        if side is not None:
            row.append({"left": xl, "right": xr}[side])
        rows.append([round(value, settings["decimals"]) for value in row])
    return {"columns": columns, "rows": rows}

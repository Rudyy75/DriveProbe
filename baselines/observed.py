"""Inputs are the same decoded JSON records the operator relays."""

SIDES = ("left", "right")


def uncertainty(rows, y, settled):
    """Compare the two possible coefficients of the speed change in the controller."""
    total = rows[1][y] / rows[0][y] - 1
    scale = rows[0][y] / settled[y]
    gap = max(0, total**2 - 4 * (scale - 1 + total))**0.5
    span = gap / scale
    # Midpoint in 1/(1-a) bounds peak error by half the span times the slew.
    if span * 0.10 / 2 <= 0.025:
        return span, 1 - 2 * scale / (2 - total)
    return span, (total + gap) / 2  # Forced wrong-side measurement, guess slower.


def act(incident, measurement=None, optical=None):
    if "complaint" in incident:
        if measurement is None:
            return dict(action="probe", stand="onboard", profile="step")
        incident, measurement = measurement, optical
    rows = incident["rows"]
    columns = incident["columns"]
    if columns != ["time_s", "u_left", "u_right", "enc_left_mps", "enc_right_mps"]:
        raise ValueError("Expected an onboard incident")
    gaps = {}
    repair = {"action": "submit"}
    profile = "step"
    for side in SIDES:
        u = columns.index("u_" + side)
        y = columns.index("enc_" + side + "_mps")
        if any(row[u] != row[y] for row in rows):
            settled = next(row for row in reversed(rows) if row[u])
            gaps[side] = uncertainty(rows, y, settled)[0]
            if settled[u] != settled[y]:
                profile = "sweep"
        repair[side] = dict(gain=1, dead_zone=0, response=0)
    if not gaps:
        return repair
    if measurement is None:
        side = max(gaps, key=gaps.get)
        return dict(action="probe", stand="optical", side=side, profile=profile)
    for side in gaps:
        repair[side] = fit(measurement, side)
    return repair


def fit(measurement, side):
    columns = measurement["columns"]
    u = columns.index("u_" + side)
    optical_name = "optical_" + side + "_mps"
    targeted = optical_name in columns
    x = columns.index(optical_name if targeted else "enc_" + side + "_mps")
    first = measurement["rows"][0]
    low = next(row for row in reversed(measurement["rows"]) if row[u] == first[u])
    end = measurement["rows"][-1]
    # The step ends at zero. The sweep ends at a second nonzero plateau.
    gain = (end[x] - low[x]) / (end[u] - low[u]) if end[u] else low[x] / low[u]
    response = 1 - first[x] / low[x]
    if not targeted:
        _, response = uncertainty(measurement["rows"], x, low)
    return dict(gain=gain, dead_zone=max(0, low[u] - low[x] / gain), response=response)

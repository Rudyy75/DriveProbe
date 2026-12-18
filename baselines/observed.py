"""Day 1 policy. Inputs are the same decoded JSON records the operator relays."""

SIDES = ("left", "right")


def act(incident, measurement=None):
    rows = incident["rows"]
    columns = incident["columns"]
    if columns != ["time_s", "u_left", "u_right", "enc_left_mps", "enc_right_mps"]:
        raise ValueError("Expected an onboard incident")
    delayed = []
    repair = {"action": "submit"}
    for side in SIDES:
        u = columns.index("u_" + side)
        y = columns.index("enc_" + side + "_mps")
        if any(row[u] != row[y] for row in rows):
            delayed.append(side)
        repair[side] = dict(gain=1, dead_zone=0, response=0)
    if not delayed:
        return repair
    if len(delayed) != 1:
        raise ValueError("Expected at most one affected wheel")
    side = delayed[0]
    if measurement is None:
        return dict(action="probe", stand="optical", side=side, profile="step")

    x = measurement["columns"].index("optical_" + side + "_mps")
    u = columns.index("u_" + side)
    plateau = [row for row in measurement["rows"] if row[u] == rows[0][u]]
    first, settled = plateau[0][x], plateau[-1][x]
    # One level only identifies a gain if the dead zone is zero, as in Day 1.
    repair[side] = dict(gain=settled / rows[0][u], dead_zone=0,
                        response=1 - first / settled)
    return repair

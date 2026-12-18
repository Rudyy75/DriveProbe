"""Validate one untrusted agent message before it reaches the simulator."""

import json
from math import isfinite

MAX_BYTES = 16384
PROFILES = ("step", "sweep", "reverse", "coast", "ramp", "custom")


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("duplicate_key")
    return obj


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names):
        raise ValueError("invalid_fields")


def number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError("invalid_number")


def parse(raw, cfg):
    if len(raw) > MAX_BYTES:
        raise ValueError("payload_too_large")
    try:
        action = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise ValueError("invalid_or_duplicate_json") from None
    if not isinstance(action, dict):
        raise ValueError("expected_object")
    if action.get("action") == "submit":
        fields(action, ("action", "left", "right"))
        for side in ("left", "right"):
            calibration = action[side]
            fields(calibration, ("gain", "dead_zone", "response"))
            for key, value in calibration.items():
                number(value, *cfg[key])
    elif action.get("action") == "probe":
        keys = ["action", "stand", "profile"]
        if action.get("stand") == "optical":
            keys.append("side")
            if action.get("side") not in ("left", "right"):
                raise ValueError("invalid_side")
        elif action.get("stand") != "onboard":
            raise ValueError("invalid_stand")
        if action.get("profile") not in PROFILES:
            raise ValueError("invalid_profile")
        if action["profile"] == "custom":
            keys.append("commands")
            pairs = action.get("commands")
            if not isinstance(pairs, list) or not 1 <= len(pairs) <= cfg["custom_max_ticks"]:
                raise ValueError("invalid_length")
            for pair in pairs:
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError("expected_pair")
                for value in pair:
                    number(value, -cfg["effort_limit"], cfg["effort_limit"])
        fields(action, keys)
    else:
        raise ValueError("invalid_action")
    return action

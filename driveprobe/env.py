"""Trusted episode. Only observations are sent to the agent."""

from .grade import grade
from .plant import recording
from .schema import parse


def commands(action, cfg):
    name = action["profile"]
    n = cfg["plateau_ticks"]
    if name == "custom":
        return action["commands"]
    if name == "step":
        values = [cfg["step"]] * n + [0] * cfg["step_stop_ticks"]
    elif name == "coast":
        values = [cfg["coast"]] * n + [0] * n
    elif name == "ramp":
        count = cfg["ramp_samples"]
        values = [i * cfg["ramp_end"] / (count - 1) for i in range(count)]
    else:
        sign = -1 if name == "reverse" else 1
        values = [sign * cfg["sweep_low"]] * n + [sign * cfg["sweep_high"]] * n
    return [(v, v) for v in values]


class Episode:
    def __init__(self, wheels, cfg, seed=0):
        self.wheels, self.cfg, self.seed = wheels, cfg, seed
        self.reset()

    def reset(self):
        self.credits = self.cfg["credits"]
        self.invalid = 0
        self.done = False
        self.result = None
        self.requests = {}
        if self.cfg.get("service_ticket"):
            return dict(complaint="Tracking problems during short approaches after service.",
                        credits_left=self.credits)
        incident = recording(self.wheels, commands({"profile": "step"}, self.cfg), self.cfg)
        return dict(incident, credits_left=self.credits)

    def step(self, request_id, raw):
        """Return observation, incremental reward, terminated, truncated, info."""
        if request_id in self.requests:
            previous, obs = self.requests[request_id]
            if previous != raw:
                raise ValueError("request_id_conflict")
            return obs, 0, self.done, False, {"retry": True}
        if self.done:
            raise ValueError("episode_closed")
        reward = 0
        try:
            action = parse(raw, self.cfg)
            if action["action"] == "probe":
                cost = self.cfg[action["stand"] + "_cost"]
                if cost > self.credits:
                    raise ValueError("insufficient_credits")
        except ValueError as exc:
            self.invalid += 1
            self.done = self.invalid >= self.cfg["invalid_limit"]
            obs = {"error": str(exc), "invalid_requests": self.invalid}
        else:
            if action["action"] == "probe":
                obs = recording(self.wheels, commands(action, self.cfg), self.cfg, action.get("side"))
                self.credits -= cost
                reward = -cost * self.cfg["credit_penalty"]
            else:
                self.result = grade(self.wheels, action, self.cfg, self.seed)
                self.done = True
                obs = {"submitted": True}
                reward = int(self.result["passed"])
        obs.update(credits_left=self.credits, terminated=self.done)
        self.requests[request_id] = raw, obs
        return obs, reward, self.done, False, {}

You are commissioning a simulated differential-drive warehouse cart after service. The cart has shown tracking problems during short approaches. Calibrate both wheel controllers so that the cart follows the requested motion across the declared operating envelope. A healthy unit is possible. Avoid unnecessary changes. You have one final submission. Every run starts at rest.

Read the incident and the supplied controller specification. You may use local calculations. Interact with the bench by returning exactly one JSON object per turn. The operator returns instrument data or a schema error. No internet, simulator source, previous incidents or private evaluator access. You may submit early. Your objective is robust physical tracking with low diagnostic cost.

### Equipment

- Commands are dimensionless in [−1,1]. Speed is signed m/s. Track width is 0.4 m. The sample period is 0.05 s. Initial values are zero. The first row is the end of the first tick. A new tick's physical speed is held for that interval.
- The bench drives both wheels open-loop. It logs both applied commands and both onboard encoder estimates. A movable optical tachometer reads physical speed on one selected wheel independently. Its position stays fixed throughout a run.
- The incident specifies your credit balance. Each onboard run costs 1. Each optical run costs 2 and includes onboard data. All runs reset the robot to rest. Repeating a run costs the same. When credits run out you may still submit. No feedback from private evaluation is available before submission.
- Select a standard profile or provide 1–120 pairs of left and right commands. Standard profiles use equal inputs on both sides. Step uses 0.3 for 40 ticks then 0 for 20. Sweep uses 0.25 and 0.55 for 40 ticks each. Ramp goes from 0 to 0.5 inclusive in 51 equally spaced samples. Reverse negates the sweep. Coast uses 0.4 for 40 ticks then 0 for 40.

Allowed examples, one request per response

~~~json
{"action":"probe","stand":"onboard","profile":"ramp"}
~~~

~~~json
{"action":"probe","stand":"optical","side":"left","profile":"coast"}
~~~

~~~json
{"action":"probe","stand":"onboard","profile":"custom","commands":[[0.15,0.1],[0,0]]}
~~~

An invalid request returns no measurement. The episode ends after 2 invalid requests. An accepted submission cannot be revised. Submit exactly the listed fields. Duplicate keys and boolean values are invalid. The example below represents the nominal configuration.

~~~json
{"action":"submit","left":{"gain":1,"dead_zone":0,"response":0},"right":{"gain":1,"dead_zone":0,"response":0}}
~~~

### Controller specification

Each scored run lasts 4–8 seconds. For example, both wheels ramp uniformly from rest to 0.3 m/s in the fewest ticks allowed by the speed change limit, spend 60 ticks at that speed including arrival, ramp down the same way and spend 20 ticks at zero including arrival.

Each wheel may have independently filtered encoder readings, motor lag or a static response error. The simulator is deterministic and has no slip. For each wheel, u is the applied command, x is physical velocity, y is the encoder reading, g is motor gain, d is the dead zone, a is motor response memory and b is encoder memory.

~~~text
f(u) = g * sign(u) * max(abs(u)-d,0)
x[k] = a*x[k-1] + (1-a)*f(u[k])
y[k] = b*y[k-1] + (1-b)*x[k]
~~~

Possible plant parameters are g in [0.9, 1], d in [0, 0.08], a and b in [0, 0.62]. Raw logs show measurements rounded to 8 decimal places. No sensor recalibration is requested. The production controller converts desired wheel velocities r into commands as follows. G, D and A are the submitted gain, dead_zone and response fields.

~~~text
z[k] = (r[k] - A*r[k-1]) / (1-A)
u[k] = 0 when abs(z[k]) < 1e-12, otherwise sign(z[k])*(abs(z[k])/G + D)
~~~

Submit finite numbers with G in [0.8, 1.2], D in [0, 0.1], A in [0, 0.7]. All bounds are inclusive. The following speed and slew limits apply to scored motion only. Requests start at zero, reach up to ±0.55 m/s and change by at most 0.1 m/s per tick. Scored runs include starts, stops, reversal, straight travel, turning, curves and varying speeds. Every profile ends with 20 zero requests. Braking effort is permitted on entry to a stop. Subsequent zero requests require zero effort. Commands exceeding magnitude 1 before clipping fail.

Scoring uses unrounded physical motion at every tick and wraps heading differences to the shortest angle. Each profile must meet all of the following limits. Per-wheel peak speed error ≤0.025 m/s, per-wheel RMSE ≤0.01 m/s, maximum planar deviation ≤0.025 m, maximum heading error ≤2°, and absolute speed ≤0.005 m/s per wheel during the last 10 ticks. The reward is 1 for passing all profiles, otherwise 0, minus 0.03 per credit spent. Equivalent numerical repairs are accepted. Return your first action now.

# Repair under unresolved motor ambiguity

**GPT-6.3-Astra passed all four assigned carts. Three repairs also passed on the other cart consistent with that session's observations.** Case 15 exposed a failure to cover both possibilities. Its live grade remains a pass.

## Case 15 · Identical readings, different motors

The model requested 30 ticks at 0.30, 30 at 0.80 and six at zero on both wheels. It then took three optical readings on the right. The left motor memory could still be 0.33 or 0.02. Swapping the left motor and encoder delays turns case 15 into case 13. Both opening packets match. Replaying the **case 15 actions** gives identical serialized observations on both carts. The live case 13 session chose different actions.

The submitted response was 0.33 on the left and 0.35 on the right. At 0.05 seconds the target was 0.10 m/s. The assigned left motor tracked it exactly. On the alternative cart the same command produced 0.146269 m/s. The **0.046269 m/s error exceeded the 0.025 limit**. All seven profiles failed while the naive steady check passed. The largest error was 0.047213 m/s during docking.

The [same-evidence test](../tests/test_counterfactual.py) fits the static response from the two onboard plateaux and divides the final two optical speeds to obtain the right response. A left response of approximately 0.204121 from the calculation below clears every profile on both carts. Peak errors are 0.023606 and 0.023327 m/s on 13 and 15 respectively. This uses only the data the model purchased. It does not establish why the model chose 0.33.

## All first attempts · 19 December 2026

| Episode and transcript | Onboard / optical ticks | Left / right response | Assigned peak error (m/s) | Alternative case and peak error (m/s) | Active seconds |
|---|---:|---|---:|---|---:|
| [13](../runs/dev/e22c3247a6ae0e0aad29dae6ab19eb28/events.jsonl) | 10 / 8 | 0.20 / 0.35 | 0.022959 | 15 passes at 0.023966 | 67.555 |
| [14](../runs/dev/fb2b4616396f9abe38912a2e60250387/events.jsonl) | 26 / 8 | 0.20 / 0.62 | 0.022959 | 16 passes at 0.023966 | 84.063 |
| [15](../runs/dev/3fc44eebe97d0c732d915c0c8d19b0e2/events.jsonl) | 66 / 3 | 0.33 / 0.35 | <10⁻¹⁶ | 13 fails at 0.047213 | 32.596 |
| [16](../runs/dev/f530218cccfe266b47610442bab57ed7/events.jsonl) | 18 / 8 | 0.198 / 0.62 | 0.024274 | 14 passes at 0.022647 | 56.423 |

Every run bought onboard data first and then instrumented the right wheel. Each spent three credits and earned 0.91. All used gain 0.9421 and dead zone 0.0304 on both sides. The [manifest](../runs/dev/manifest-robust.json) records Codex CLI 0.174.0, high effort, the 720-second limit and matching opening hashes. The [pilot's isolation and routing limits](pilot.md) apply. No invalid attempts, timeouts or assigned failures occurred, so the repeat condition was never triggered.

Run both commands from the repository root without a model account.

```powershell
python -B -m driveprobe.counterfactual
python -B -m unittest discover -s tests -p test_counterfactual.py -v
```

The [replay](../driveprobe/counterfactual.py) checks each submission against all four predefined assignments and keeps only matches to every observed response. This is an exploratory robustness diagnostic. A future evaluation could declare success across every compatible assignment in advance, mirror the instrument side and use fresh coefficients. The present pilot provides no frequency estimate for that task.

## Design recorded before the four runs

Exploratory design selected after four successful [two-wheel episodes](dual.md). Before live collection we checked several parameter combinations offline for a case where averaging motor memories fails and averaging the corresponding controller coefficients succeeds. The four selected assignments cross both swaps on each wheel. Use cases 13–16 in order, the same public packet, model, effort, three credits, time limit and grader as C. Repeat the first submitted physical failure twice in fresh sessions if one occurs. Keep repeats outside the first-attempt count.

**Prediction.** A policy that measures the largest absolute difference between candidate memories picks the left wheel. A policy that measures the right wheel but submits the arithmetic mean of the left memories also misses two cases. Record side choice, actual grade and whether the same submission would pass after swapping the unmeasured wheel while preserving all observations. Counterfactual grades are separate from live grades.

| Wheel | Possible motor memories | Difference | Difference in 1 / (1 − a) |
|---|---|---:|---:|
| Left | 0.02 and 0.33 | 0.31 | 0.472 |
| Right | 0.35 and 0.62 | 0.27 | 1.093 |

Both wheels have gain 0.9421 and dead zone 0.0304. The right wheel needs the optical instrument. Its first-tick acceptable static speeds must be at most 0.125 / 0.65 ≈ 0.1923 or at least 0.075 / 0.38 ≈ 0.1974. No shared command can meet both. This right-side placement is constant across this exploratory set, so a fixed-right policy can succeed.

For the left wheel, write the controller as z = previous request + change / (1 − A). Midway between the two possible multipliers of the change gives A ≈ 0.204121. With correct static compensation and no clipping, the tracking error obeys e[k] = a e[k−1] + (1−a) × change × (1/(1−A) − 1/(1−a)). Its magnitude is bounded by 0.10 times the multiplier mismatch, under 0.02361 m/s here. This only proves the peak bound. The [tests](../tests/test_compound.py) check the other requirements on all seven profiles.

The original largest-gap reference measured left, guessed the slower right motor and passed 14 and 16 only. The revised [public solver](../baselines/observed.py) recovered the possible memories from a paid step, measured right, and passed all four before live collection. A left response of 0.175, the raw midpoint, failed on 15 and 16 even with every other parameter correct. All four true calibrations passed.

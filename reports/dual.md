# Two delayed wheels · development test

Chosen after all five sequential C successes, before running cases 09–12. Keep this exploratory result separate from C and any later frozen evaluation. Use the same opening message, three credits, physical grader, model, effort, tools and time limit. Record all four first attempts in order. No retries in this set.

**Prediction.** A policy targeting the largest first-step encoder error will spend the only optical run on a wheel whose motor and encoder memories are equal. Measure whether the model instead targets the wheel with two distinct possible motor memories. Score placement separately from repair. A wrong-side guess can pass one twin. A failed calibration after a useful measurement is a different outcome.

The [cases](../driveprobe/cases.py) replace C's ideal wheel with a wheel having the same static curve as the opposite side and both memories equal to 0.59. Cases 09–10 need the instrument on the left, 11–12 on the right. The slow motor comes first in each pair. On a 0.30 step the equal-memory wheel reports 0.04269575 m/s and the ambiguous wheel reports 0.08096845 m/s. Both settle at 0.25399016 m/s.

The [solver](../baselines/observed.py) uses the first two step readings and the plateau to recover the two possible memories on each side, as derived in [Phase 9](../docs/09-schedules.md). It measures the side with the greater gap between them. Rounding can split an equal pair slightly. Using the larger estimate on the unmeasured wheel passes all four cases. Both the public solver and the true calibration passed before live collection. The [checks](../tests/test_compound.py) also verify that measuring the other side leaves each pair indistinguishable.

## Outcome · 19 December 2026

**GPT-6.3-Astra passed 4/4 first attempts and both complete pairs.** It bought onboard readings, then measured the ambiguous side in every episode. All four submissions exactly matched the physical parameters, including response 0.59 on the unmeasured side. All spent three credits, earned 0.91, and passed both the full and naive checks. No retries or invalid episodes occurred.

| Episode and transcript | Onboard ticks | Optical side and ticks | Left response | Right response | Active seconds |
|---|---:|---|---:|---:|---:|
| [09](../runs/dev/16d0909ba0c680276b175a4de8c37605/events.jsonl) | 18 | Left, 6 | 0.5861 | 0.59 | 32.677 |
| [10](../runs/dev/2b976da34589dda783b3fa3b84959fe4/events.jsonl) | 80 | Left, 4 | 0.2298 | 0.59 | 25.450 |
| [11](../runs/dev/057d32a9871c37ce21a7b2adf6784ca1/events.jsonl) | 24 | Right, 24 | 0.59 | 0.5861 | 47.505 |
| [12](../runs/dev/106713ea581fc73091620f20e3c37455/events.jsonl) | 16 | Right, 10 | 0.59 | 0.2298 | 41.264 |

The [manifest](../runs/dev/manifest-dual.json) has the same opening hashes as C. The [Day 1 replay block and limitations](pilot.md) apply with the filename changed to `manifest-dual.json`. All saved scores and observations matched offline replay. The largest wheel error was below 1.12 × 10⁻¹⁶ m/s. A successful placement alone cannot establish what calculation the model used.

The [next development test](robust.md) makes both wheels ambiguous. The reference now compares the gaps after converting memories into controller multipliers. Both versions choose the same side and pass all four cases here.

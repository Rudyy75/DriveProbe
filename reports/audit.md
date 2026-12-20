# Development grader audit · 19 December 2026

Run `python -B -m unittest discover -s tests -v` from the repository root. The tests use Python's standard library. No model account is needed.

## Case generation

The [audit](../tests/test_audit.py) drew 100 candidate parameter tuples using Random(0), one draw each for low memory, high memory, gain and dead zone in [the planned ranges](../tasks/plan.md), rounded to four decimals. The only rejection criterion was (1 − low) / (1 − high) ≤ 5/3. These draws lack the required first-tick separation proof. Rejected zero-based indices were 6, 21, 24, 27, 29, 35, 37, 42, 54, 56, 59, 68, 71, 72, 77, 83, 87, 88 and 93.

For each of 81 retained draws, both swaps and both sides were tested with the draw index as the mission seed. The public reference and true calibration each passed 324/324. The largest reference wheel error was below 1.33 × 10⁻⁸ m/s. These are development checks and include the C pilot draw. No model outcome determined acceptance. The two later hand-designed variants are separate from this generator.

## Tracking limits

The [sensitivity test](../tests/test_limits.py) scales peak, RMSE, drift, heading and residual limits together on mission seed 0. The effort cap and naive steady check stay fixed. Counts are synthetic repairs over the 16 development assignments, including two healthy controls. The last row applies only to the four cases with two ambiguous wheels.

| Submitted calibration | Half limits | Published limits | Double limits |
|---|---:|---:|---:|
| Identity | 2/16 | 3/16 | 3/16 |
| Correct static terms, encoder memory used as motor memory on both wheels | 2/16 | 2/16 | 2/16 |
| True parameters with 0.001 added to both motor memories | 16/16 | 16/16 | 16/16 |
| Left response 0.204121 and all other fields correct | 0/4 | 4/4 | 4/4 |

The naive check accepted all 16 swapped submissions. The full check rejected all 14 faulty ones, as expected. These deliberately wrong repairs are evaluator fixtures. Case 02 passes unchanged under the published limits, with peak error 0.02496 m/s. The task accepts adequate tracking even when numerical parameters differ from the actual motors. The threshold sensitivity of the last row is material. Keep the published limits and avoid generalizing the robust repair to tighter requirements.

## Other checks

| Check | Expected and observed outcome |
|---|---|
| [Untrusted actions and retries](../tests/test_api.py) | Reject invalid fields, duplicate keys, booleans, nonfinite values, invalid lengths and unaffordable requests. A retry spends nothing. A conflicting ID and reopening a closed episode fail. |
| [Motion and clipping](../tests/test_controller.py) | Straight, spin and mirrored arcs match analytic poses. Reverse braking is allowed. Raw effort retains overshoot before clipping. |
| [Single-speed shortcut](../tests/test_audit.py) | A gain-only repair on the dead-zone plant passes at 0.80 and fails at 0.20. |
| [Twin separation](../tests/test_compound.py) | Equal tickets, identical wrong-side transcripts and different targeted readings on mirrored pairs. Swapping the distinct delays fails on tick one. |
| [Reference isolation](../tests/test_reference.py) | The solver runs on decoded public messages in an isolated Python import environment and passes all 16 assignments. |

The benchmark is a deterministic simulation. It cannot establish real hardware tolerances. This audit does not freeze an evaluation set or certify operating-system isolation.

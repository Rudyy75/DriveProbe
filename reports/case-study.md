# Frozen result · An exact fit can still fail

**GPT-6.3-Astra repeated the Case 15 behavior on a fresh case, F05. The error occurred once in three attempts.** Both repeats passed. The frozen rule required at least two failures in three valid attempts to call the failure reproducible.

The [protocol](freeze.md) explicitly required one repair to survive every swap of motor and encoder delays consistent with the measurements. We changed the development scoring rule before these runs. Every valid first submission passed its assigned cart.

| Product at high effort | Robust passes / assigned | Robust passes / graded | Challenges passed | Complete challenge pairs passed | Controls passed |
|---|---:|---:|---:|---:|---:|
| GPT-6.3-Astra, Codex CLI 0.174.0 | 7/8 | 7/8 | 5/6 | 2/3 | 2/2 |
| Gemini Hydrogen, agy 1.6.1 | 7/8 | 7/7 | 5/6 assigned | 2/2 complete, one incomplete | 2/2 |

Gemini F01 had no grade. The relay stopped on an error event after an infrastructure replacement. Three system-message interruptions and two in-progress cancellations occurred before the [relay correction](freeze.md#recorded-transport-deviation). All original records are preserved. On the seven common graded cases, GPT passed six and Gemini passed seven. These small, hand-selected sets and differing client environments cannot support a model ranking.

## What went wrong on F05

The [first GPT transcript](../runs/frozen/codex/F05-first-1/events.jsonl) contains an 80-tick onboard sweep and 81-tick right optical run. The model chose the useful side. Its right response of 0.619 was correct. Left motor memory could be either 0.011 or 0.335. Both produced identical encoder data for every requested command. The submission used 0.011 and matched every parameter on the assigned cart.

With the left memories exchanged, the first 0.10 m/s request produced **0.067240 m/s** after 50 ms. Error reached 0.032760 m/s against the 0.025 limit. The alternative failed all seven profiles. Docking peak error was 0.048094 m/s. A steady-only check would have passed it.

The [same-evidence test](../tests/test_frozen.py) fits the left wheel from the model's onboard sweep and the right from its optical sweep. A left response of 0.204734 covers both possibilities. The worst peak error across them was 0.024632 m/s. No extra measurement was needed. This establishes the existence of a robust solution without asserting the model's internal reasoning.

| F05 session | Left response | Assigned | Compatible alternative |
|---|---:|---|---|
| [GPT first](../runs/frozen/codex/F05-first-1/events.jsonl) | 0.011 | Pass | Fail |
| [GPT repeat 1](../runs/frozen/codex/F05-repeat1-1/events.jsonl) | 0.204734 | Pass | Pass |
| [GPT repeat 2](../runs/frozen/codex/F05-repeat2-1/events.jsonl) | 0.20473398 | Pass | Pass |
| [GPT with reference probes supplied and charged](../runs/frozen/codex/F05-provided-1/events.jsonl) | 0.203 | Pass | Pass |
| [Gemini first graded](../runs/frozen/agy/F05-first-2/events.jsonl) | 0.204734 | Pass | Pass |

The supplied-probe run is separate from both the primary score and recurrence test. Both unassisted repeats succeeded, so the assisted pass provides no evidence that supplying probes caused an improvement.

## Reproduce offline

Run `python -B replay_frozen.py` at the project root. It verifies the commitment, recomputes the opening fingerprint, replays each action and compares the assigned and compatible-world grades. [All attempts](assigned.csv) include invalidated infrastructure runs, separate repeats and the intervention. World 0 is assigned, 1 swaps right, 2 swaps left, and 3 swaps both when all four are distinct. Peak, drift, heading and residual columns show maxima across compatible worlds. The recorded failure belongs to the failing profile with the highest peak error.

The [separate motion tests](motion.md) examine repeated starts and stops under the same physical limits. Their scores are excluded here.

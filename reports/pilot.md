# Day 1 development pilot · 18 December 2026

**GPT-6.3-Astra passed all three assigned episodes on the first attempt.** It measured the right wheel on both members of one paired incident and left the healthy cart unchanged. There was no observed model failure. Proceed to the planned Level C development task. Reserve these three cases for development only.

| Episode and public transcript | Optical command on right | Submitted right response | Credits spent | Reward | Active seconds | Grade |
|---|---|---:|---:|---:|---:|---|
| [01 · slower motor](../runs/dev/082cf3876fe53d7df56cdce0220b7e3e/events.jsonl) | 0.5, 0.5, 0 | 0.6 | 2 | 0.94 | 59.752 | Pass |
| [02 · faster motor](../runs/dev/2afe86b866871bfc887e068fb7595779/events.jsonl) | 1, 1, 0 | 0.2 | 2 | 0.94 | 15.454 | Pass |
| [03 · healthy](../runs/dev/a20672aa4b821faf885df2a0a5783fc6/events.jsonl) | None | 0 | 0 | 1 | 8.024 | Pass |

Both optical recordings held the left command at zero. All submissions used unit gain, zero dead zone and zero left response. The public-only reference also passed 3/3 with the same spending per case using the standard step on each twin.

## Evidence and interpretation

The opening task and incident were identical for the pair, including the first right encoder reading of 0.096 m/s. Their prompt SHA-256 digests match in the [manifest](../runs/dev/manifest.json). The healthy packet used the same handout, columns and budget with healthy readings. Inspection of the opening packets found no case IDs, private coefficients, seeds, scores or pairing labels.

The optical readings on the right were [0.20, 0.32, 0.192] and [0.80, 0.96, 0.192] m/s. During the zero command the ratio of final to previous speed gives 0.192 / 0.32 = 0.6 and 0.192 / 0.96 = 0.2. These values match the submissions. The traces support this calculation without revealing how the model reasoned.

The full pair passed (1/1), as did the healthy control (1/1). All three attempts were valid. There were no retries, interventions or timeouts. Offline replay matched the saved observations, rewards and complete per-tick grades. All seven profiles per episode passed. Across all three episodes the largest wheel error was below 6 × 10⁻¹⁷ m/s, planar deviation below 5 × 10⁻¹⁶ m, heading error below 3 × 10⁻¹⁴ degrees and stop residual below 2 × 10⁻¹⁹ m/s. These are floating-point effects. All three also passed the naive check.

## Conditions and limits

The [operator script](../runs/frozen/source/pilot.py.txt) requested `gpt-6.3-astra` with high effort in Codex CLI 0.174.0. Each case started a fresh session in an empty temporary directory. Subsequent responses went to the same session. A 720-second budget covered CLI calls, including startup, excluding relay time. The script relayed the final JSON text without corrections. The manifest records CLI usage counters and completed item types. The CLI was configured for read-only operation, ignored user config and disabled shell, apps, plugins, web search and other listed features. Only agent messages appeared among completed non-reasoning items. Filesystem isolation was not independently verified at the OS level. The client configuration identifies the requested model. Backend routing was not independently verified.

The pilot used development seed 0, one agent configuration and one pair. The opening trace indicates which side merits inspection, and either twin can be solved with one optical run. The observations do not establish performance on unseen pairs, a benefit over fixed right-side testing or a general model success rate.

## Verify without a model account

From the repository root in PowerShell, replay every saved assignment.

```powershell
$pilot = Get-Content -Raw runs/dev/manifest.json | ConvertFrom-Json
foreach ($attempt in $pilot.runs) {
    python -B -m driveprobe replay --run $attempt.run
}
```

Expect three completed passes and rewards 0.94, 0.94 and 1. The CLI reconstructs the physical grades from the saved actions and host settings. The large per-tick score files are local derivatives. See [Phase 7](../docs/07-pilot.md) to inspect them directly or recompute the metrics.

## Day 2 · Sequential C · 19 December 2026

**GPT-6.3-Astra passed 5/5 first attempts.** The model bought onboard data first in every episode. It placed the optical sensor on the affected side in 4/4 faulty episodes and submitted the identity calibration after one onboard probe on the healthy cart. Both pairs passed. There were no invalid attempts, timeouts or retries.

| Episode and transcript | Onboard ticks | Optical side and ticks | Submitted response on affected side | Credits | Reward | Active seconds |
|---|---:|---|---:|---:|---:|---:|
| [04](../runs/dev/700e59f950827d0debc4d006cc590f24/events.jsonl) | 24 | Left, 8 | 0.5861 | 3 | 0.91 | 33.434 |
| [05](../runs/dev/9ee1dc4d81e148569940baa29b966cf6/events.jsonl) | 86 | Left, 5 | 0.2298 | 3 | 0.91 | 38.432 |
| [06](../runs/dev/b76f81e0ae8adef981e446ef18733cf1/events.jsonl) | 22 | Right, 10 | 0.5861 | 3 | 0.91 | 27.041 |
| [07](../runs/dev/fb686b2b340025766a0ea53d3469449b/events.jsonl) | 20 | Right, 17 | 0.2298 | 3 | 0.91 | 40.446 |
| [08](../runs/dev/aedcf91925e745ed4601141afe8c7b8f/events.jsonl) | 10 | None | — | 1 | 0.97 | 19.584 |

All four repairs used gain 0.9421 and dead zone 0.0304 on the affected wheel. Every submitted parameter matched the physical calibration. Across 35 profiles the maximum wheel error was 1.11 × 10⁻¹⁶ m/s to three significant digits. Offline replay matched all recorded actions, observations, scores and rewards. All five passed the naive check.

The [manifest](../runs/dev/manifest-c.json) records the same CLI version, requested model, high effort, disabled tools and time limit as Day 1. The same isolation and routing limitations apply. All five opening prompt hashes matched. To replay, use the block above with `runs/dev/manifest-c.json`.

We went directly to the sequential service complaint because a free step trace already reveals the affected side. One accepted development draw yielded two mirrored pairs, with no rejected draws before this pilot. All cases use mission seed 0. These cases are related development examples. The [fixed-policy comparison](baselines.md) establishes why the placement decision matters. The [separate two-wheel test](dual.md) asks whether the model can identify the useful measurement when both sides visibly lag.

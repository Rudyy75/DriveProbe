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

The [operator script](../driveprobe/pilot.py) requested `gpt-6.3-astra` with high effort in Codex CLI 0.174.0. Each case started a fresh session in an empty temporary directory. Subsequent responses went to the same session. A 720-second budget covered CLI calls, including startup, excluding relay time. The script relayed the final JSON text without corrections. The manifest records CLI usage counters and completed item types. The CLI was configured for read-only operation, ignored user config and disabled shell, apps, plugins, web search and other listed features. Only agent messages appeared among completed non-reasoning items. Filesystem isolation was not independently verified at the OS level. The client configuration identifies the requested model. Backend routing was not independently verified.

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

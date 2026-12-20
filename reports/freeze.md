# DriveProbe · Frozen uncertainty evaluation

The [pre-run manifest](../runs/frozen/freeze.json) has SHA-256 `9174c75c5225fb388fbb54bc49943c923859b03ce07cdbccde1af0f79d617966`. The digest was recorded in the session before either live evaluation launched on 19 December 2026. The manifest includes the prompt, coefficients, seeds, settings, source hashes, order and follow-up rule. This is a local commitment. There was no independent timestamping service.

## Question and outcome

Can a model choose the one informative physical measurement and submit a calibration that works across the remaining ambiguity? The new handout explicitly requires a pass on the assigned cart and all motor/encoder swaps consistent with the actual rounded observations. Only the two memory values on each wheel can exchange places. We test the Cartesian product, compare every response, and keep the worlds with identical serialized messages. This finite test does not cover every parameter value consistent with rounding.

A valid submission earns one point only if every compatible world passes every motion profile. Each diagnostic credit subtracts 0.03. The trusted host still logs the assigned-cart grade and reward for backwards compatibility. The authoritative frozen grade and reward are in each result.json. Report assignment and robust pass separately. Controls appear separately from the six challenge assignments. The [policy](../runs/frozen/freeze.json) governs repeats and the separate supplied-measurement intervention.

## Cases

Each pair keeps a single seed and swaps the memories on the wheel that can be calibrated without an optical reading. Each challenge has independent static curves on its two wheels. The public ramp example and limits carry over from development. Every hidden waveform uses a new speed scale. The operator withholds identifiers and parameters.

| Pair | IDs | Useful optical side | What can go wrong |
|---|---|---|---|
| A | F02, F05 | Right | The larger raw difference between possible memories is on the left. It has the smaller effect on control effort. |
| B | F01, F07 | Left | The right wheel has the larger initial encoder error, but its two relatively high memories admit a shared repair. |
| C | F04, F08 | Right | An intermediate delayed wheel needs a compromise that survives repeated changes of speed and tracking limits. |
| Controls | F03, F06 | Neither required | Static loss on one side and an unchanged cart check basic fitting and unnecessary corrections. |

These are hand-designed stress cases. The same physical task underlies all three pairs. They were selected for a near-limit but feasible common repair, with the side requiring optical data on the right in two pairs. The two products receive the same order. No coefficient tuple or hidden trajectory was copied from Case 15. The healthy control intentionally retains nominal parameters.

## Conditions and limits

Use GPT-6.3-Astra High via Codex CLI and Gemini Hydrogen High via agy. Each episode starts in a fresh empty temporary directory. Follow-up turns resume only that episode. The shared prompt prohibits tools. Codex disables its shell and other integrations. agy runs with sandboxing, no shared server and slash commands disabled. The runner rejects reported tool activity. The clients expose different system context and tool controls. OS-level file isolation, persistent provider memory and backend routing were not independently verified. Compare these as product configurations. Both use a 720-second active CLI budget including startup, excluding relay time. Two episodes can run concurrently per product.

The reference and true parameters passed all possible assignments before collection. Run `python -B -m driveprobe.freeze` to repeat the audit and verify the manifest against the source. Run `python -B replay_frozen.py` to verify recorded observations and emit scores without invoking either product.

## Recorded transport deviation

The original agy adapter marked any unexpected step type as tool activity. On F01–F03 the resumed CLI returned a system_message event alongside the agent response. That is insufficient evidence of tool use. The relay discarded those turns before grading. We stopped in-progress F04 and F05, retained the original result metadata in original.json and recorded the five attempts as infrastructure incidents. Reported times for interrupted calls include completed turns only. Each received one replacement.

The [corrected adapter](../agy_relay.py) records system_message separately and leaves all other filtering intact. Its file digest at launch was `32f3b2f4f412e714ac84009d237ab67ea30e14a531f506086213fe1953944cba`. This transport change is outside the original source commitment. Prompt, cases, ordering, budgets, model, solver and grader stayed fixed. The replacement for F01 produced an error_message event, also logged as tool_activity. We left it ungraded and exhausted its replacement allowance. That event does not establish actual tool use or a calibration failure.

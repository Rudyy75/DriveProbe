# Fixed versus adaptive measurements on sequential C

One development draw, mirrored across both sides. The [host](../driveprobe/cli.py) supplies three credits per episode. Each cell below is a physical grade over seven motion profiles. The control is reported separately.

| Policy | 04 left slow | 05 left fast | 06 right slow | 07 right fast | 08 healthy | Credits per fault / healthy |
|---|---|---|---|---|---|---|
| Identity | Fail | Fail | Fail | Fail | Pass | 0 / 0 |
| Single-point gain | Fail | Fail | Fail | Fail | Pass | 1 / 1 |
| Fixed left | Pass | Pass | Pass | Fail | Pass | 3 / 3 |
| Fixed right | Pass | Fail | Pass | Pass | Pass | 3 / 3 |
| Adaptive reference | Pass | Pass | Pass | Pass | Pass | 3 / 1 |
| Privileged oracle | Pass | Pass | Pass | Pass | Pass | 0 / 0 |

The gain policy divides each settled encoder reading by the 0.30 step command. The fixed policies buy an onboard step and then a sweep on a predetermined side. They use the same fit as the adaptive solver. When missing an optical reading, the fit takes the larger of the two possible motor memories. The oracle reads the private coefficients.

**The best fixed schedule can pass three of the four faulty cases.** [Enumeration](../baselines/schedules.py) found 156 legal standard schedules with an upper bound of two and 110 with an upper bound of three. The two fixed policies attain three. Neither can distinguish the opposite-side pair, whose first-tick passing intervals are disjoint. With only three credits even a custom fixed plan can instrument at most one side. The [calculation](../docs/09-schedules.md) counts standard schedules only.

This bound applies to one deterministic schedule and decision rule held fixed across cases. Different independent model sessions can get lucky with different schedules. Their actual sensor choices are recorded in the [pilot](pilot.md). No population success rate follows from this single draw.

Reproduce offline with `python -B -m baselines.schedules`. The [tests](../tests/test_schedules.py) check counts and costs.

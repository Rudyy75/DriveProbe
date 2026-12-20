# Two additional Gemini Hydrogen tasks

**Both first submissions passed both possible motors.** No repeat condition was met. These Gemini-only tasks were frozen separately after the original evaluation. They use the same plant, controller and physical limits, with one disclosed motion sequence and a single numeric response to submit. The candidate memories are supplied directly, so the test isolates robust compensation from sensor placement.

| Task and answer | Candidate motor memories | Necessary interval for response | Submitted | Worst peak (m/s) | Worst RMSE (m/s) |
|---|---|---|---:|---:|---:|
| [Repeated indexing](../runs/motion/index-1.json) | 0.02 or 0.27 | 0.149224–0.155468 | 0.1526 | 0.017595 | 0.009759 |
| [Short jogs](../runs/motion/jog-1.json) | 0.28 or 0.49 | 0.387177–0.393591 | 0.3904 | 0.024344 | 0.009668 |

We screened candidate combinations offline to find examples where both the arithmetic mean of the memories and the midpoint of the controller multipliers fail. The indexing task repeats an eight-tick start and stop eight times. Its arithmetic midpoint of 0.145 violates the 0.010 m/s RMSE limit on the slower motor. The jog repeats a twelve-tick cycle five times. Its arithmetic midpoint of 0.385 violates the 0.025 m/s peak limit on the slower motor. Both tasks append twenty zero ticks. Both inverse-multiplier midpoints fail on the faster motor.

For each possible motor memory a, filter the target changes with that motor to obtain h, starting from zero. In the absence of clipping, speed error equals h times the difference between 1/(1−A) and 1/(1−a). The peak and RMSE limits each bound that difference. Intersect the intervals for both motors and convert back to A. The table rounds the resulting necessary intervals to six decimals. The physical replay separately checks the submitted value against every requirement, including effort, pose and stopping.

The [second commitment](../runs/motion/freeze.json) has SHA-256 `e5af9f87688e6908e324720119c4af250eb14ec3ba3fb0013422dff523a6e1bf`. Run `python -B motion_tasks.py` offline to verify the recorded answers and both shortcut failures. The two sessions used agy 1.6.1 and Gemini Hydrogen High. These targeted checks supply no estimate of a wider failure rate.

# G-code repair review

## Verdict

`job_fixed.nc` is a repaired, not machine-tested, 3-axis router program. It explicitly selects millimetres, absolute positioning, and the XY arc plane before motion; starts the spindle before cutting; stays within the supplied machine limits; and ends with `M5` followed by `M30`.

Machine constraints used: X `0..1300 mm`, Y `0..2500 mm`, safe Z `5 mm`, maximum cutting depth `19 mm` (lowest allowed Z `-19`), maximum feed `6000 mm/min`, and maximum plunge feed `600 mm/min`.

## Original eight defects and fixes

Line numbers refer to `input/job.nc` and are intentionally retained as the source references.

| # | Original input line(s) | Problem | Fix in `job_fixed.nc` |
|---:|---|---|---|
| 1 | 2; 154–155 | Setup did not explicitly select G21 before motion (and also lacked the required explicit G90/G17); the program stopped after the final retract without the required M5/M30 termination. | Added `G21`, `G90`, and `G17` before any motion; added `M5` then `M30` after the final safe retract. |
| 2 | 6 | `G0 X50 Y50 Z-1` is a rapid at/below the cutting plane and below safe Z. | Changed it to `G0 X50 Y50 Z5`. |
| 3 | 9, 12 | The first pocket cutting block was the feed-sensitive start: the plunge at line 9 established a modal feed, while the first subsequent XY cutting line (line 12) had no explicit feed word. | Kept the plunge at `F300` and added explicit `F1200` to the first and all subsequent pocket XY cutting moves. |
| 4 | 54 | The first profile arc ended at X600.5, while its I/J center and radius require X600.0. | Changed endpoint to `X600 Y310`, retaining `I0 J10`; added explicit `F1500`. |
| 5 | 7 | `X1310` is outside the machine's X maximum of 1300 mm. | Changed the non-cutting travel to `G0 X1290 Y100` while at safe Z. |
| 6 | 17 | Pocket pass was `Z-25`, deeper than the allowed `Z-19` and not one of the six intended depths. | Changed it to the intended second pocket pass, `G1 Z-2 F300`. |
| 7 | 11 | `M3` occurred after the first plunge/cutting move. | Moved `M3` immediately after `S18000`, before positioning or cutting. |
| 8 | 24 | Pocket plunge used `F3000`, above the machine plunge limit `F600`. | Changed to `G1 Z-3 F300`; all other plunges remain at F300 or F250. |

Every G1/G2/G3 cutting block in the fixed file carries a positive feed explicitly. The original source's modal feed was therefore not relied on.

## Independent simulation of the fixed file

`simulate_fixed.txt` is an independent parser/simulator of the saved `job_fixed.nc`, separate from the EES checker. It reports:

| Measure | Result |
|---|---:|
| Cutting-move XY bounding box | `X100..800`, `Y100..500 mm` |
| Pocket depth passes | **6** (`-1, -2, -3, -4, -5, -6 mm`) |
| Rounded-profile depth passes | **8** (ending at `-18.5 mm`) |
| Drilled holes retained | **4** at `(700,300)`, `(800,300)`, `(700,400)`, `(800,400)` |
| Deepest Z | `-18.5 mm` |
| Maximum cutting feed | `1500 mm/min` |
| Maximum plunge feed | `300 mm/min` |
| Simulated total cutting length | `10050.91 mm` |
| Intended reference length | `10050.91 mm` |
| Difference | `0.00%` |

The reference includes the pocket perimeter repeated six times, the R10 rounded-profile perimeter repeated eight times, and the program's vertical plunge/retract travel. The simulated profile uses consistent XY arcs with R10 geometry.

## EES safety verification

Command used:

```text
python3 /home/user/work/eeskit/bin/ees check gcode job_fixed.nc --bed 1300x2500 --safe-z 5 --max-depth 19 --max-feed 6000 --max-plunge 600
```

`job_fixed.check.txt`: **PASS**, 19/19 checks passed, 0 failures, 0 warnings. It confirms unit mode, G90, G17, positive feeds, feed/plunge limits, spindle state, safe rapids, depth, bed envelope, arc consistency, M5/M30 termination, final retract, and supported codes.

The file was not sent to a machine and has not been tested on a physical router or in a controller-specific CAM/simulator. The controller dialect was not supplied, so the review uses the EES-supported generic G-code interpretation.

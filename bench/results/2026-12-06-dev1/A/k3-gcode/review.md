# G-code repair review

- **Input:** `input/job.nc`; **output:** `job_fixed.nc`.
- **Units/frame:** millimetres, absolute coordinates, XY (`G17`), bed X0..1300/Y0..2500, safe Z5 mm, maximum cutting depth 19 mm. Controller dialect was not specified; the program uses the supported generic G-code dialect and has not been sent to a machine.

## Seeded defects and fixes

| # | Original input line(s) | Defect | Fix in `job_fixed.nc` |
|---:|---|---|---|
| 1 | 2, 155 | Setup omitted `G21`; program ended with `%` instead of the required spindle-off/program-end sequence. | Added `G21`, `G90`, and `G17` before motion; ended with `M5` then `M30` before `%`. |
| 2 | 6 | `G0 X50 Y50 Z-1` is a rapid below safe Z and also makes an unnecessary out-of-path move. | Removed the rapid; all XY rapids in the fixed file occur at Z5. |
| 3 | 12 | First in-plane pocket cutting move after spindle start (`G1 Y160`) had no explicit feed word. | Added `F1200`; every cutting move now carries a positive feed. |
| 4 | 54 | First profile arc ended at `X600.5`, inconsistent with the R10 arc defined by `I0 J10`. | Changed endpoint to `X600 Y310`; the same consistent arc is used on all eight profile passes. |
| 5 | 7 | Rapid commanded `X1310`, outside the bed. | Removed the non-cutting out-of-bed rapid rather than silently clamping it. |
| 6 | 17 | Pocket pass was `Z-25`, deeper than the 19 mm limit and not one of the six intended depths. | Changed it to the missing `Z-2` pass; pocket depths are now -1 through -6 mm. |
| 7 | 11 | `M3` spindle start occurred after the first plunge/cutting move. | Moved `M3` before the first plunge. |
| 8 | 24 | Pocket plunge used `F3000`, above the 600 mm/min plunge limit. | Changed plunge feed to `F300`. |

## Independent fixed-file simulation

The fixed file was parsed and simulated independently after writing it. Cutting locations include the XY locations of drilling plunges.

| Check | Result |
|---|---:|
| Cutting-move XY bounding box | X100..800, Y100..500 mm |
| Deepest Z | -18.5 mm |
| Pocket passes | 6 |
| Rounded-profile passes | 8 |
| Holes | 4 (8 depth plunges, two per hole) |
| Rapid moves below Z5 | 0 |
| Total cutting length | 10050.91 mm |

The reference length for the retained geometry is 10050.91 mm: pocket XY perimeter `6 x 320 = 1920.00`, rounded-profile XY perimeter `8 x 982.8319 = 7862.65`, plus the programmed cutting plunges (268.26 mm). The independent result differs by 0.00%, inside the 2% requirement.

`fixed.check.txt` records the EES safety check: all 19 checks pass, including units, absolute mode, XY plane, feeds, feed/plunge limits, spindle order, safe rapids, depth, envelope, 32 arc-consistency checks, termination, spindle-off, and final retract. No motion is sent to a machine.

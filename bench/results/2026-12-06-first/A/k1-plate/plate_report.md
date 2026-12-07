# Mounting plate report

- **Format:** ASCII AutoCAD R12 DXF (`AC1009`), millimetres (`$INSUNITS = 4`)
- **Origin:** lower-left bounding-box corner `(0, 0)`
- **Geometry plane:** all entity Z values are `0`
- **Machine bed checked:** `1300 x 2500 mm`
- **Material thickness/tool diameter:** not specified; this file contains geometry only and does not assume either value.

## Measured geometry from the saved DXF

| Item | Measurement |
|---|---:|
| Bounding box X | `0.000 .. 240.000 mm` |
| Bounding box Y | `0.000 .. 160.000 mm` |
| Overall width x height | `240.000 x 160.000 mm` |
| Outer corner radius | `12.000 mm` |
| Mounting holes | 4 true circles, diameter `9.000 mm`, radius `4.500 mm` |
| Mounting-hole centres | `(20,20)`, `(220,20)`, `(220,140)`, `(20,140)` mm |
| Bore | 1 true circle, diameter `42.000 mm`, radius `21.000 mm`, centre `(120,80)` mm |
| Slots | 2 horizontal closed contours, `40.000 x 10.000 mm`, end radius `5.000 mm`; centres `(70,80)` and `(170,80)` mm |
| Pocket | `60.000 x 30.000 mm`, corner radius `3.000 mm`, centre `(120,125)` mm |

## Layer counts and cut lengths

Lengths are calculated from the LINE, ARC, and CIRCLE entities read back from `plate.dxf`; circle lengths use `2*pi*r` and arc lengths use `r * sweep`.

| Layer | Entity count | Entity breakdown | Total cut length (mm) |
|---|---:|---|---:|
| `OUTLINE` | 8 | 4 LINE, 4 ARC | **779.40** |
| `HOLES` | 13 | 5 CIRCLE, 4 LINE, 4 ARC | **427.88** |
| `POCKET` | 8 | 4 LINE, 4 ARC | **174.85** |
| **TOTAL** | **29** | 12 LINE, 12 ARC, 5 CIRCLE | **1,382.12** |

Expected contour lengths are also present in the saved-file measurements: each slot is `91.42 mm`, and the pocket is `174.85 mm`.

## Verification

`plate.check.txt` was produced by:

```text
python3 /home/user/work/eeskit/bin/ees check dxf plate.dxf --clean --bed 1300x2500
```

Result: **PASS** — 14 checks passed, 0 failed, 0 warnings. It also reported 9 closed contours, no open ends, no duplicate entities, no overlaps, and no degenerate geometry.

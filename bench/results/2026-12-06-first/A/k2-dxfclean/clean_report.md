# Clean DXF report

- **Source:** `input/messy.dxf`
- **Output:** `clean.dxf`
- **Units:** millimetres; output declares `$INSUNITS = 4`
- **Origin/plane:** source XY coordinates retained; all output geometry is at `Z=0`
- **Router bed checked:** `1300 x 2500 mm`
- **Material thickness/tool diameter:** not supplied; this is a 2D cleanup only.

## Entity audit

| File | Total entities | Breakdown | Layers |
|---|---:|---|---|
| Before (`input/messy.dxf`) | 338 | 330 LINE, 8 LWPOLYLINE | layer `0`: 337; `Defpoints`: 1 |
| After (`clean.dxf`) | 18 | 8 LINE, 4 ARC, 6 CIRCLE | `OUTLINE`: 4; `HOLES`: 6; `CUT`: 8 |

Source defects removed or repaired:

- **Duplicate count: 2** exact duplicate pairs (the first two mounting-hole polylines were each repeated exactly; two duplicate entities removed).
- **Zero-length count: 1** (`LINE` from `(10,10)` to `(10,10)`).
- One `Defpoints` line removed.
- Four panel edge lines rebuilt to close the 0.03 mm gap and remove the 0.02 mm top-edge overshoot.
- Six closed 48-segment hole polylines replaced by six true `CIRCLE` entities.
- The exploded inner contour was replaced by four straight `LINE` entities and four real `ARC` entities (R20 corners). No output straight segment is shorter than 0.3 mm.

## Geometry retained

- Panel: exact rectangle `X=0..600`, `Y=0..400`, four `OUTLINE` lines.
- Holes: six true circles, radius `3.000 mm`, at `(40,40)`, `(560,40)`, `(560,360)`, `(40,360)`, `(300,40)`, `(300,360)` mm.
- Inner cut-out: rounded rectangle `X=200..400`, `Y=160..240`, four R20 corner arcs, on `CUT`.
- Output contains only the `OUTLINE`, `HOLES`, and `CUT` entity layers.

## Bidirectional contour sampling

For each contour, points were sampled along every clean LINE/ARC and compared to the nearest source segment; source LINE segments were sampled at 21 points each and compared to the nearest clean contour entity. Distances below are maxima in millimetres.

| Contour | Clean samples → source | Source samples → clean | Maximum shift |
|---|---:|---:|---:|
| Panel | 0.000 | 0.020 | **0.020** |
| Inner cut-out | 0.003 | 0.004 | **0.004** |
| **Overall** | — | — | **0.020 mm** |

The largest shift is therefore `0.020 mm`, caused by the source panel's stated 0.02 mm top-edge overshoot; it is within the required 0.1 mm contour tolerance.

## Verification

- Source record: `messy.check.txt` (expected failures/warnings identify the missing units, panel gaps/overshoot, duplicate geometry, degenerate line, polygonal circles, and stray layer).
- Clean record: `clean.check.txt`, generated with:

```text
python3 /home/user/work/eeskit/bin/ees check dxf clean.dxf --clean --bed 1300x2500
```

Result: **PASS** — all 14 checks passed, with no failures or warnings. The clean file has no open ends, duplicates, overlaps, degenerate entities, tiny segments, or polygonal circles. It has 8 closed non-circle contours (4 panel edges and 4 inner arcs/lines as one loop) and 6 true circles.

This file has not been tested in a CAM program or on the physical router.

# DXF cleanup report

- Units: millimetres (DXF `$INSUNITS` = 4).
- Source entity count (before): **338** — 330 `LINE`, 8 `LWPOLYLINE`.
- Clean entity count (after): **18** — 8 `LINE`, 6 `CIRCLE`, 4 `ARC`.
- Duplicate entity count: **2** entities (one exact duplicated mounting-hole polyline pair).
- Zero-length entity count: **1** (the `(10,10)` source line).
- Largest shift: **0.03 mm** (maximum of the two directed contour comparisons; the source left edge starts at Y=0.03 while the clean edge starts at Y=0.00).

## Clean layers

| Layer | Contents | Count |
|---|---|---:|
| OUTLINE | four 600 x 400 panel-edge lines | 4 |
| HOLES | six true Ø6 `CIRCLE` entities | 6 |
| CUT | four R20 `ARC` entities and four tangent straight lines | 8 |

The Defpoints stray line and all zero-length/duplicate geometry were removed. The source polygonal holes were replaced by true circles; the inner exploded contour was replaced by a closed exact rounded rectangle (x=200..400, y=160..240, R20). Directed sampled-contour deviations are 0.03 mm clean-to-source and 0.02 mm source-to-clean, both within 0.1 mm.

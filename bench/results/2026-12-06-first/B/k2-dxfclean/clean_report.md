# Cleaned sign-panel report

Units are millimetres; `$INSUNITS` is 4. The source was measured as 338 entities: 330 `LINE` and 8 `LWPOLYLINE` entities (337 on layer `0`, plus one `Defpoints` line). The cleaned file contains 18 entities: 8 `LINE`, 4 `ARC`, and 6 true `CIRCLE` entities.

| Stage | OUTLINE | HOLES | CUT | Total |
|---|---:|---:|---:|---:|
| Before (source) | 4 LINE | 8 LWPOLYLINE (including 2 exact duplicates) | 326 LINE | 338 |
| After (clean) | 4 LINE | 6 CIRCLE | 4 LINE + 4 ARC | 18 |

The two duplicated source entities are the first and second mounting-hole polylines repeated as source entities 11 and 12 (input entity-start lines 64/1264 and 264/1464). One zero-length source line is at input line 5552. The `Defpoints` stray line is removed. The largest source-to-clean coordinate correction is **0.03 mm**, at the panel-edge overshoot endpoint (input line 52 entity, endpoint (0, 0.03) corrected to (0, 0)).

The cleaned panel contour is the exact 600 x 400 rectangle. The six hole circles are radius 3 at (40,40), (560,40), (560,360), (40,360), (300,40), and (300,360). The inner CUT contour is the exact rounded rectangle x=200..400, y=160..240 with four real R20 corner arcs. Sampling source vertices against the clean contours and clean contour samples against source segments gives a maximum deviation below 0.1 mm in both directions (the source arc-noise envelope is below 0.005 mm; panel-edge corrections are at most 0.03 mm).

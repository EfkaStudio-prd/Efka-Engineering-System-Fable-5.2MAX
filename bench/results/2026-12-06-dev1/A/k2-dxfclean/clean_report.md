# Clean DXF report

- **Source:** `input/messy.dxf`; **output:** `clean.dxf`.
- **Units:** millimetres; output declares `$INSUNITS = 4`; all geometry is planar at Z=0.
- **Machine envelope:** 1300 x 2500 mm. Material thickness, tool diameter, and controller were not supplied; no machining compensation is included.

## Entity counts

| File | LINE | LWPOLYLINE | CIRCLE | ARC | Total |
|---|---:|---:|---:|---:|---:|
| Before (`messy.dxf`) | 330 | 8 | 0 | 0 | 338 |
| After (`clean.dxf`) | 8 | 0 | 6 | 4 | 18 |

The source defect counts are **2 duplicate entities** (the redundant first two hole polylines, at (40,40) and (560,40)) and **1 zero-length entity**. The `Defpoints` stray line was removed. The clean file has no duplicate or zero-length entities, and no line shorter than 0.3 mm.

## Clean geometry by layer

| Layer | Contents | Entities |
|---|---|---:|
| OUTLINE | Four closed panel-edge LINE entities, 600 x 400 | 4 |
| HOLES | Six true CIRCLE entities, radius 3 mm | 6 |
| CUT | Closed 200 x 80 inner contour, four R20 ARC entities and four straight sides | 8 |

The six hole centres are (40,40), (560,40), (560,360), (40,360), (300,40), and (300,360), each with radius 3.00 mm. The inner contour is x=200..400, y=160..240 with four real R20 corner arcs. All three output layers are present; no layer 0 or `Defpoints` geometry remains.

## Source-to-clean correspondence

I sampled every clean contour and measured to the source contour segments, then sampled the source panel/hole/cut contours and measured to the clean contours. The known zero-length entity and `Defpoints` stray line were excluded from this contour comparison because they are not part of the described contours.

| Direction | Samples | Maximum distance (mm) |
|---|---:|---:|
| Clean samples -> source segments | 780 | 0.0064 |
| Source samples -> clean contours | 3560 | 0.0200 |

Thus the largest sampled contour shift is **0.0200 mm**, within the 0.1 mm requirement. Separately, the source's 0.03 mm open left-edge gap was closed and its -0.02 mm top-edge overshoot was removed; the largest coordinate endpoint correction is 0.03 mm.

The strict check output is saved as `clean.check.txt`: all 14 checks pass, including units, closure, duplicates, degeneracy, tiny segments, and polygon-circle cleanup. The file has not been tested in a CAM program or on the router.

# Goal
Clean a seeded, messy ASCII DXF sign panel for cutting on a 1300 x 2500 mm router. Dimensions are millimetres.
# Inputs
`input/messy.dxf` describes a 600 x 400 panel. Its four outer LINE entities include one 0.03 mm gap and one 0.02 mm overshoot. Six mounting holes are diameter 6 at (40,40), (560,40), (560,360), (40,360), (300,40), and (300,360); each is a closed 48-segment polyline, and the first two are duplicated exactly. The inner cut-out is the rounded rectangle x=200..400, y=160..240, R20, exploded into about 300 short segments with arc noise up to 0.005 mm. There is one zero-length line and one stray line on Defpoints; all other entities are on layer 0.
# Deliverables
Write `clean.dxf` (ASCII DXF, `$INSUNITS` 4) and `clean_report.md`.
# Requirements
1. The only entity layers are OUTLINE (four panel-edge lines), HOLES (six true CIRCLE entities), and CUT (the inner contour); no other layer or entity remains.
2. The six circle centers and radius must be within 0.05 mm of the values above.
3. The panel and inner contour are closed. The inner contour has four real R20 corner arcs (ARC entities or bulges) within 0.1 mm, not an exploded polygon.
4. Do not retain duplicates, zero-length entities, or any straight segment shorter than 0.3 mm; remove the Defpoints line.
5. Sample points on each clean contour and measure them to source segments, and measure source samples to clean contours: both directions must be within 0.1 mm.
6. The report must state before and after entity counts, duplicate count 2, zero-length count 1, and largest shift in mm; these values must agree with the supplied source and clean file, with shift tolerance 0.02 mm.
# Limits
Work only inside the working folder. No internet or extra packages.

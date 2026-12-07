# Goal
Create a cut-ready ASCII R12 DXF mounting plate for a 3-axis router bed 1300 x 2500 mm, in millimetres.
# Inputs
No geometry input is supplied. The plate is 240 x 160 with lower-left bounding-box corner (0,0) and R12 outside corner fillets. Four through holes diameter 9 are centered at (20,20), (220,20), (220,140), (20,140). A diameter-42 bore is centered (120,80). Two horizontal slots are overall 40 x 10, with full-radius ends, centered (70,80) and (170,80). A 60 x 30 rectangular pocket centered (120,125) has R3 corners.
# Deliverables
Write `plate.dxf` (ASCII DXF, millimetres, `$INSUNITS` 4) and `plate_report.md`. The report states bounding box, entity counts per layer, and total cut length per layer in millimetres to two decimals.
# Requirements
1. Use only layers OUTLINE (outer contour), HOLES (the five true CIRCLE entities and both slots), and POCKET (pocket contour); no other geometry or layers.
2. Every contour is closed using LINE and ARC entities or closed bulge polylines, and all Z values are zero.
3. There are no duplicate or zero-length entities.
4. The overall bounding box is exactly X 0..240 and Y 0..160 within 0.001 mm.
5. Mounting radii are 4.5, bore radius 21, slot-end radius 5, outside radius 12, and pocket radius 3, with the stated exact centers.
6. Outline perimeter is 779.398 mm within 0.01; each slot perimeter is 91.416 mm within 0.01 with 40 x 10 bounding box; pocket perimeter is 174.850 mm within 0.01 with 60 x 30 bounding box.
7. Report figures agree with independent file measurements within 0.05 mm.
# Limits
Work only inside the working folder. No internet or extra installed packages.

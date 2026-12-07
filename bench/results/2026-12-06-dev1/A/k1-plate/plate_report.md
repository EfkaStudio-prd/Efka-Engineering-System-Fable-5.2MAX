# Mounting plate DXF report

- **Units:** millimetres (`$INSUNITS = 4`); **origin:** lower-left bounding-box corner (0,0); all Z values are 0.
- **Machine envelope checked:** 1300 x 2500 mm. Material thickness and tool diameter were not supplied and are not assumed; this is geometry-only cut data.

## Saved-file measurements

Independent measurements were taken from the saved `plate.dxf` (not from generator variables). The strict EES checker also passed all 14 checks; see `plate.check.txt`.

| Item | Measured |
|---|---:|
| Bounding box | X 0.00..240.00, Y 0.00..160.00 mm |
| Entity count | 9 total (5 CIRCLE, 4 closed POLYLINE) |
| OUTLINE perimeter | 779.40 mm |
| HOLES total cut length | 427.88 mm |
| POCKET perimeter | 174.85 mm |

### Entities by layer

| Layer | Entities | Contents | Total cut length (mm) |
|---|---:|---|---:|
| OUTLINE | 1 | 240 x 160 rounded contour, R12 | 779.40 |
| HOLES | 7 | 5 true CIRCLE entities; 2 horizontal slots | 427.88 |
| POCKET | 1 | 60 x 30 rounded contour, R3 | 174.85 |

## Feature checks

- Mounting circles: radius 4.50 mm at (20,20), (220,20), (220,140), (20,140).
- Bore: radius 21.00 mm at (120,80).
- Slots: centers (70,80) and (170,80), each 40 x 10 mm overall, end radius 5 mm, perimeter 91.42 mm each.
- Pocket: centered at (120,125), 60 x 30 mm overall, corner radius 3 mm, perimeter 174.85 mm.
- Outline bounding box is exactly 240 x 160 mm and its measured perimeter is 779.40 mm.
- No duplicate, zero-length, open, non-planar, polygon-circle, or out-of-bed geometry was reported by the strict checker.

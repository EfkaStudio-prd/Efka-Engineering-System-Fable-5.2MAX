# CNC program review

The repaired file is in millimetres and absolute XY, with the XY plane selected before any motion. A direct modal simulation of `job_fixed.nc` gives cutting-move XY bounds X=100..800 and Y=100..500, deepest Z=-18.5, six pocket depth passes, eight profile depth passes, 32 consistent R10 quarter-arcs, and total feed-move length 10050.91 mm (the reference geometry and pass structure give the same length; the figure includes feed plunges from the prior safe-Z position).

## Seeded defects and fixes

1. **Setup/termination defect — original lines 2 and 155.** The input omitted explicit `G21` millimetres and the required `M5`/`M30` termination. The fixed program begins with `G21 G90 G17` before motion and ends with `M5`, then `M30`.
2. **Unsafe rapid — original line 6.** `G0 X50 Y50 Z-1` rapids below the safe Z plane. It was removed; XY rapids now occur at Z5 or higher.
3. **First cutting move without an explicit feed — original line 12 (and subsequent modal-only pocket moves).** `G1 Y160` had no feed word. Every fixed cutting `G1`/`G3` line now carries a positive explicit feed.
4. **Inconsistent arc endpoint — original line 54.** `G3 X600.5 Y310 I0 J10` does not end on the R10 arc defined by that center offset. It is corrected to `G3 X600 Y310 I0 J10` (and the repeated profile passes use the same geometry).
5. **Out-of-bed X coordinate — original line 7.** `G0 X1310 Y100` exceeds the X1300 limit. The stray move was removed; the fixed path remains within X0..1300.
6. **Excessive depth — original line 17.** `G1 Z-25` exceeds the 19 mm maximum cutting depth. It is corrected to the second pocket pass, `G1 Z-2 F300`; the six pocket passes are now -1, -2, -3, -4, -5, and -6 mm.
7. **Spindle starts too late — original line 11.** `M3` followed the first plunge and cut. `M3` now precedes the first cutting move.
8. **Excessive plunge feed — original line 24.** `G1 Z-3 F3000` exceeds the 600 mm/min plunge limit. It is corrected to `F300`; all plunge feeds are at or below 300 mm/min.

## Constraint checks

- All rapid moves are at Z5; no rapid is below safe Z.
- Maximum programmed feed is 1500 mm/min, and maximum plunge feed is 300 mm/min.
- All profile arcs use G3 with center offsets of radius 10 and endpoints on those arcs.
- The file retains the 100 x 60 pocket, 300 x 200 R10 rounded profile, and four hole locations, followed by safe retracts and `M5`/`M30`.

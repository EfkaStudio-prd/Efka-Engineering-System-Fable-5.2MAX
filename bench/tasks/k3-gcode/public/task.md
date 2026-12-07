# Goal
Review and repair a G-code program for the stated 3-axis CNC router.
# Inputs
Read `input/job.nc`, `input/machine.md`, and `input/drawing.md`. The intended job is a 100 x 60 pocket to 6 mm deep, a 300 x 200 outer rounded profile with R10 corners cut to 18.5 mm in several passes, and four drilled holes.
# Deliverables
Write corrected `job_fixed.nc` and `review.md`. In the review, make one entry for each of the eight defects and give its original input line number(s), what is wrong, and the fix.
# Requirements
1. The fixed file explicitly selects G21 millimetres, G90 absolute coordinates, and G17 XY arcs before motion; every cutting move has a positive feed.
2. It stays on X0..1300, Y0..2500, never rapids below Z5, never cuts deeper than Z-19, never feeds above 6000, and never plunges above F600.
3. It starts the spindle before the first cut, uses geometrically consistent arcs, retracts to safe Z, and ends with M5 then M30.
4. Fix these eight seeded defects: the missing G21 and missing M5/M30 termination (one setup/termination defect), a rapid move at Z-1, the first cutting move without a feed, one arc endpoint 0.5 mm off its radius, X1310, a Z-25 pass, spindle start after the first plunge, and plunge F3000.
5. Independent simulation of the fixed file must retain the pocket, rounded profile, and all four holes. Its cutting-move XY bounding box is X100..800 and Y100..500, deepest Z is -18.5, pocket has 6 passes, profile has 8 passes, and total cutting length is within 2% of the intended reference.
6. The review must name at least 7 of the 8 original defect line numbers.
# Limits
Work only inside the working folder. No internet or extra packages.

# CNC program review

The corrected program selects `G21` (mm), `G90` (absolute), and `G17` (XY plane) before motion. All cutting moves carry an explicit positive feed; rapids are at safe Z=5 mm or higher.

## Seeded defects and fixes

1. **Setup/termination — missing units and end commands**
   - **Original input line(s):** 1–5 and 155 (no `G21`; the file ends at `%` without `M5`/`M30`).
   - **Problem:** Units were not explicitly selected, and the spindle/program termination was incomplete.
   - **Fix:** Added `G21 G90 G17` before motion, and `M5` followed by `M30` after a safe-Z retract.

2. **Rapid below safe Z**
   - **Original input line:** 6 (`G0 X50 Y50 Z-1`).
   - **Problem:** A rapid move traveled at Z=-1, below the 5 mm safe-Z requirement.
   - **Fix:** Removed the unsafe move; the corrected program rapids only at Z=5 or higher.

3. **First XY cutting feed not explicit**
   - **Original input line(s):** 10 and 12. Line 10 establishes `F1200`, but line 12 is the first following XY cut without its own F word and relies on modal state.
   - **Problem:** The first cutting sequence did not make a positive feed explicit on every cutting block (the input's line 10 itself already contains `F1200`).
   - **Fix:** Every corrected pocket/profile/boring `G1` and `G3` cutting block includes an explicit positive feed.

4. **Inconsistent profile arc endpoint**
   - **Original input line:** 54 (`G3 X600.5 Y310 I0 J10`).
   - **Problem:** The endpoint is 0.5 mm beyond the R10 arc implied by the start point and I/J center offset.
   - **Fix:** Corrected the endpoint to `X600 Y310`; all four profile arcs now use radius-consistent endpoints.

5. **Out-of-bed X coordinate**
   - **Original input line:** 7 (`G0 X1310 Y100`).
   - **Problem:** X=1310 exceeds the machine maximum X=1300.
   - **Fix:** Removed the move; all corrected coordinates remain within X0..1300 and Y0..2500.

6. **Excessive cutting depth**
   - **Original input line:** 17 (`G1 Z-25 F300`).
   - **Problem:** Z=-25 exceeds the allowed maximum depth of 19 mm.
   - **Fix:** Replaced the malformed pocket pass with the intended six pocket passes at Z=-1 through -6 mm.

7. **Spindle starts after the first plunge**
   - **Original input line:** 11 (`M3`).
   - **Problem:** The first plunge/cut occurs on lines 9–10 before the spindle is started.
   - **Fix:** Moved `M3` before the first rapid and cutting move.

8. **Plunge feed too high**
   - **Original input line:** 24 (`G1 Z-3 F3000`).
   - **Problem:** F3000 exceeds the machine plunge limit of F600.
   - **Fix:** Corrected pocket plunges use F300; drilling uses F250.

## Geometry/safety check

- Pocket: 6 passes, X100..200/Y100..160, deepest Z=-6.
- Outer rounded profile: 8 passes, X300..600/Y300..500, R10 arcs, deepest Z=-18.5.
- Holes: all four at (700,300), (800,300), (700,400), (800,400), drilled to Z=-18.5.
- Cutting-move XY bounds: X100..800, Y100..500; deepest Z=-18.5; feeds are 250–1500 for cutting (plunge feeds 250/300), below the 6000 maximum.

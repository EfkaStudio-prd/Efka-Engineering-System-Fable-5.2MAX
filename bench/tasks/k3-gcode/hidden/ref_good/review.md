# Review

1. Original lines 2 and 156: units setup G21 and M5/M30 termination were missing; restored G21 and final M5 then M30.
2. Original line 6: rapid XY travel at Z-1; changed to a safe-Z move and removed the unsafe traverse.
3. Original line 8: first plunge had no feed; added F300.
4. Original line 53: arc endpoint was 0.5 mm off its R10 geometry; restored X600.
5. Original line 7: X1310 was outside the bed; removed the move.
6. Original line 17: Z-25 exceeded maximum depth; restored the intended pass depth.
7. Original line 9: spindle started after the first plunge; moved M3 before cutting.
8. Original line 24: plunge feed F3000 exceeded 600; changed it to F300.

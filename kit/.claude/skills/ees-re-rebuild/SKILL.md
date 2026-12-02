---
name: ees-re-rebuild
description: Gates R6 to R8. Clean-room reconstruction from the spec, differential verification against golden vectors, and the release gate. Invoked by the user only.
argument-hint: "[case id]"
disable-model-invocation: true
---
# R6 Clean-room rebuild, R7 Differential verification, R8 Release gate

R6: implement only from SPEC.md and fixtures, in a separate project, through the build track (start at ees-spec with SPEC.md as the brief). Do not paste decompiled code, proprietary assets, logos or text.

R7: run the rebuild against the golden vectors. Byte or line diff for formats and G-code; tolerance tables for numeric output; screenshots at fixed widths for UI. Report the match rate and every mismatch with its cause in DIFF.md. Where exact vectors are missing, add metamorphic tests (scale, mirror, unit change).

R8: the user reviews provenance (what came from where), licence position, unknowns and the G7 checklist before anything is shared or used on a machine.

For CNC output: never send generated G-code to a machine before a dry-run review (bounds, feeds, tool, origin) signed off by the user.

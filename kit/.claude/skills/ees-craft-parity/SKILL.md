---
name: ees-craft-parity
description: Craft track gates C4 and C5. Compare our build with the reference, row by row, and decide whether it is ready. Use after the build passes verify, for anything made through the craft track.
argument-hint: "[slug]"
---
# C4 Parity check, C5 Ready

C4: go through craft/<slug>/PARITY.md one row at a time.
- SAME rows: run the same input through ours and compare with the evidence captured in STUDY.md. Outputs by byte or line diff; numbers with a stated tolerance; screens by screenshot at the same width. Record PASS, FAIL or NOT_RUN with the evidence path.
- DIFFERENT rows: show that the difference is the intended one.
- OUT rows: confirm nothing was built for them.
Do not open the reference's source to make a row pass. A FAIL goes back to ees-build with the observation ID.

C5: ready means all four hold.
1. Every SAME and DIFFERENT row is PASS, or waived by the user in writing.
2. Provenance statement in PARITY.md: no code, assets, logos or text taken from the reference; list of third-party parts with licences.
3. ees-review verdict is PASS.
4. The user runs /ees-ship for the release checklist.

Report the parity rate (rows passed of rows measured) and say plainly what was not measured.

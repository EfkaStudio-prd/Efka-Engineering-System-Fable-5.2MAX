---
name: ees-diagnose
description: Disciplined loop for bugs, wrong output, flaky or slow behaviour. Use when a fix attempt failed twice, when output numbers are wrong, or when the cause is unclear.
argument-hint: "[symptom]"
---
# Diagnose

1. Feedback loop first: one command that shows the problem in under 30 seconds.
2. Minimise: the smallest input and the smallest code path that still fail.
3. Hypothesise: list three candidate causes, rank them, and state the observation that would falsify each.
4. Instrument: add a log or a test for the top hypothesis. Run it. Record the result.
5. Fix the cause, not the symptom. Add a regression test that fails before the fix. Then probe the neighbours of the failing input: the same kind of value in its other shapes (several separators, no decimal part, a sign, surrounding spaces, empty, very large). Each one must give the documented result or the documented error type, never a raw exception. Add the neighbours to the test.
6. Clean up the instrumentation. Record cause and fix in docs/STATE.md, and propose an ADR if a decision changed.

For performance problems collect runtime evidence (profile, benchmark, trace) before changing code. A guess is not a measurement.

For wrong machine output (G-code, toolpaths, dimensions) compare against a known good file line by line before touching the generator.

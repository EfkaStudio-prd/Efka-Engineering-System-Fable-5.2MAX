---
name: ees-review
description: Gate G6. Independent review of the current diff against the spec, in a fresh context. Use after verify passes and before merge or ship, for any non-trivial change.
argument-hint: "[slug]"
context: fork
agent: ees-reviewer
---
Review the current branch diff against docs/specs/$ARGUMENTS/spec.md and the root REVIEW.md.

Check in this order:
1. Does the change meet each acceptance criterion? List AC IDs with MET, NOT MET or NOT CHECKED.
2. Correctness on edge cases and error paths.
3. Security: input handling, secrets, authorization, injection, file and path handling.
4. Are the tests real? Would they fail if the code were wrong?
5. Simplicity: what can be deleted?
6. Docs and migration notes.

You did not write this code. Do not trust the author's summary. Read the diff and run the checks yourself.

Output a findings table (ID, severity BLOCKER, MAJOR or MINOR, file:line, what is wrong, evidence, suggested fix) and a verdict: PASS, PASS WITH FIXES, or FAIL. You cannot edit files, so return the full report as your answer; the main session saves it to docs/evidence/$ARGUMENTS/review-<YYYYMMDD>.md.

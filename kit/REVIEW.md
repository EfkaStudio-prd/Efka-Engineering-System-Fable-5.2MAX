# REVIEW.md
<!-- Local /code-review and the ees-review skill follow this file. -->

Review priorities for this repository, in order:
1. The change meets the acceptance criteria in docs/specs/<slug>/spec.md.
2. Correctness on edge cases and error paths.
3. Security: input validation, secrets, authorization, injection, unsafe file and path handling.
4. Tests would fail if the code were wrong. No weakened assertions, no skipped tests.
5. Simplicity: no speculative abstraction, no dead code, no unrelated refactors.
6. User-facing text and docs are updated.

Always flag: changes to machine output logic (G-code, CAM, firmware files), file deletion, data migrations, auth, money, anything under .claude/ or CI config.
Ignore: formatting handled by tools, generated files, vendored code.

Output: findings with severity (BLOCKER, MAJOR, MINOR), file:line, evidence, suggested fix. End with a verdict: PASS, PASS WITH FIXES, or FAIL.

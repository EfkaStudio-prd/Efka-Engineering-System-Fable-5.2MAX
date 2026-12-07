---
name: verify
description: Gate G5. Run the full verification for the current change and save evidence. Runs before every commit except docs-only changes. Use whenever code changed and before claiming that something works.
---
# G5 Verify

Run in this order. Stop at the first failure and report it.

1. Format and lint
2. Typecheck or compile
3. Unit and integration tests
4. Build or package
5. Start the app and exercise the changed behaviour end to end. For UI: load the page and check the AC states. For a CLI: run the documented example. For a library: run the example program.
6. Secret scan on the diff (gitleaks, if installed)

The commands come from the "Commands" section of AGENTS.md. If a command is missing, report that step as NOT_RUN; do not invent one.

Write docs/evidence/<slug>/verify-<YYYYMMDD-HHMM>.md with a table: step, command, result (PASS, FAIL, NOT_RUN), key output lines, artifacts (screenshots, logs).

Rules
- PASS only comes from a command executed in this session, never from reading code.
- Never skip or weaken a failing step.
- For a bug fix the reported example is not enough: run at least three neighbouring inputs of the same family and list them in the evidence table.
- A fixture test is not proof that the real host works. Say which environment each result comes from.

## Run recipe (project specific)
<Record here how to build and launch this project from a clean environment.>

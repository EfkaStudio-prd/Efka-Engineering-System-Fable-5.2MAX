---
name: ees-ship
description: Gate G7. Release checklist that decides whether the app is ready for a real user. Invoked by the user only.
argument-hint: "[slug] [version]"
disable-model-invocation: true
---
# G7 Ship: Definition of Ready-to-Use

All ten must be PASS with evidence, or explicitly waived by the user in writing.

1. A fresh clone builds using only the documented commands.
2. Every acceptance criterion maps to a passing check (list AC and evidence path).
3. The app was exercised end to end and the evidence is saved.
4. Error paths give human-readable messages (bad input, missing file, no network).
5. Secret scan and dependency scan are clean, or the findings are accepted in writing.
6. Independent review verdict is PASS. Risky changes also have a second-model review.
7. A versioned artifact exists (installer, zip, container, or deploy URL) with a CHANGELOG entry.
8. Install test passed on a clean environment (new WSL distro, VM, container, or fresh browser profile).
9. User docs exist: quickstart, configuration, troubleshooting, known limits.
10. Rollback path and user-data backup are described; a handoff is written.

Write docs/release/<version>/CHECKLIST.md from docs/release/CHECKLIST.md. Ask the user before tagging, pushing, publishing or deploying. Those steps are theirs.

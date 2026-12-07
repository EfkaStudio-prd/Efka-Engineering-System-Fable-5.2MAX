---
name: ees-build
description: Gates G3 and G4. Build the walking skeleton, then one vertical slice at a time, tests first. Use when implementing tasks from an approved tasks.md.
argument-hint: "[slug] [task id]"
---
# G3 Walking skeleton, G4 Slices

Work from docs/specs/<slug>/tasks.md, one task at a time.

Rules
- One slice at a time, on its own branch or worktree. Small commits with clear messages.
- Test first: write or update the failing check for the slice's ACs, watch it fail, make it pass, then refactor.
- Never edit a test to get green unless the test itself is wrong. If it is, say so explicitly before changing it.
- Run the app for real after each slice. Passing tests alone is not enough.
- Installs, pushes and anything irreversible need the user's approval. If a guard blocks a command, report the block; do not look for another way to run it.
- Keep tasks.md current: each task is NOT_RUN, FAIL or PASS with an evidence path and the commit hash.
- Stuck twice on the same error: stop and use ees-diagnose.
- Do not add features, options or abstractions that no AC asks for.
- Input handling: for every parser or converter you write or fix, list the shapes the documented format allows and test one of each, plus one malformed value. A fix that passes only the reported example is not finished.

Exit evidence per slice: tests green, app run observed, commit hash recorded in tasks.md. When all slices are PASS, run verify, then ees-review.

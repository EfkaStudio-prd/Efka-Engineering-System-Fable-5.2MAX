---
name: ees-plan
description: Gate G2. Turn an approved spec into a design and a task list of vertical slices. Use after G1 approval and before writing production code.
argument-hint: "[slug]"
---
# G2 Plan

1. Stack: prefer what the project already uses. For a new project use the golden path unless the spec forces something else:
   - Web app: a stable Next.js release with TypeScript, SQLite on disk, Vitest for units, Playwright for end to end.
   - Local engineering tool (G-code, CAM, calculations): a deterministic Python core with a CLI first; add a local web UI only when an AC needs it.
   - CLI: Python with uv, or Node. One command, `--help`, one documented example.
   Record a hard-to-reverse choice as an ADR in docs/decisions/. Show the text to the user first.
2. design.md: components and boundaries; data flow; external dependencies (name, pinned version, licence, why); test strategy (unit, integration, end to end); logging and error surface; security notes; packaging target.
3. tasks.md: vertical slices. Each slice ends in something a user can see or a test can prove. Slice 1 is the walking skeleton (G3): the thinnest end-to-end path that builds, runs and has one passing end-to-end check. Each task lists the ACs it closes.
4. Fill the "Commands" section of AGENTS.md with the real commands for this stack.
5. Check current library docs before fixing an API. Your memory of APIs is stale.
6. Exit evidence: design.md and tasks.md; every AC mapped to at least one task; open questions listed for the user.

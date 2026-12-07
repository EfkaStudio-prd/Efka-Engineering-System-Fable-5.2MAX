---
name: ees-start
description: Entry point for any session. Reads the project state, finds out what the user wants (build something new, change a feature, understand a codebase, reverse engineer a target, craft a version of something that exists, fix a bug, or work for the design, research, content, office or CAD team) and routes to the right skill. Use at the start of a session or whenever the next step is unclear.
argument-hint: "[what you want, in one line]"
---
# Start here

1. Read docs/STATE.md. If a task is active, say which gate it is at and offer to continue it first.
2. If the "Commands" section of AGENTS.md still has `<cmd>` placeholders and code already exists, fill them from the repository (package files, Makefile, README) and show the user the result.
3. Find out what the user wants. If $ARGUMENTS does not make it clear, ask one short question in their language with these options:
   - Build something new, from idea to a usable app: use ees-intake.
   - Add or change a feature in this project: use ees-intake for a short brief, then ees-spec.
   - Understand or take apart an unfamiliar codebase: use ees-map.
   - Understand a binary, file format, app or protocol: use ees-re-intake.
   - Make our own version of something that already exists: use ees-craft-study.
   - Something is broken, slow or giving wrong output: use ees-diagnose.
   - Add a tool, plugin, skill or MCP server: the user runs /ees-tool-intake themselves.
   - Design or review a page, screen or diagram: use ees-design.
   - Find out or verify facts, compare tools or sources: use ees-research.
   - Produce a document, workbook, slide deck or copy: use ees-content.
   - A status, summary or handoff, or a file too large to read: use ees-office.
   - A DXF, G-code or STL file, or a part from dimensions: use ees-cad.
4. State the track or team and the next gate in one line, then start that skill. `ees team` lists the six teams with their tools and gates.

Rules
- Do not write code in this skill.
- Never skip a gate because the task looks small. Small tasks get small artifacts, not zero artifacts.
- If a guardrail warning was printed at session start, tell the user before anything else.

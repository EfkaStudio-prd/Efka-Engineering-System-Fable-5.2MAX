---
name: ees-map
description: Take apart an unfamiliar codebase before changing it. Produces an architecture map, a risk list and the first safe change. Use for brownfield work, inherited repositories, or when asked how a codebase works.
argument-hint: "[path or area]"
---
# Map a codebase (understand first, change second)

1. Quick map without extra tools: folder structure, entry points, build and test commands, search for key terms, definitions and references. For a small repository this is enough.
2. Run what exists: install, build, test, start. Record what works and what fails, with the exact output. Fill the "Commands" section of AGENTS.md.
3. Write docs/ARCHITECTURE.md: components, data flow, external dependencies, fragile parts, things you do not understand. Mark each statement FACT (from a parser or from running it) or READING (your interpretation).
4. Risk list: no tests around critical paths, hidden global state, unpinned dependencies, secrets in the repository, dead code that looks alive.
5. Before any refactor write characterization tests that lock the current behaviour. Without them, do not change behaviour.
6. Propose the first change. It must be small and go through verify and ees-review.

Use the built-in Explore agent for wide searches so the main context stays small. Summaries and domain labels from a model can be wrong; check them against the source.

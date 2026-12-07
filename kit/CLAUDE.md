@AGENTS.md

## Claude Code specifics
- Start here when unsure: the `ees-start` skill (type /ees-start). It reads the project state and routes to the right track.
- Build track skills: `ees-intake`, `ees-spec`, `ees-plan`, `ees-build`, `verify`, `ees-review`, `ees-ship`.
- Reverse engineering skills: `ees-re-intake`, `ees-re-triage`, `ees-re-spec`, `ees-re-rebuild`.
- Craft skills: `ees-craft-study`, `ees-craft-parity`. Codebase teardown: `ees-map`.
- Support skills: `ees-diagnose`, `ees-memory`, `ees-tool-intake`.
- Team skills: `ees-design`, `ees-research`, `ees-content`, `ees-office`, `ees-cad`. Run `ees team` to list every team with its start skill, tools and gates.
- `verify` is a project skill on purpose: Claude Code runs a project skill with that name before each commit.
- Subagents: `ees-verifier`, `ees-reviewer`, `ees-security`, `ees-re-analyst`. Use the built-in Explore agent for broad searches.
- Use plan mode for reverse-engineering analysis and before any change that touches more than about five files.
- One task = one branch or worktree. Never share a checkout between parallel sessions.
- For risky changes (auth, money, migrations, file deletion, machine output such as G-code) also get a second-model review when one is available, then reconcile both reviews.
- After compaction: re-read docs/STATE.md and the active spec's tasks.md before continuing.

# ees-run.mjs — headless gate-runner CLI on the pi SDK

Date: 2026-02-14
Task: build `scripts/ees-run.mjs` per task brief. No commit, no other files touched.

## What was built

`scripts/ees-run.mjs` — CLI on `@earendil-works/pi-coding-agent` v1.12.0
(docs read in full first: `/home/efka/.local/lib/node_modules/@earendil-works/pi-coding-agent/docs/sdk.md`).

CLI contract implemented:

- `node scripts/ees-run.mjs --task "<prompt>" --out <receipt.json>`
  - One headless session via `createAgentSession({ sessionManager: SessionManager.inMemory() })`
    (in-memory so gate runs leave no session files).
  - Event counting via `session.subscribe()`: `tool_execution_end` → `events.toolCalls`,
    `agent_start` → `events.prompts`.
  - Writes receipt JSON: `{startedAt, finishedAt, task, model, provider,
    events:{toolCalls, prompts}, result, status}`; `result` from
    `session.getLastAssistantText()`; `model`/`provider` from `session.model`.
  - `status`: `DONE` | `FAILED` (prompt threw) | `ABORTED` (SIGINT → `session.abort()`).
    Receipt always written; exit 0 only on `DONE`.
- `--selftest`: validates SDK import (`createAgentSession`, `SessionManager` present),
  arg parsing (good/missing/bad inputs), receipt schema validator (valid passes, 3 broken
  variants rejected). No session, no LLM call. Exit 0/1.
- `--help`: usage text, exit 0. Errors print usage, exit 1.

SDK resolution: bare specifier first, fallback absolute path
`/home/efka/.local/lib/node_modules/@earendil-works/pi-coding-agent/dist/index.js`
(dir import is unsupported by ESM — must point at `dist/index.js`).

Zero secrets. No new npm dependencies. Code/comments English.

## Verification (all run, no LLM call)

```
$ node scripts/ees-run.mjs --selftest
selftest: PASS sdk-import
selftest: PASS arg-parsing
selftest: PASS receipt-schema
EXIT=0

$ node scripts/ees-run.mjs --help
<usage text>
EXIT=0

$ node scripts/ees-run.mjs --task x   # missing --out
ees-run: error: --out <receipt.json> is required (or use --selftest)
EXIT=1
```

Negative/selftest paths only; no `--task ... --out ...` live run (per brief).

## Changed files

- `scripts/ees-run.mjs` (new, untracked — not committed per brief)

## Open items / deviations

- AGENTS.md asks new `scripts\` files to be registered in README §1 and the repo gate
  (`verify-all.ps1`) run before/after changes. Task brief forbids touching other files,
  so README registration and gate run are left to the parent. `git status` confirms only
  `scripts/ees-run.mjs` is new.
- `model`/`provider` fields are `null` when the session has no model selected (schema allows null).

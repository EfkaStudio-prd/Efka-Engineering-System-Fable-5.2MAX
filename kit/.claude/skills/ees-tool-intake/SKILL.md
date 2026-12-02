---
name: ees-tool-intake
description: Supply-chain gate for adding or upgrading any third-party skill, plugin, MCP server, hook, extension or CLI. Invoked by the user only.
argument-hint: "[repo url or package]"
disable-model-invocation: true
---
# Tool intake

1. Need: which requirement or pain does it close? Could something already installed do it?
2. Identity: repo URL, exact tag or commit SHA (never a floating latest tag), licence, maintainer, last release date, issue trend.
3. Read before run: every hook, install script, MCP manifest and executable it ships. List network calls, files written, telemetry defaults.
4. Scan: a static scanner for skills and plugins when one is available. A clean scan is not proof of safety.
5. Cost: tools exposed, always-loaded context (measure with /context before and after), RAM and disk.
6. Trial: install at project scope in a disposable worktree; run a harmless fixture; confirm it can be disabled and removed.
7. Record one row in docs/TOOLS.md: name, pin, scope, why, cost, rollback, date, verdict.
8. The user approves. Only then install. Run this skill again on every upgrade.

Hard limits: one methodology, one spec layer, one automatic memory, at most four MCP servers at project scope.

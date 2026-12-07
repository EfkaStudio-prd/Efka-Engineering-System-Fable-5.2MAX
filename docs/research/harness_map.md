# Coding-agent harness map (primary sources read 2026-12-06)
<!-- Research notes written on 2026-12-06 from vendor documentation. Nothing here was run on a real machine. NOT VERIFIED marks a claim that was not found in an official source. -->

`NOT VERIFIED` is deliberate: it means I did not find the claim in a current official docs page/repo during this pass. Versions are current stable where official release pages identify stable; prereleases are not treated as stable.

## Comparison (Linux/WSL2)

| Harness | Version/date | Project/user instructions | Skill roots (project / user) | Guard hook that can block shell | MCP project / user | Headless; no-model check |
|---|---|---|---|---|---|---|
| Claude Code | 2.1.337 / 2026-12-04 | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`; user `~/.claude/CLAUDE.md`; `@file` imports, depth 4 | `.claude/skills` / `~/.claude/skills` | settings JSON, `PreToolUse`; `hookSpecificOutput.permissionDecision=deny` | `.mcp.json` / `~/.claude.json` | `claude -p`; `claude doctor` |
| Codex CLI | 0.174.0 / 2026-12-04 | `$CODEX_HOME/AGENTS.override.md` else `AGENTS.md`; project root→CWD; 32 KiB default cap | `.agents/skills` / `~/.agents/skills`; admin `/etc/codex/skills` | `hooks.json`, `PreToolUse`; deny JSON or exit 2 | `.codex/config.toml` / `~/.codex/config.toml` | `codex exec`; no no-login skill list verified |
| Gemini CLI | 0.71.0 / 2026-11-24 | `GEMINI.md` user + workspace/parents + JIT; `@file`; configurable `context.fileName` | `.gemini/skills`, `.agents/skills` / `~/.gemini/skills`, `~/.agents/skills` | `.gemini/settings.json`, `BeforeTool`; exit 2 or decision JSON | `.gemini/settings.json` / `~/.gemini/settings.json` | `gemini -p ... --output-format json`; `gemini skills list --all` |
| Cursor IDE/`agent` | CLI note v2026.11.19; IDE exact stable NOT VERIFIED | `AGENTS.md`; `.cursor/rules/*.mdc`; user Rules path NOT VERIFIED | `.agents/skills`, `.cursor/skills` (+ Claude/Codex compatibility) / `~/.agents/skills`, `~/.cursor/skills` | `.cursor/hooks.json`, `beforeShellExecution`/`preToolUse`; `permission:"deny"` or exit 2 | `.cursor/mcp.json` / `~/.cursor/mcp.json` | `agent -p`; UI skills listing only, CLI listing NOT VERIFIED |
| GitHub Copilot | 1.0.121 stable / 2026-12-04 (122-1 prerelease) | user `.copilot/copilot-instructions.md`; project `.github/copilot-instructions.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`; modular `*.instructions.md` | `.github/skills`, `.claude/skills`, `.agents/skills` / `~/.copilot/skills`, `~/.agents/skills` | `.github/hooks/*.json` or user; `preToolUse`; `permissionDecision:"deny"` or exit 2 | `.mcp.json`, `.github/mcp.json` / `~/.copilot/mcp-config.json` | exact `-p` command NOT VERIFIED; `copilot skill list`, `copilot instruction list --json` |
| OpenCode | 2.4.5 / 2026-12-04 | global `~/.config/opencode/AGENTS.md`; project `AGENTS.md`, concatenate | `.opencode/skills` (+ `.agents` compatibility) / `~/.config/opencode/skills` (+ aliases) | no documented shell hook; use JSONC permissions deny | `opencode.jsonc`/`.opencode/opencode.jsonc` / `~/.config/opencode/opencode.jsonc` | `opencode run`; skill listing NOT VERIFIED |
| Others | NOT VERIFIED | see JSON; do not assume | official `skills` compatibility table only | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |

## Minimal examples

### Standard SKILL.md (portable core)
```markdown
---
name: safe-shell
 description: Blocks or reviews destructive shell commands; use when an agent proposes shell execution.
---
Review commands before execution; never run destructive commands without approval.
```
Use no leading space before `description` in actual files. Required: `name`, `description`; optional: `license`, `compatibility`, `metadata`, experimental `allowed-tools`. `name` must be 1-64 chars, lowercase alphanumeric/hyphens, no leading/trailing/consecutive hyphens, matching folder; `description` 1-1024 chars; `compatibility` 1-500 chars. Validate with `skills-ref validate ./safe-shell` (official reference library; explicitly demonstration-quality, not production).

### Claude Code hook
`.claude/settings.json`:
```json
{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.sh"}]}]}}
```
The script reads stdin JSON and prints `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"blocked"}}` for a dangerous command; exit 0 with no output means no decision.

### Codex hook
`.codex/hooks.json`:
```json
{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"python3 .codex/hooks/guard.py"}]}]}}
```
Print the same `hookSpecificOutput` deny JSON or use exit code 2 plus stderr. Trust non-managed hooks first; CI may use `--dangerously-bypass-hook-trust`.

### Gemini hook
`.gemini/settings.json`:
```json
{"hooks":{"BeforeTool":[{"matcher":"run_shell_command","hooks":[{"type":"command","command":"$GEMINI_PROJECT_DIR/.gemini/hooks/guard.sh"}]}]}}
```
Hook stdout must be only JSON; exit 2 is a critical block; other nonzero is warning/fail-open. Verify the exact `decision` object with the current hook reference before shipping.

### Cursor Agents Window hook
`.cursor/hooks.json`:
```json
{"version":1,"hooks":{"beforeShellExecution":[{"command":".cursor/hooks/guard.sh"}]}}
```
Output `{"continue":true,"permission":"deny","user_message":"blocked"}` or exit 2. Other failures are fail-open by default; permission-hook malformed JSON is fail-closed.

### Copilot CLI hook
`.github/hooks/guard.json`:
```json
{"version":1,"hooks":{"preToolUse":[{"type":"command","bash":"./scripts/guard.sh","timeoutSec":30}]}}
```
Output `{"permissionDecision":"deny","permissionDecisionReason":"blocked"}`; exit 2 denies for `preToolUse`/`permissionRequest`.

### OpenCode shell guard (verified alternative to hook)
`opencode.jsonc`:
```jsonc
{"permissions":[{"action":"shell","resource":"rm -rf *","effect":"deny"}]}
```
Last matching rule wins; permission rules apply to shell scanner output and are the documented enforcement mechanism.

### MCP minimal examples
Claude `.mcp.json`: `{"mcpServers":{"local":{"command":"npx","args":["-y","example-mcp"]}}}`
Codex `.codex/config.toml`: `[mcp_servers.local]\ncommand="npx"\nargs=["-y","example-mcp"]`
Gemini `.gemini/settings.json`: `{"mcpServers":{"local":{"command":"npx","args":["-y","example-mcp"]}}}`
Cursor `.cursor/mcp.json`: `{"mcpServers":{"local":{"command":"npx","args":["-y","example-mcp"]}}}`
Copilot `.github/mcp.json`: `{"mcpServers":{"local":{"command":"npx","args":["-y","example-mcp"]}}}`
OpenCode `opencode.jsonc`: `{"mcp":{"servers":{"local":{"type":"local","command":["npx","-y","example-mcp"]}}}}`

## Sources
- Claude: [release](https://github.com/anthropics/claude-code/releases/tag/v2.1.337), [memory](https://docs.anthropic.com/en/docs/claude-code/memory), [skills](https://docs.anthropic.com/en/docs/claude-code/skills), [hooks](https://docs.anthropic.com/en/docs/claude-code/hooks), [MCP](https://docs.anthropic.com/en/docs/claude-code/mcp), [subagents](https://docs.anthropic.com/en/docs/claude-code/sub-agents), [headless](https://docs.anthropic.com/en/docs/claude-code/headless).
- Codex: [changelog](https://developers.openai.com/codex/changelog), [AGENTS](https://developers.openai.com/codex/agent-configuration/agents-md), [skills](https://developers.openai.com/codex/build-skills), [hooks](https://developers.openai.com/codex/hooks), [MCP](https://developers.openai.com/codex/mcp), [exec](https://developers.openai.com/codex/developer-commands).
- Gemini: [latest](https://geminicli.com/docs/changelogs/latest/), [GEMINI.md](https://geminicli.com/docs/cli/gemini-md/), [skills](https://geminicli.com/docs/cli/skills/), [hooks](https://geminicli.com/docs/hooks/), [MCP](https://geminicli.com/docs/tools/mcp-server), [headless](https://geminicli.com/docs/cli/headless/).
- Cursor: [rules](https://cursor.com/docs/rules), [skills](https://cursor.com/docs/skills), [hooks](https://cursor.com/docs/hooks), [MCP](https://cursor.com/docs/mcp), [subagents](https://cursor.com/docs/subagents), [headless](https://cursor.com/docs/cli/headless), [releases](https://cursor.com/docs/release-notes).
- Copilot: [release](https://github.com/github/copilot-cli/releases/tag/v1.0.121), [instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions), [skills](https://docs.github.com/en/copilot/concepts/customizations/agent-skills), [hooks](https://docs.github.com/en/copilot/reference/hooks-reference), [MCP](https://docs.github.com/en/copilot/how-tos/copilot-cli/add-mcp-servers), [agents](https://docs.github.com/en/copilot/how-tos/copilot-cli/invoke-custom-agents), [CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference).
- OpenCode: [release](https://github.com/anomalyco/opencode/releases/tag/v2.4.5), [instructions](https://opencode.ai/docs/instructions/), [skills](https://opencode.ai/docs/skills/), [config](https://opencode.ai/docs/config/), [commands](https://opencode.ai/docs/commands/), [agents](https://opencode.ai/docs/agents/), [permissions](https://opencode.ai/docs/permissions), [MCP](https://opencode.ai/docs/mcp-servers/), [CLI](https://opencode.ai/docs/cli/commands).
- Standard / installer: [spec](https://agentskills.io/specification), [skills-ref](https://github.com/agentskills/agentskills/blob/main/skills-ref/README.md), [supported agents](https://github.com/vercel-labs/skills/blob/main/docs/agents.md), [commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md), [installer](https://github.com/vercel-labs/skills/blob/main/src/add.ts), [repo README](https://github.com/vercel-labs/skills).

## Explicitly unverified

- No numbered Agent Skills spec version or tagged spec release was found; treat “current spec version” as NOT VERIFIED.
- Exact Cursor IDE stable version, Ubuntu install command, user Rules filesystem path, and terminal UI/Grok Build naming split.
- Exact Claude current installer command, full extension frontmatter matrix, and all headless permission flags.
- Codex AGENTS import syntax, custom command directory, custom subagent directory, and whether `.codex/skills` is a native alias.
- Gemini exact BeforeTool decision JSON schema, subagent frontmatter, and sandbox flags.
- Copilot VS Code-specific hook/MCP details, imports/size limits, exact headless `-p` syntax, and Ubuntu install command.
- OpenCode shell pre-tool hook API; no such shell hook was verified, so use permissions/policies.
- Pi, Amp, Qwen Code, Kiro, Droid, Cline/Roo/Kilo, Antigravity, Windsurf, Goose, Zed and Aider: only skill target paths were checked via Vercel’s official supported-agent table; all other requested fields remain NOT VERIFIED.

# Catalog of popular external kits

The teams of this kit work without any of these. This page records what the well-known packs are, what they run on their own, and whether they are worth adding. Nothing here is installed by `install.sh` or `ees init`.

Read on 6 December 2026 (BUILD rows for Matt Pocock skills, Superpowers and BMAD: 2 December 2026). Stars, releases and behaviour change fast: check again before you install. Each row was read from the project repository by a research agent; rows marked NOT AUDITED were only identified, not read.

Verdict words

- ADD-ON: worth installing next to this kit when you need it. Pin the version shown.
- IDEA ONLY: its useful rules are already distilled into the team skill. Installing the full pack adds hooks, daemons, telemetry or cost that a beginner setup should not carry.
- SKIP: outside the scope of this kit.
- NOT AUDITED: identified, not read.

Rule before installing any of them: read what it runs automatically (hooks, daemons, update checks, telemetry), pin the version, and record it with the `ees-tool-intake` skill.

## BUILD team (software engineering and reverse engineering)

| Kit | Stars | Licence | Pin | Runs on its own | Verdict | Why |
|---|---|---|---|---|---|---|
| morluto/rea | 490,404 | MIT | rea-agents-7.0.0 | Setup writes/repairs client MCP registrations only after approval, backs up config, and may install Hopper only after asking. Analysis is local. | ADD-ON | For serious authorized reverse engineering; too large/provider-heavy for beginner default. |
| mattpocock/skills | 337,707 | MIT | v1.3.2 | No hooks; the plugin updates itself; specs go to an issue tracker through gh or glab. | IDEA ONLY | Rank 8 of 18 in the Kiruban benchmark of 7 Nov 2026 at 3.16 times the baseline cost; good breakdown habits, low governance. |
| obra/superpowers | 331,172 | MIT | v7.0.2 | One SessionStart hook injects the using-superpowers skill; 42 to 64 subagents per build in the benchmark. | IDEA ONLY | Joint rank 5 of 18 at 2.57 times the baseline cost; strongest build discipline, heavy on tokens. |
| DietrichGebert/ponytail | 205,352 | MIT | v5.3.3 | Active each session; hooks map repo, show band, write ~/.config/ponytail/band and task ledger; band/import reads Claude sessions. | IDEA ONLY | Distill ladder and validation rules; pin only if accepting always-on hooks and data writes |
| github/spec-kit | 153,955 | MIT | v1.4.8 | specify init writes project templates/.specify and integration files; extension hooks/workflows can run shell tasks before/after commands | ADD-ON | Best structured build planning, but review generated extensions before use |
| garrytan/gstack | 142,597 | MIT | v1.107.0.0 | Setup writes ~/.claude/skills, settings hooks and local compiled tools; update check/brain sync on start | ADD-ON | Strongest build/review candidate but setup/hooks and model egress need explicit consent |
| bmad-code-org/BMAD-METHOD | 56,068 | MIT | v7.1.0 | Writes project context into AGENTS.md; the optional loop installs hooks. | IDEA ONLY | Rank 7 of 18 at 3.99 times the baseline cost; needs Node 22, uv and Python 3.11. |
| openai/codex-plugin-cc | 35,726 | Apache-2.0 | v1.0.6 | /codex:setup can offer npm install; optional review-gate Stop hook can loop and consume limits | ADD-ON | Useful optional second opinion, but auth and code egress must be explicit |
| open-gsd/gsd-core | 12,071 | MIT | v1.24.0 | Installer and generated hooks can write planning state, project files, worktrees; optional hooks/auto updates; default heavy work is fresh subagents. | ADD-ON | More complete than old GSD but Node 24 and broad lifecycle writes exceed beginner-safe default |

## DESIGN team

| Kit | Stars | Licence | Pin | Runs on its own | Verdict | Why |
|---|---|---|---|---|---|---|
| nextlevelbuilder/ui-ux-pro-max-skill | 159,351 | MIT | v2.15.0 | Skill auto-activates on UI/UX requests after installation. Scripts are local and README says they install nothing and make no network calls. | ADD-ON | Unusually broad, Python-only offline catalog and cross-harness installer; pin v2.15.0 and review its very large data payload before beginner use. |
| Leonxlnx/taste-skill | 125,924 | MIT | v2.5.1 | Each build starts/deals tokens/layout, copies assets, serves over HTTP, runs browser consistency/performance checks and a finish gate. | ADD-ON | Strongest browser-verified art-direction workflow, but Node 22 + browser and network/photo behavior conflict with a lean offline default. |
| pbakaus/impeccable | 122,461 | Apache-2.0 | loop-v0.2.4 | Design hook scans UI files on edits and can download engine outside model approval | IDEA ONLY | Excellent deterministic detector and review concepts, but engine download, hook side effects, Rust/Node complexity and telemetry/network behavior are |
| tt-a1i/archify | 103,625 | Apache-2.0 | v3.3.4 | May GET fixed archify.si stable manifest for update reminder, writes reminder state, never auto-installs updates. | ADD-ON | Best evidence-backed deterministic diagram/HTML pipeline, but Node and large package are beyond a tiny beginner skill |
| cathrynlavery/diagram-design | 79,510 | MIT | no releases | Claude marketplace auto-update is opt-in; standalone npx skills copy does not auto-update. MCP server is not started by install. | ADD-ON | Strongest diagram-specific deterministic checks and offline path; pin a commit and choose system fonts to preserve offline safety. |
| Nutlope/hallmark | 67,298 | MIT | no releases | Optional installed edit hook runs Floor check; builds deal themes and page anatomy, browser-lints eight widths and invokes fresh-context reviewer. | IDEA ONLY | Clear tiered quality model and browser gate are useful, but Puppeteer/Chrome and network photo metadata make the full add-on less lean than a |
| zarazhangrui/frontend-slides | 33,843 | MIT | v2.1.0 | Phase 2 automatically generates and opens three style previews; Phase 5 deletes previews, opens output and offers deploy/PDF. | IDEA ONLY | Excellent fixed-stage slide discipline, but scope is presentations and optional Vercel/Playwright flows are too much for the core DESIGN TEAM kit. |
| google-labs-code/stitch-skills | 16,692 | Apache-2.0 | v1.0 | Skills invoke remote Stitch MCP operations when requested, upload/download designs/assets and may write DESIGN.md/SITE.md/project files | SKIP | Powerful but cloud/API-key dependent and not offline; offer only as a separate Stitch integration, not the Ubuntu/WSL core. |
| jakubkrehel/skills | 13,621 | MIT | no releases | Skills are user-invoked reviews/builders; no hooks, telemetry, update daemon or automatic network behavior read. | ADD-ON | Modular, beginner-readable checklists are the best source for a short skill; avoid installing all 16 by default. |
| anthropics/skills (frontend-design) | 204,721 (whole repository) | Apache-2.0 | no releases | Skill activates when relevant; no hooks, telemetry, update daemon or writes outside project documented for frontend-design. | ADD-ON | Best tiny, offline, no-runtime baseline; distill this skill's subject grounding, anti-default review and restraint rather than pulling the entire |
| vercel-labs/agent-skills (web-design-guidelines) | not recorded | MIT | agent-skills-5a37a6329fbad3666c3207392a6a7c0110e92efb | User-invoked reviewer; reads bundled rules and specified files, emits file:line findings. | ADD-ON | Small, offline-pinned correctness reviewer; combine with a separate aesthetic skill because it audits rather than invents visual direction. |

## RESEARCH team

| Kit | Stars | Licence | Pin | Runs on its own | Verdict | Why |
|---|---|---|---|---|---|---|
| Graphify-Labs/graphify | 157,391 | Apache-2.0 | v0.9.127 | --watch background rebuild on code changes; docs/images set needs_update for semantic pass. graphify hook install writes post-commit hook. | IDEA ONLY | Distill confidence labels, cache/incremental indexing and query budgets; do not pin huge evolving graph tool by default |
| Panniantong/Agent-Reach | 117,381 | not read | not read | Not audited yet. | NOT AUDITED | Identity confirmed by a GitHub search on 6 Dec 2026; a look-alike repo with 224 stars exists. Read it before use. |
| D4Vinci/Scrapling | 108,165 | BSD-3-Clause | v0.5.2 | Browser/network calls, cookies/session state and saved crawl/checkpoint data are explicit operations; MCP can launch local browser and write exports. | ADD-ON | Useful web/file evidence fetcher but broad browser and legal risk surface |
| Egonex-AI/Understand-Anything | 95,543 | MIT | v2.9.8 | /understand writes .ua/knowledge-graph.json (legacy .understand-anything), intermediate files and dashboard assets | IDEA ONLY | Good distillation for incremental codebase onboarding; heavy Node/pnpm/LLM output and active churn |
| mvanhorn/last30days-skill | 81,027 | MIT | v4.9.0 | Stop hook saves completed briefs to ~/Documents/Last30Days by default; engine writes markdown/JSON/library/SQLite and may auto-install free CLIs. | ADD-ON | Pin 4.9.0 only if external-social research is desired; large credential/network surface |
| upstash/context7 | 65,938 | MIT | @upstash/context7-mcp@4.9.4 | ctx7 setup writes skills/MCP config; MCP calls network hosted service | ADD-ON | Require explicit network/privacy note and optional key |
| zakirkun/deep-eye | 2,888 | not read | not read | Not audited yet. | NOT AUDITED | A scanner that sends network probes; use only on systems you own. |

## CONTENT team

| Kit | Stars | Licence | Pin | Runs on its own | Verdict | Why |
|---|---|---|---|---|---|---|
| anthropics/skills | 204,721 | Apache-2.0 | no releases | No lifecycle hooks read in this audit. Verification is explicit skill workflow. Scripts write/render files in the working directory | ADD-ON | Official skills for Word, Excel, PowerPoint and PDF files. Add the document skill you need when a task goes beyond what `ees check doc` covers. |
| heygen-com/hyperframes | 96,200 | Apache-2.0 | v0.10.15 | No user-session hook config read; package has prepare lefthook install for repo checkout. Rendering writes MP4/media locally | ADD-ON | Inspect provider/network settings first |
| OpenMontageInc/OpenMontage | 85,704 | AGPL-3.0 | no releases | Backlot local board server uses FastAPI/uvicorn/watchfiles; no hook config read; network calls occur when provider APIs are selected. | IDEA ONLY | AGPL-3.0 licence and a local server with provider API calls: too heavy for a beginner core. Its production steps are a reference only. |
| hugohe3/ppt-master | 82,575 | MIT | v6.10.1 | Repo update script can pull latest and sync dependencies; no lifecycle hooks read. AI/provider calls occur only when selected. | ADD-ON | High token/provider cost |
| blader/humanizer | 77,327 | MIT | v4.0.0 | No hooks/daemon/network in files read; reads whole named files and edits prose only, preserving code/data/frontmatter/link targets. | ADD-ON | One small prose editor without a runtime. `ees check prose` finds the patterns; this skill is a second opinion on the rewrite. |
| coreyhaines31/marketingskills | 64,555 | MIT | v2.14.31 | validate-skills.sh and validate-skills-official.sh are explicit checks; no lifecycle hook read. | ADD-ON | Select only needed skills |
| AgriciDaniel/claude-seo | 34,796 | MIT | v2.7.1 | hooks/ and installer may configure automation; exact hook behavior not read. Privacy/security docs present | IDEA ONLY | Distill SEO checks; avoid full install for lean kit |

## OFFICE team

| Kit | Stars | Licence | Pin | Runs on its own | Verdict | Why |
|---|---|---|---|---|---|---|
| affaan-m/ECC | 317,058 | MIT | v2.2.3 | Hooks can run PreToolUse/PostToolUse/SessionStart/Stop/SessionEnd, save bounded session summaries/instincts/metrics under ~/.claude (or | IDEA ONLY | Distill selected workflows; avoid full 328-skill install |
| multica-ai/andrej-karpathy-skills | 238,760 | MIT | no releases | No automatic code; always-loaded instruction file only. | ADD-ON | Copy the short rule file |
| JuliusBrussee/caveman | 125,062 | Apache-2.0 | v5.1.0 | Proxy runs locally; Claude plugin auto-starts every interactive session/subagents | IDEA ONLY | Distill answer-first/read-less; do not pin proxy without privacy review |
| thedotmack/claude-mem | 121,862 | Apache-2.0 | v17.2.4 | Starts a Bun-managed local worker daemon at SessionStart; hooks stream tool activity, observer creates observations/summaries, SessionStart injects | IDEA ONLY | Distill local bounded memory; avoid daemon/cloud defaults for beginner kit |
| headroomlabs-ai/headroom | 81,546 | Apache-2.0 | v0.45.0 | Local proxy/wrapper intercepts traffic; daily background PyPI update check unless disabled. | ADD-ON | Powerful but telemetry/network and many optional deps make it non-beginner |
| ayghri/i-have-adhd | 64,627 | MIT | v0.4.1 | Hook/extension files exist; exact auto-run behavior not read. No network/daemon claim in README. | ADD-ON | Tiny rule skill |
| vercel-labs/skills | 42,474 | MIT | v1.10.1 | No session hooks; install/update/check commands network and write .agents/skills plus skills-lock.json. | ADD-ON | Review telemetry |
| alirezarezvani/claude-skills | 30,944 | MIT | v2.14.20 | Most skills on-demand; optional autoresearch/continuous-learning and MCP integrations can network | IDEA ONLY | Select content/security skills, not whole catalog |
| agentskills/agentskills | 27,898 | Apache-2.0 | no releases | No automatic code/daemon/telemetry in files read. | ADD-ON | Use as the compatibility contract |

## CAD team

There is no popular skill pack for CNC work. The CAD team of this kit is built on small, proven libraries instead. All are optional: the `ees check` tools need none of them.

| Component | Licence | Pin | Use |
|---|---|---|---|
| text-to-cad | MIT | 0.11.22 | Current release. Since 0.11.18: 0.11.19 safe in-place uv update and phone viewer picked-part bar |
| text-to-cad built-in cad skill | MIT | ships with text-to-cad 0.11.22 | Primary skill explicitly covers parametric parts, assemblies, 2D cut profiles, STEP/STL/3MF/GLB/DXF and checks. |
| skill-build123d | not read | NOT VERIFIED | Focused algebra-mode skill; project page says it teaches Claude Code build123d parametric BREP modeling. |
| build123d | Apache-2.0 | 0.14.0 | Parametric BREP, STEP/STL/mesh workflows. Pin 0.14.0 and test migration because it has breaking empty-shape, plane-rotation and closed-shell behavior changes. |
| CadQuery | Apache | 2.8.0 | Excellent alternative parametric BREP stack and target representation in CAD-Coder/CADEvolve |
| ezdxf | MIT | 1.4.5 | Read/write DXF R12 through R2018 and inspect/join/audit entities; best core authoring and checker library. |
| trimesh | MIT | 5.2.2 | STL/mesh validation, watertightness, normals, bounds, volume, repair and slicing support. |
| shapely | BSD-3-Clause | 2.2.0 | 2D polygon validity, unions, offsets and intersection checks; not a DXF serializer by itself. |
| pyclipper | MIT | 1.4.0 | Integer polygon clipping/offsetting useful for toolpath offsets and nesting; coordinate scaling/tolerance is caller responsibility. |
| gcodeparser | not read | 0.3.0 | Simple line/token parser with command, params, comments and move/toolchange types; use with own modal simulator/checker. |

Not found by the research: a DXF entity list specific to Aspire 10.5, an NC Studio G-code manual, and any public G-code benchmark. The G-code and DXF rules of `ees check` therefore come from general controller documentation and are a static check, not a machine test.

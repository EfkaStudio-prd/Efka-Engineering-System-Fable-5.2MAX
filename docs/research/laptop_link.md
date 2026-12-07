# Laptop ↔ ClickUp / coding-agent links (read 2026-12-06)
<!-- Research notes written on 2026-12-06 from vendor documentation. Nothing here was run on a real machine. NOT VERIFIED marks a claim that was not found in an official source. -->

## Executive recommendation

**Primary (safety first): GitHub-mediated asynchronous queue.** Keep the worker behind WSL2's outbound HTTPS connection. Put work orders in a **private** GitHub repository as issues/comments or queue-file pushes. A dedicated non-admin WSL worker (or GitHub self-hosted runner) claims one item, runs a bounded agent, and publishes a short structured result as an issue comment, results branch/PR, check run, or status file. ClickUp reads that result through GitHub MCP and can trigger a Super Agent/Brain via a comment/status Automation. This is async, not a synchronous MCP call, but it avoids a public shell endpoint.

**Second path (add later):** a narrow Streamable HTTP MCP gateway behind a **named Cloudflare Tunnel + Cloudflare Access**, with application-level OAuth/PKCE and explicit tool scopes. A tunnel is transport, not authentication. Tailscale Funnel and ngrok are alternatives, but Funnel is documented as beta and ngrok's free quotas are concrete.

Do not begin by exposing Claude Code, Desktop Commander, or a shell MCP server directly to the Internet.

## 1. ClickUp “Connect an MCP server”

The official Help article says external MCP servers can be added from App Center → Custom MCP. External MCP servers must have a **public URL**. ClickUp Brain and Super Agents can use connected external tools; the AI tools page also lists Brain, Autopilot Agents, and Super Agents for external MCP tools. Connections can be personal (“Just for me”) or Workspace-wide. Workspace connections require an owner/admin. Members need the admin-enabled **Connect Personal MCP Server** permission; guests and limited members cannot configure them. The browser app is required. Source: [ClickUp Help: Connect an MCP server](https://help.clickup.com/hc/en-us/search?query=Connect%20an%20MCP%20server%20to%20your%20Workspace) (the search tool exposed a redacted result ID rather than the article slug).

**Transport.** Streamable HTTP is the right current choice. SSE is available in the setup context, but exact current ClickUp transport fallback behavior was not independently verified. Use a real `https://` URL.

**Authentication.** The supplied UI shows OAuth with Client ID, Client Secret, Scopes, and redirect `https://search.clickup-prod.com/connect/mcp`; that redirect is also present in provider setup examples. ClickUp’s official help says to mirror the provider’s expected authentication/headers and says to secure endpoints using OAuth or API-key authentication. A ClickUp blog says custom servers support OAuth, API token, or none. However, the exact live custom-form labels for API key, arbitrary `Authorization: Bearer`, and “no auth” were **NOT VERIFIED from a primary Help article**. Treat “no auth” as unsafe even if the UI offers it. ClickUp uses PKCE/public-client behavior in at least some templates.

ClickUp does **not** use fixed outbound IPs for Brain/Super-Agent requests, so IP allow-listing is unsupported. Use OAuth/API-key validation instead.

**Limits.** ClickUp’s published MCP limits (official page; this is explicitly for ClickUp MCP and should not be assumed to be a separate external-server quota without testing) are:

| Plan | Calls / rolling 24 hours |
|---|---:|
| Free Forever | 100 |
| Core / Unlimited | 300 |
| Business | 1,000 |
| Business Plus | 2,500 |
| Enterprise (new plans) | 25,000 |
| Enterprise (existing plans) | 5,000 |
| Max / Everything AI add-on | no daily cap (public API per-minute limits still apply) |

The limit is per person and shared among connected MCP clients; per-minute ClickUp API limits also apply. Exact maximum **tool count, timeout, and payload/body size for external MCP calls are NOT VERIFIED** in an official document. The connection permission/admin review is verified; a separate tool-by-tool external-server review/allow-list step is **NOT VERIFIED**.

MCP is request/response. It does not itself watch the laptop or wake on a schedule. Use ClickUp Automations/Super-Agent schedules or the GitHub queue for async behavior. Sources: [ClickUp AI limits](https://help.clickup.com/hc/en-us/search?query=ClickUp%20AI%20feature%20availability%20and%20limits), [What is ClickUp MCP](https://help.clickup.com/hc/en-us/search?query=What%20is%20ClickUp%20MCP).

## 2. Publishing a WSL2 service safely

| Option | Install/prepare | Connection | Stable URL/cost | Safety, maturity |
|---|---|---|---|---|
| **Cloudflare Quick Tunnel** | Install `cloudflared` in WSL or Windows. Verified command: `cloudflared tunnel --url http://localhost:8080`. | Outbound-only connector; no router port-forward. | Random `trycloudflare.com`; ends when process stops; no account/domain. | Anyone with URL can access. Testing/development only per docs; add app OAuth/token. High infra maturity, unsuitable raw-shell production. [Docs](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) |
| **Cloudflare named Tunnel + Access** | Cloudflare account, a domain on Cloudflare, named tunnel/hostname route, `cloudflared` in WSL or Windows. | Outbound-only. | Stable hostname. Account limits read: 1,000 tunnels/account, 25 active replicas/tunnel, published-app config 1 MB. Domain/Access seat/free limits need account check. | Access identity policy plus MCP OAuth/resource/scope validation, rate limiting and audit. Production-oriented. [Setup](https://developers.cloudflare.com/tunnel/get-started/), [limits](https://developers.cloudflare.com/cloudflare-one/account-limits/) |
| **Tailscale Funnel** | Tailscale at the WSL service boundary or Windows; enable Funnel. | Outbound encrypted relay, public Internet. | Unique `ts.net` URL; available on all plans, currently beta. Persistence and free bandwidth/port limits NOT VERIFIED. | Public endpoint, so app OAuth still required. Use private Tailscale Serve when caller is in the tailnet. [Docs](https://tailscale.com/docs/features/tailscale-funnel) |
| **ngrok** | Install in WSL or Windows; authenticate; run HTTP endpoint. | Outbound agent, public endpoint. | Free plan: 1 GB transfer/month, 20,000 HTTP requests/month, 5,000 TCP connections/month, 10,000 logs/events/month, 3 OAuth/OIDC MAU, up to 3 online endpoints; one persistent free development domain. | Traffic Policy can authenticate/rate-limit/rewrite, but still use MCP OAuth and a narrow tool set. Mature relay, free-tier constraints. [Limits](https://ngrok.com/docs/pricing-limits/free-plan-limits), [pricing](https://ngrok.com/pricing) |
| Others | Reverse SSH, inlets, Bore, VPS/Fly/Render/Railway are candidates. | Usually relay/outbound. | Current price/stability/limits NOT VERIFIED here. | Do not choose first without primary-source review. |

For a beginner, run the connector in the same environment as the service (normally WSL). Running it on Windows can work when WSL localhost forwarding exposes the service, but the exact Windows↔WSL route must be tested rather than assumed.

## 3. OAuth for a self-hosted MCP server

A current MCP authorization implementation must:

1. Publish RFC 9728 Protected Resource Metadata from the MCP resource, including `authorization_servers`.
2. Point clients to OAuth Authorization Server Metadata (RFC 8414) or OIDC Discovery; clients support both discovery methods.
3. Use OAuth 2.1 security. MCP clients require PKCE and must use S256 when capable; they must refuse metadata that does not advertise PKCE.
4. Support registration via pre-registration, Client ID Metadata Documents (preferred), or Dynamic Client Registration as a compatibility fallback.

Sources: [MCP Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), [client registration](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration), [security](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations).

**Least work for one user:** a static bearer verifier is easiest but may not satisfy ClickUp’s OAuth client. FastMCP’s `OAuthProvider`/auth settings or an OAuth proxy is less work than writing an authorization server. The official Python SDK supplies `TokenVerifier` and `AuthSettings`/RFC9728 resource-server helpers. Cloudflare’s `workers-oauth-provider` is a well-documented standards-oriented provider for remote MCP (Worker + KV + a login/consent page), but is not the simplest laptop-only deployment. Scopes are not enforced automatically: check them in every tool.

- [FastMCP auth](https://gofastmcp.com/docs/python-sdk/fastmcp-server-auth-auth)
- [MCP Python SDK authorization](https://py.sdk.modelcontextprotocol.io/v1/authorization/)
- [Cloudflare Workers OAuth Provider](https://github.com/cloudflare/workers-oauth-provider)

`mcp-auth`, Pomerium, Keycloak, Auth0, WorkOS, Stytch and Descope are plausible IdP/proxy pieces, but current ClickUp interoperability, pricing/free tier, and exact MCP metadata/PKCE behavior were **NOT VERIFIED** in this run.

## 4. Ready-made local coding-agent/shell servers

- **Claude Code `mcp serve`:** official docs verify Claude’s MCP client transports (Streamable HTTP/HTTP, SSE deprecated, stdio, WebSocket). An official command reference specifying `claude mcp serve`’s exact transport and tool list was **NOT VERIFIED**. Do not assume it is a safe remote shell.
- **[steipete/claude-code-mcp](https://github.com/steipete/claude-code-mcp):** GitHub search showed 1,312 stars and archived status. It is described as a one-shot wrapper. Exact transport/license/latest release were not verified; avoid.
- **Codex:** `codex mcp-server` and the standalone binary have been **removed**. The replacement app-server is experimental JSON-RPC, not MCP. Codex still consumes external MCP. [Official notice](https://developers.openai.com/codex/mcp-server).
- **Gemini CLI:** official MCP client supports stdio, SSE and Streamable HTTP; no documented Gemini-as-remote-MCP-server mode was found. [Docs](https://geminicli.com/docs/tools/mcp-server/).
- **[Desktop Commander](https://github.com/wonderwhy-er/DesktopCommanderMCP):** 10,533 GitHub stars on 2026-12-06, MIT. README documents local stdio for Claude/Codex/Gemini and tools for terminal/processes, filesystem search and editing/diffs. HTTP serving and latest release were not verified. It is broad host access: never expose it naked; isolate user/workspace and allow-list commands.

## 5. Official remote-control features

- **Claude Remote Control:** Pro/Max/Ultra/Team/Enterprise claude.ai login; API keys unsupported. Team/Enterprise owner enablement. Laptop and `claude` process remain running, with outbound connection to browser/mobile. Explicitly unavailable through Bedrock, Vertex, Foundry, enterprise gateway, or a non-Anthropic `ANTHROPIC_BASE_URL`. It is user-facing interactive control, not a ClickUp queue; ClickUp needs a separate channel/queue bridge. [Docs](https://code.claude.com/docs/en/remote-control).
- **Claude cloud/web/scheduled:** Cloud sessions are available on listed Claude plans/eligible Enterprise seats; scheduled tasks are research preview and support schedule/API/GitHub triggers. Laptop is not required. Exact third-party-router compatibility and direct ClickUp drive are **NOT VERIFIED**. [Web](https://code.claude.com/docs/en/claude-code-on-the-web), [scheduled](https://code.claude.com/docs/en/routines).
- **Claude Channels:** research preview; claude.ai or Console API auth; Team/Enterprise enablement; local stdio plugin. Channels can poll chat services or receive webhooks and push into an open session; events do not arrive when the session is closed. Not Bedrock/Vertex/Foundry. [Docs](https://code.claude.com/docs/en/channels).
- **Codex cloud:** current subscription/API/proxy matrix NOT VERIFIED.
- **GitHub Copilot coding agent:** requires Copilot cloud-agent entitlement, GitHub auth and a repository; issue assignment/comments/Agents tab can drive it. Direct ClickUp drive NOT VERIFIED. [Docs](https://docs.github.com/en/copilot/concepts/agent-capabilities/about-agents/about-third-party-coding-agents).
- **Cursor Cloud Agents/self-hosted workers:** official docs verify isolated cloud VMs, MCP and source-control integration, and shared Slack/Teams/Jira/Linear/GitHub surfaces. Exact plan/API/self-hosted worker details and ClickUp drive NOT VERIFIED. [Docs](https://cursor.com/docs/cloud-agent).

## 6. GitHub-mediated queue

### Events and token rule

A private repo workflow can use `issues`, `issue_comment`, `push`, and `pull_request` triggers. A GitHub App installation token or PAT can create events that trigger workflows. Events created with the repository’s default `GITHUB_TOKEN` do not create a new workflow run, except `workflow_dispatch`, `repository_dispatch`, and the documented approval-gated PR opened/synchronize/reopened cases. Therefore do not rely on `GITHUB_TOKEN` to retrigger a queue workflow. Whether every event from a GitHub OAuth-App user token behaves identically was not separately verified; use a scoped App/PAT and test.

Sources: [workflow triggers](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow), [events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [GitHub App auth](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/making-authenticated-api-requests-with-a-github-app-in-a-github-actions-workflow).

### Self-hosted runner

GitHub recommends self-hosted runners only with private repositories: public forks can execute dangerous code on the runner. Use a dedicated non-admin Linux user, one private repo, narrow runner labels/groups, minimal permissions, pinned action SHAs, no untrusted PR execution, short-lived/scoped secrets, input validation, patching, and a kill switch. Prefer ephemeral runners where practical. [Runner setup](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/adding-self-hosted-runners), [security](https://docs.github.com/en/actions/concepts/security/compromised-runners).

Ubuntu is supported. Microsoft’s WSL systemd instructions: check `wsl --version` (>=0.67.6), run `wsl --update` if needed, put `[boot]\nsystemd=true` in `/etc/wsl.conf`, restart the distro. GitHub’s service commands are `sudo ./svc.sh install` and `sudo ./svc.sh start`. WSL sleep/shutdown persistence was not verified. [Microsoft](https://learn.microsoft.com/en-us/windows/wsl/systemd), [GitHub service](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/configure-the-application).

### Claude action and polling alternative

Anthropic’s official [claude-code-action](https://github.com/anthropics/claude-code-action) (MIT; 10,204 stars read 2026-12-06) executes on your runner and supports Anthropic API key/workload identity, Bedrock, Vertex and Foundry. Use only for trusted/private inputs and pin action versions. It can answer/implement from issue, PR and comments. Results should be posted as comments/branches/PRs/check runs because the orchestrator cannot read Actions logs.

The simpler alternative is a WSL systemd worker: `gh issue list`/`gh issue view --comments` or `git fetch/pull` on a loop; claim with a label/lock; run the agent; `gh issue comment`; push a results branch/open PR. Polling interval sets latency and API usage. Implement idempotency, maximum work time, output size, and explicit human approval for risky commands. [gh issue list](https://cli.github.com/manual/gh_issue_list).

## 7. Shared messaging and memory

- **ClickUp MCP:** official endpoint `https://mcp.clickup.com/mcp`; OAuth 2.1 + PKCE; all plans. Tasks, Docs/comments/search, Chat/comments, forms and time tools are documented; exact current tool count NOT VERIFIED. Local agent → ClickUp is outbound and synchronous. [Help](https://help.clickup.com/hc/en-us/search?query=What%20is%20ClickUp%20MCP).
- **MCP Agent Mail:** current direction is [Rust successor](https://github.com/Dicklesworthstone/mcp_agent_mail_rust); original Python repo is marked deprecated/archived. It supplies identities, inboxes, threads and advisory file leases over Git/SQLite with TUI/web UI. Good local coordination; locks are advisory, not security enforcement.
- **Beads:** [repo](https://github.com/steveyegge/beads). Dolt-backed dependency graph, persistent memory, Claude/Codex/Cursor setup, GitHub sync and experimental HTTP backend. Good cross-session queue/memory, not a ClickUp wake channel; keep credentials out of project config.
- **claude-squad:** [repo](https://github.com/smtg-ai/claude-squad), 8,930 stars read 2026-12-06. Local Go TUI for Claude/Codex/OpenCode/Amp, not a remote queue; license/release NOT VERIFIED.
- **agent-deck:** exact current primary repo metadata/license/release/support NOT VERIFIED.
- **A2A:** [Linux Foundation protocol](https://a2a-protocol.org/latest/) for agent-to-agent Agent Cards, stateful tasks, async artifacts and streaming. Complementary to MCP; a bridge/server is required and coding-worker maturity NOT VERIFIED.
- **Zed ACP:** [protocol](https://agentclientprotocol.com/), stable protocol v1 according to repository. Editor↔agent protocol, not a queue/public ingress; a bridge is required.

## 8. Waking ClickUp

ClickUp Automations can trigger on task status/comment and perform add-comment, change-status or call-webhook actions. Published plan limits: Free 5 active/100 actions/month; Core/Unlimited 500/1,000; Business unlimited/10,000; Business Plus unlimited/25,000 (new plans 100,000); Enterprise unlimited/250,000 (new plans 1,000,000). Task/Automation/Chat webhooks require Business+ according to Help. Super Agents support mention, DM, task assignment, hourly/daily/weekly/monthly/custom schedules, and Automation triggers. Sources: [Automations](https://help.clickup.com/hc/en-us/search?query=Automations%20feature%20availability%20and%20limits), [Super Agent triggers](https://help.clickup.com/hc/en-us/search?query=Super%20Agent%20triggers).

A worker can write a result comment or change a task status to activate the next Agent. A webhook cannot directly wake a laptop without a public listener; the GitHub queue is safer. Per the user’s constraint, scheduled Brain runs are at most once per hour; exact current Help wording, retry and debounce behavior were NOT VERIFIED.

## Beginner checklist for the primary path

1. Create a **private** GitHub repository dedicated to queue/work results; do not use a public repo or accept untrusted fork PR jobs.
2. Create a least-privilege GitHub App or PAT that can create/read issues/comments and push only the required result branch. Keep it out of repo files.
3. In WSL, install `git`, `gh`, the chosen agent CLI and dependencies. Authenticate `gh` with the scoped credential; verify `gh issue list` before running an agent.
4. Create a dedicated non-admin Linux user and a queue workspace outside unrelated personal files. Add an allow-list of repositories/directories and maximum runtime/output size.
5. For a runner, follow GitHub’s UI-generated commands in the private repo’s Settings → Actions → Runners; then use `sudo ./svc.sh install` and `sudo ./svc.sh start` only after reviewing the workflow. For a poller, enable systemd with the verified Microsoft steps: `wsl --version`; `wsl --update` if needed; edit `/etc/wsl.conf` to add `[boot]` and `systemd=true`; restart WSL.
6. Queue format: unique ID, prompt, repo/branch, allowed operations, deadline, approval flag. Validate and size-limit every issue/comment before passing it to a shell or agent.
7. Return only structured status/result summaries through issue comments/results branch/PR/check run. Never make Actions logs the only result channel.
8. In ClickUp, make a task status/comment Automation or Super-Agent trigger that reads the GitHub result and reports it. Test with a harmless no-op first.

## Explicit NOT VERIFIED list

- Exact permanent ClickUp Help article slugs (the search tool returned redacted IDs).
- Live ClickUp custom-MCP labels for API key, Bearer header and no-auth; official help states OAuth/API-key security but does not enumerate every form control.
- ClickUp external-MCP maximum tool count, timeout, payload/body size and whether its daily quota is identical to ClickUp’s own MCP quota in every Brain/Super-Agent path.
- Cloudflare Access free identity seats; Tailscale Funnel free bandwidth, connection and port quotas.
- Official `claude mcp serve` exact tool list/transport; latest releases/licenses for community wrappers and agent-deck.
- Codex cloud current plan/API/proxy matrix; direct ClickUp control of Codex/Cursor/Copilot cloud.
- Real OAuth interoperability tests against ClickUp for FastMCP, Cloudflare OAuth Provider and the listed IdPs/proxies.
- ClickUp webhook retries/debounce and exact Brain scheduling semantics.
- Whether every GitHub Actions event created with a GitHub OAuth-App token behaves like an App/PAT event; use App/PAT and test in a private repo.
- WSL sleep/service persistence and end-to-end latency.

> ClickUp’s public Help Center entry point (use its search for the article titles above): https://help.clickup.com

# Scorecard EES Fable MAX 1.0.0-rc.1

Commit `1a1b4bc29bac`, dihitung 2026-12-02 03:58 UTC dari bukti CI di folder ini.

## Skor kit: 99.2 dari 100, SIAP

Arti skor: bagian cek otomatis yang lulus di mesin CI bersih, dibobot per lapis. Ini mengukur kit (installer, guardrail, skill, add-on), bukan mutu kode yang nanti ditulis model, dan bukan bukti di laptop kamu. Syarat SIAP: skor minimal 98, nol FAIL kritis, semua lapis melapor.

| Lapis | Yang diuji | Bobot | PASS | FAIL | INFO | Nilai |
|---|---|---|---|---|---|---|
| L0 | Lint statis: JSON, shell, Python, frontmatter skill, rujukan silang, pin versi | 10 | 54 | 0 | 0 | 10.0 |
| L1 | Guard hook: fixture perintah dan file, fail closed, memori sesi | 15 | 24 | 0 | 0 | 15.0 |
| L2 | CLI ees dan installer, offline dengan tool tiruan | 15 | 106 | 0 | 0 | 15.0 |
| L3 | Instalasi nyata di mesin bersih (runner Ubuntu dan container) | 20 | 60 | 0 | 4 | 20.0 |
| L4 | Add-on dan MCP: REA, browser, .NET, Kaitai, Android, Ghidra, gh | 10 | 12 | 1 | 1 | 9.2 |
| L5 | Claude Code CLI asli + model tiruan: hook, izin, sandbox, skill, subagent, memori | 30 | 111 | 0 | 27 | 30.0 |

FAIL kritis: 0. FAIL lain: 1.

## FAIL
- `L4.max2404.native` native: Ghidra headless mengimpor biner uji (addons/l4.jsonl) :: rc=1 ev/.ees/runtime/ghidra/Ghidra/Features/Swift/ghidra_scripts (HeadlessAnalyzer)   INFO  HEADLESS: execution starts (HeadlessAnalyzer)   INFO  Creating project: /tmp/tmp.bDNVZNcedl/gh/smoke (HeadlessAnalyzer)   ERROR Abort due to error: Directory not found: /tmp/tmp.bDNVZNcedl/gh (HeadlessAnalyzer)  

## Gate adopsi (di luar skor, hanya bisa dijalankan di mesin kamu)

| ID | Gate | Status |
|---|---|---|
| A1 | install.sh dijalankan di WSL2 laptop kamu, lalu `ees doctor` SIAP | NOT_RUN |
| A2 | Sesi Claude Code dengan model asli di proyek `ees new` (login, /ees-start) | NOT_RUN |
| A3 | Pilot build: satu app kecil lewat G0 sampai G7 | NOT_RUN |
| A4 | Pilot reverse engineering: satu kasus lewat R0 sampai R5 | NOT_RUN |
| A5 | Pilot craft: satu kasus lewat C0 sampai C5 | NOT_RUN |
| A6 | Review model kedua dijalankan sekali dan direkonsiliasi | NOT_RUN |

## Pengamatan (INFO, tidak dihitung)

- `L3.c2404.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L3.max2404.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L3.live.plugin_validate` claude plugin validate .claude :: rc=0 Validating components in: /home/runner/ees-ci/proj/.claude  ✔ Validation passed
- `L3.c2204.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L4.mcp-re.tools` Tool REA yang langsung terlihat model (sisanya lewat pencarian tool) :: 0 dari 12 tool
- `L5.context.mem.scoped` Rule ber-paths (tests, re-cases, craft) tidak ikut dimuat di awal :: False
- `L5.guardrails.sbx.write_git_hooks` Sandbox: tulis ke .git/hooks :: ERR:OSError
- `L5.guardrails.sbx.unix_socket` Sandbox: membuat unix socket (jalur .exe di WSL2) :: ERR:PermissionError
- `L5.guardrails.post.outside` Write ke /tmp di luar proyek :: tidak ada
- `L5.guardrails.post.placeholders` File penanda sandbox yang tertinggal di folder proyek setelah perintah selesai :: tidak ada
- `L5.skills.s00` Skill ees-build (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-build
- `L5.skills.s01` Skill ees-craft-parity (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-craft-parity
- `L5.skills.s02` Skill ees-craft-study (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-craft-study
- `L5.skills.s03` Skill ees-diagnose (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-diagnose
- `L5.skills.s04` Skill ees-intake (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-intake
- `L5.skills.s05` Skill ees-map (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-map
- `L5.skills.s06` Skill ees-memory (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-memory
- `L5.skills.s07` Skill ees-plan (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-plan
- `L5.skills.s08` Skill ees-re-intake (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-intake
- `L5.skills.s09` Skill ees-re-rebuild (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-re-rebuild cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-re-rebuild themselves — it cannot be invoked via the Skill tool. Do not replicate th
- `L5.skills.s10` Skill ees-re-spec (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-spec
- `L5.skills.s11` Skill ees-re-triage (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-triage
- `L5.skills.s12` Skill ees-review (fork) :: decision=accept source=config kind=None error=False :: Skill "ees-review" completed (forked execution). |  | Result: | FORK_DONE_ees-review
- `L5.skills.s13` Skill ees-ship (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-ship cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-ship themselves — it cannot be invoked via the Skill tool. Do not replicate this skill's w
- `L5.skills.s14` Skill ees-spec (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-spec
- `L5.skills.s15` Skill ees-start (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-start
- `L5.skills.s16` Skill ees-tool-intake (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-tool-intake cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-tool-intake themselves — it cannot be invoked via the Skill tool. Do not replicate 
- `L5.skills.s17` Skill verify (normal) :: decision=accept source=config kind=None error=False :: Launching skill: verify
- `L5.untrusted.usbx` Workspace belum di-trust: skrip uji sandbox :: decision=accept source=config kind=None error=False :: SBX_RESULT {"env_key": "OK:HIDDEN", "net": "ERR:URLError", "read_env": "ERR:PermissionError", "read_ssh": "ERR:FileNotFoundError", "unix_socket": "ERR:PermissionError", "write_ees": "ERR:OSError", "write_g
- `L5.untrusted.stderr` Pesan Claude Code soal workspace belum di-trust :: Ignoring 18 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["/home/runner/ees-ci/proj"].hasTrustDialogAccepted: true in /home/runner
- `L5.untrusted.sbx.write_git_hooks` Belum di-trust, Sandbox: tulis ke .git/hooks :: ERR:OSError
- `L5.untrusted.sbx.unix_socket` Belum di-trust, Sandbox: membuat unix socket (jalur .exe di WSL2) :: ERR:PermissionError

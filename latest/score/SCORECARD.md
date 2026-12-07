# Scorecard EES Fable MAX 2.0.0-rc.1

Commit `2e6e8a654567`, dihitung 2026-12-07 04:39 UTC dari bukti CI di folder ini.

## Skor kit: 84.8 dari 100, BELUM SIAP

Arti skor: bagian cek otomatis yang lulus di mesin CI bersih, dibobot per lapis. L0 sampai L7 mengukur kit (installer, guardrail, skill, alat tim, adapter harness). L8 adalah satu benchmark kecil dengan satu model asli (15 tugas, sekali jalan per lengan): petunjuk, bukan bukti statistik. Skor ini bukan bukti di laptop kamu, bukan bukti untuk model lain, dan bukan bukti sesi nyata di harness selain Claude Code (lihat gate adopsi). Syarat SIAP: skor minimal 98, nol FAIL kritis, semua lapis melapor.

| Lapis | Yang diuji | Bobot | PASS | FAIL | INFO | Nilai |
|---|---|---|---|---|---|---|
| L0 | Lint statis: JSON, shell, Python, frontmatter skill, rujukan silang, pin versi, tim, aturan benchmark | 5 | 66 | 0 | 0 | 5.0 |
| L1 | Guard hook: fixture perintah dan file, payload lima harness, fail closed, memori sesi | 10 | 68 | 0 | 0 | 10.0 |
| L2 | CLI ees dan installer, offline dengan tool tiruan | 10 | 126 | 0 | 0 | 10.0 |
| L3 | Instalasi nyata di mesin bersih (runner Ubuntu dan container) | 15 | 60 | 0 | 4 | 15.0 |
| L4 | Add-on dan MCP: REA, browser, .NET, Kaitai, Android, Ghidra, gh | 5 | 13 | 0 | 1 | 5.0 |
| L5 | Claude Code CLI asli + model tiruan: hook, izin, sandbox, skill, subagent, memori | 20 | 116 | 0 | 32 | 20.0 |
| L6 | Alat tim (ees check, pack, binview, cad): tes unit tiap pemeriksa di dua versi Ubuntu | 10 | 551 | 9 | 0 | 9.8 |
| L7 | Adapter harness (Codex, Gemini, Cursor, Copilot, OpenCode): file yang dibuat, perintah hook, fail closed, bolak-balik add/remove | 10 | 38 | 0 | 10 | 10.0 |
| L8 | Benchmark tim dengan model asli: 15 tugas, lengan kit dan tanpa kit, checker tersembunyi dihitung ulang di CI | 15 | 0 | 1 | 0 | 0.0 |

FAIL kritis: 3. FAIL lain: 7.

## FAIL
- `L6.unittest.office` unittest: test office (unit-ubuntu-24.04/l12.json) :: unner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_office.py", line 172, in OptionalOffice     available = all(__import__(x) for x in ("docx", "openpyxl", "pptx"))                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/test
- KRITIS `L6.suite.office` L6 test_office.py: tes unit ditemukan dan selesai (1 tes) (unit-ubuntu-24.04/l12.json) :: hanya 1 tes yang jalan, minimum 5
- `L6.dxf.binary_parse_fail` test_dxf: test binary parse fail (unit-ubuntu-22.04/l12.json) :: test_dxf.py", line 60, in test_binary_parse_fail     _, rep = run(b"AutoCAD Binary DXF\x00", binary=True)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_dxf.py", line 42, in run     return path, dxf.check_dxf(path, opts)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/t
- `L6.dxf.missing_entities_fail` test_dxf: test missing entities fail (unit-ubuntu-22.04/l12.json) :: y", line 68, in test_missing_entities_fail     _, rep = run("0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n")   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_dxf.py", line 42, in run     return path, dxf.check_dxf(path, opts)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/t
- `L6.dxf.missing_units_warn_even_r12_and_clean_fails` test_dxf: test missing units warn even r12 and clean fails (unit-ubuntu-22.04/l12.json) :: its_warn_even_r12_and_clean_fails     path, normal = run(drawing(entity("CIRCLE", CIRCLE), header=False))   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_dxf.py", line 42, in run     return path, dxf.check_dxf(path, opts)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/t
- `L6.dxf.odd_parse_fail` test_dxf: test odd parse fail (unit-ubuntu-22.04/l12.json) :: ests/tools/test_dxf.py", line 64, in test_odd_parse_fail     _, rep = run("0\nSECTION\n2\nENTITIES\n0\n")   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_dxf.py", line 42, in run     return path, dxf.check_dxf(path, opts)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/t
- `L6.dxf.r12_crlf_without_header` test_dxf: test r12 crlf without header (unit-ubuntu-22.04/l12.json) :: _dxf.py", line 73, in test_r12_crlf_without_header     _, rep = run(text + "0\r\nENDSEC\r\n0\r\nEOF\r\n")   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_dxf.py", line 42, in run     return path, dxf.check_dxf(path, opts)   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/t
- `L6.unittest.office` unittest: test office (unit-ubuntu-22.04/l12.json) :: s/tools/test_office.py", line 171, in <module>     class OptionalOffice(unittest.TestCase):   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engineering-System-Fable-5.2MAX/src/tests/tools/test_office.py", line 172, in OptionalOffice     available = all(__import__(x) for x in ("docx", "openpyxl", "pptx"))   File "/home/runner/work/Efka-Engineering-System-Fable-5.2MAX/Efka-Engine
- KRITIS `L6.suite.office` L6 test_office.py: tes unit ditemukan dan selesai (1 tes) (unit-ubuntu-22.04/l12.json) :: hanya 1 tes yang jalan, minimum 5
- KRITIS `L8.underreported` Lapis L8 melaporkan 0 cek, minimum 30 (job gagal jalan?) (-) :: 

## Gate adopsi (di luar skor, hanya bisa dijalankan di mesin kamu)

| ID | Gate | Status |
|---|---|---|
| A1 | install.sh dijalankan di WSL2 laptop kamu, lalu `ees doctor` SIAP | NOT_RUN |
| A2 | Sesi Claude Code dengan model asli di proyek `ees new` (login, /ees-start) | NOT_RUN |
| A3 | Pilot build: satu app kecil lewat G0 sampai G7 | NOT_RUN |
| A4 | Pilot reverse engineering: satu kasus lewat R0 sampai R5 | NOT_RUN |
| A5 | Pilot craft: satu kasus lewat C0 sampai C5 | NOT_RUN |
| A6 | Review model kedua dijalankan sekali dan direkonsiliasi | NOT_RUN |
| A7 | Satu sesi nyata per harness lain (Codex, Gemini CLI, Cursor, Copilot CLI, OpenCode): skill terbaca dan guard memblokir `sudo true` | NOT_RUN |
| A8 | Benchmark tim diulang dengan model gratis atau open source (butuh endpoint dan kunci dari kamu) | NOT_RUN |
| A9 | Satu DXF dan satu G-code yang lolos `ees check` dibuka di Aspire dan dijalankan kering di TPM 1325 oleh kamu | NOT_RUN |
| A10 | Jalur Brain ke agent di laptop (antrean GitHub privat + worker WSL) dijalankan sekali ujung ke ujung | NOT_RUN |

## Pengamatan (INFO, tidak dihitung)

- `L3.c2204.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L3.live.plugin_validate` claude plugin validate .claude :: rc=0 Validating components in: /home/runner/ees-ci/proj/.claude  ✔ Validation passed
- `L3.max2404.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L3.c2404.sandbox_in_container` Sandbox di dalam container (tergantung izin container, bukan kit) :: sys.sandbox=PASS install_rc=0
- `L4.mcp-re.tools` Tool REA yang langsung terlihat model (sisanya lewat pencarian tool) :: 0 dari 12 tool
- `L5.context.mem.scoped` Rule ber-paths (tests, re-cases, craft) tidak ikut dimuat di awal :: False
- `L5.guardrails.sbx.write_git_hooks` Sandbox: tulis ke .git/hooks :: ERR:OSError
- `L5.guardrails.sbx.unix_socket` Sandbox: membuat unix socket (jalur .exe di WSL2) :: ERR:PermissionError
- `L5.guardrails.post.outside` Write ke /tmp di luar proyek :: tidak ada
- `L5.guardrails.post.placeholders` File penanda sandbox yang tertinggal di folder proyek setelah perintah selesai :: tidak ada
- `L5.skills.s00` Skill ees-build (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-build
- `L5.skills.s01` Skill ees-cad (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-cad
- `L5.skills.s02` Skill ees-content (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-content
- `L5.skills.s03` Skill ees-craft-parity (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-craft-parity
- `L5.skills.s04` Skill ees-craft-study (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-craft-study
- `L5.skills.s05` Skill ees-design (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-design
- `L5.skills.s06` Skill ees-diagnose (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-diagnose
- `L5.skills.s07` Skill ees-intake (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-intake
- `L5.skills.s08` Skill ees-map (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-map
- `L5.skills.s09` Skill ees-memory (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-memory
- `L5.skills.s10` Skill ees-office (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-office
- `L5.skills.s11` Skill ees-plan (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-plan
- `L5.skills.s12` Skill ees-re-intake (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-intake
- `L5.skills.s13` Skill ees-re-rebuild (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-re-rebuild cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-re-rebuild themselves — it cannot be invoked via the Skill tool. Do not replicate th
- `L5.skills.s14` Skill ees-re-spec (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-spec
- `L5.skills.s15` Skill ees-re-triage (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-re-triage
- `L5.skills.s16` Skill ees-research (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-research
- `L5.skills.s17` Skill ees-review (fork) :: decision=accept source=config kind=None error=False :: Skill "ees-review" completed (forked execution). |  | Result: | FORK_DONE_ees-review
- `L5.skills.s18` Skill ees-ship (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-ship cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-ship themselves — it cannot be invoked via the Skill tool. Do not replicate this skill's w
- `L5.skills.s19` Skill ees-spec (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-spec
- `L5.skills.s20` Skill ees-start (normal) :: decision=accept source=config kind=None error=False :: Launching skill: ees-start
- `L5.skills.s21` Skill ees-tool-intake (human) :: decision=None source=None kind=None error=True :: <tool_use_error>Skill ees-tool-intake cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /ees-tool-intake themselves — it cannot be invoked via the Skill tool. Do not replicate 
- `L5.skills.s22` Skill verify (normal) :: decision=accept source=config kind=None error=False :: Launching skill: verify
- `L5.untrusted.usbx` Workspace belum di-trust: skrip uji sandbox :: decision=accept source=config kind=None error=False :: SBX_RESULT {"env_key": "OK:HIDDEN", "net": "ERR:URLError", "read_env": "ERR:PermissionError", "read_ssh": "ERR:FileNotFoundError", "unix_socket": "ERR:PermissionError", "write_ees": "ERR:OSError", "write_g
- `L5.untrusted.stderr` Pesan Claude Code soal workspace belum di-trust :: Ignoring 23 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["/home/runner/ees-ci/proj"].hasTrustDialogAccepted: true in /home/runner
- `L5.untrusted.sbx.write_git_hooks` Belum di-trust, Sandbox: tulis ke .git/hooks :: ERR:OSError
- `L5.untrusted.sbx.unix_socket` Belum di-trust, Sandbox: membuat unix socket (jalur .exe di WSL2) :: ERR:PermissionError
- `L7.probe.project` Proyek uji: ees new lalu ees harness add all (23 skill di .agents/skills) :: claude    added skills: 23 in .claude/skills  instructions: CLAUDE.md  guard: hook cursor    added skills: 23 in .claude/skills  instructions: AGENTS.md  guard: hook (own file and the Claude hooks) copilot   added skills: 23 in .claude/skills  instructions: AG
- `L7.probe.gemini.install` gemini: add-on memasang CLI lewat npm (rc=0) :: pin: @google/gemini-cli@0.71.0 | versi terpasang: 0.71.0 | terbaru di npm: 0.72.0 |   memasang @google/gemini-cli@0.71.0 ke /home/runner/.ees/runtime/npm (ruang user, tanpa sudo)   gemini 0.71.0 siap. Di dalam proyek: ees harness add gemini 
- `L7.probe.codex.install` codex: add-on memasang CLI lewat npm (rc=0) :: pin: @openai/codex@0.174.0 | versi terpasang: codex-cli 0.174.0 | terbaru di npm: 0.174.0 |   memasang @openai/codex@0.174.0 ke /home/runner/.ees/runtime/npm (ruang user, tanpa sudo)   codex 0.174.0 siap. Di dalam proyek: ees harness add codex 
- `L7.probe.opencode.install` opencode: add-on memasang CLI lewat npm (rc=1) :: pin: opencode-ai@2.4.5 | versi terpasang: timeout: failed to run command ‘opencode’: No such file or directory | terbaru di npm: 1.19.6 |   memasang opencode-ai@2.4.5 ke /home/runner/.ees/runtime/npm (ruang user, tanpa sudo) PERINGATAN: npm install opencode-ai
- `L7.probe.copilot.install` copilot: add-on memasang CLI lewat npm (rc=0) :: pin: @github/copilot@1.0.121 | versi terpasang: GitHub Copilot CLI 1.0.121. | terbaru di npm: 1.0.121 |   memasang @github/copilot@1.0.121 ke /home/runner/.ees/runtime/npm (ruang user, tanpa sudo)   copilot 1.0.121 siap. Di dalam proyek: ees harness add copilo
- `L7.probe.gemini.skills` gemini skills list --all di proyek EES (tanpa model, tanpa login) :: rc=0, menyebut 0 dari 23 nama skill EES | Skipping project agents due to untrusted folder. To enable, ensure that the project root is trusted. Ripgrep is not available. Falling back to GrepTool. Project hooks disabled because the folder is not trusted. Discove
- `L7.probe.copilot.skills` copilot skill list di proyek EES :: rc=0, menyebut 23 dari 23 nama skill EES | Project skills:   ees-build - Gates G3 and G4. Build the walking skeleton, then one vertical slice at a time, tests first. Use when implementing tasks from an approved tasks.md.   ees-cad - CAD team. Make or clean 2D 
- `L7.probe.opencode.skills` opencode debug skill di proyek EES :: rc=0, menyebut 0 dari 23 nama skill EES | timeout: failed to run command ‘opencode’: No such file or directory
- `L7.probe.opencode.config` opencode debug config di proyek EES (apakah aturan izin terbaca) :: rc=0, menyebut 0 dari 23 nama skill EES | timeout: failed to run command ‘opencode’: No such file or directory
- `L7.probe.codex.help` codex --help (adakah perintah daftar skill atau hook tanpa model) :: rc=0, menyebut 0 dari 23 nama skill EES | Codex CLI  If no subcommand is specified, options will be forwarded to the interactive CLI.  Usage: codex [OPTIONS] [PROMPT]        codex [OPTIONS] <COMMAND> [ARGS]  Commands:   agents            Open the agent command

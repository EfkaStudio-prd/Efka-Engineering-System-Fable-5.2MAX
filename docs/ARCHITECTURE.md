# Arsitektur

## Tiga lapis

1. **Mesin** (`install.sh`): paket apt (git, curl, python3, bubblewrap, socat, ripgrep, jq, unzip, xz-utils), Claude Code dari installer resmi, uji sandbox, add-on, perintah `ees` di `~/.local/bin`, catatan di `~/.ees/install.json`. Opsi `--harness` mencatat adapter yang dipilih untuk proyek baru.
2. **Proyek** (`ees new`, `ees init`): isi folder `kit/` disalin ke proyek dan dicatat di `.ees/manifest.json` dengan SHA-256 per file. `ees harness add` menambahkan adapter agent yang diminta dan mencatat semua file buatannya di `.ees/harness.json`; `remove` memakai manifest itu untuk membalik perubahan.
3. **Sesi** (Claude Code atau harness lain): membaca instruksi, rules, skill dan subagent; setiap panggilan tool yang didukung lewat guard atau aturan adapter; perintah shell berjalan di dalam sandbox bubblewrap bila harness dasar dipakai.

## Isi kit di proyek

| Bagian | Lokasi | Guna |
|---|---|---|
| Aturan utama | `AGENTS.md`, `CLAUDE.md`, `REVIEW.md` | gate, definisi selesai, aturan keras |
| Guardrail | `.claude/settings.json`, `.claude/hooks/` | izin, sandbox, hook fail closed |
| Skill | `.claude/skills/` | 23 prosedur, termasuk enam skill start tim |
| Subagent | `.claude/agents/` | verifier, reviewer, security, RE analyst (tanpa Edit dan Write) |
| Rules | `.claude/rules/` | keamanan selalu dimuat; tests, cases, craft dimuat per path |
| Memori | `docs/STATE.md`, `docs/GLOSSARY.md`, `docs/decisions/`, `docs/handoffs/` | memori yang bisa dibaca manusia |
| Bukti | `docs/evidence/`, `docs/specs/`, `cases/`, `craft/` | artefak per gate |

## Enam tim

`teams/teams.json` adalah sumber data enam tim: BUILD, DESIGN, RESEARCH, CONTENT, OFFICE dan CAD. `teams/CATALOG.md` berisi referensi kit eksternal; `install.sh` dan `ees init` tidak memasangnya. `ees team` membaca sumber data itu dan menampilkan start skill, skill, alat dan gate tiap tim. Skill start `ees-start` memilih jalur lama BUILD atau meneruskan ke `ees-design`, `ees-research`, `ees-content`, `ees-office` atau `ees-cad`.

## Alat tim

`lib/eesx/` berisi modul Python standard library only untuk checker dan alat deterministik yang dipanggil oleh `bin/ees`: `ees check` untuk G-code, DXF, STL, web, diagram, dokumen, prose, citation, secrets dan pemilihan `auto`; `ees pack` untuk outline berukuran; `ees binview` untuk triage biner statis tanpa menjalankannya; serta `ees cad writer`, `ees cad init`, `ees team` dan `ees harness`.

## Harness adapter dan guard auto mode

`ees harness add` membuat adapter untuk Cursor, GitHub Copilot CLI, OpenCode, Codex CLI, Gemini CLI dan target generic agents. Adapter dapat menyalin skill ke `.agents/skills`, menggabungkan konfigurasi hook atau aturan deny, dan menulis manifest supaya `ees harness remove` dapat mengambil kembali hanya perubahan milik kit. OpenCode memakai aturan deny karena tidak menyediakan pre-tool hook; target generic agents hanya menyalin skill dan tidak mendapat guard.

`ees worker` (modul `lib/eesx/worker.py`) adalah worker antrean git: orchestrator menulis job ke repository privat, worker di mesin kamu mengambilnya, menyusun perintah sendiri dari config lokal tanpa shell, lalu menulis hasil kembali ke repository itu. Bawaannya hanya perintah `ees` baca saja; jenis job agent mati sampai kamu menambah profil agent. Rincian dan batasnya ada di [WORKER-LINK.md](WORKER-LINK.md). Belum dijalankan di laptop (gate A10, NOT_RUN).

Guard di `kit/.claude/hooks/ees_guard.py` memiliki mode `auto`. Mode ini menormalkan nama dan payload tool dari Claude Code, Codex CLI, Gemini CLI, Cursor dan Copilot CLI, lalu memilih pemeriksaan shell atau file berdasarkan nama tool. Payload yang tidak bisa dibaca dan error internal diblokir dengan exit 2. Mode ini adalah pattern matching dan tidak bisa melihat isi skrip atau one-liner interpreter; sandbox OS tetap menjadi lapisan belakang.

## Tiga jalur

- **Build**: `/ees-start` lalu `ees-intake` (G0), `ees-spec` (G1), `ees-plan` (G2), `ees-build` (G3, G4), `verify` (G5), `ees-review` (G6), `ees-ship` (G7), `ees-memory` (G8).
- **Reverse engineering**: `ees-re-intake` (R0, R1), `ees-re-triage` (R2, R3), `ees-re-spec` (R4, R5), `ees-re-rebuild` (R6 sampai R8).
- **Craft**: `ees-craft-study` (C0 sampai C2), jalur build untuk C3, `ees-craft-parity` (C4, C5).
- **Tim baru**: `ees-design`, `ees-research`, `ees-content`, `ees-office` dan `ees-cad` memulai alur khusus masing-masing; alat gate-nya tetap dipanggil lewat `ees`.
- Pendukung: `ees-map`, `ees-diagnose`, `ees-tool-intake`.

Tiga skill hanya bisa dijalankan manusia: `ees-ship`, `ees-tool-intake`, `ees-re-rebuild`.

## Benchmark

`bench/` berisi aturan, task publik, checker tersembunyi dan runner L8. `bench/bench.py` menjalankan selftest checker, menyiapkan dua arm, mengumpulkan perubahan dan menghitung ulang checker pada salinan sementara. Ia tidak membuktikan mutu umum, sesi harness nyata atau hasil di mesin pemilik. Laporan benchmark belum dibuat dan akan dicatat di `docs/BENCHMARK.md`, `bench/ERRATA.md` dan `bench/README.md`.

## Aturan update

- File kit yang belum kamu ubah diperbarui oleh `ees update`.
- File yang sudah kamu ubah tidak ditimpa; versi kit ditaruh sebagai file baru dengan akhiran `-new`.
- File benih (AGENTS.md, CLAUDE.md, REVIEW.md, STATE, GLOSSARY, TOOLS, skill `verify`) tidak pernah disentuh setelah ada.
- `settings.json`, `.mcp.json` dan `.gitignore` digabung; aslinya dicadangkan di `.ees/backup/`.

Rincian keamanan: [SECURITY.md](SECURITY.md). Rincian uji: [TESTING.md](TESTING.md).

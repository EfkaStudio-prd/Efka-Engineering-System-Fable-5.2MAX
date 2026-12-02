# Arsitektur

## Tiga lapis
1. **Mesin** (`install.sh`): paket apt (git, curl, python3, bubblewrap, socat, ripgrep, jq, unzip, xz-utils), Claude Code dari installer resmi, uji sandbox, add-on, perintah `ees` di `~/.local/bin`, catatan di `~/.ees/install.json`.
2. **Proyek** (`ees new`, `ees init`): isi folder `kit/` disalin ke proyek dan dicatat di `.ees/manifest.json` dengan SHA-256 per file.
3. **Sesi** (Claude Code): membaca `CLAUDE.md` (mengimpor `AGENTS.md`), rules, skill dan subagent; setiap panggilan tool lewat hook dan aturan izin; perintah shell jalan di dalam sandbox bubblewrap.

## Isi kit di proyek
| Bagian | Lokasi | Guna |
|---|---|---|
| Aturan utama | `AGENTS.md`, `CLAUDE.md`, `REVIEW.md` | gate, definisi selesai, aturan keras |
| Guardrail | `.claude/settings.json`, `.claude/hooks/` | izin, sandbox, hook fail closed |
| Skill | `.claude/skills/` | 18 prosedur, dipanggil sesuai gate |
| Subagent | `.claude/agents/` | verifier, reviewer, security, RE analyst (tanpa Edit dan Write) |
| Rules | `.claude/rules/` | keamanan selalu dimuat; tests, cases, craft dimuat per path |
| Memori | `docs/STATE.md`, `docs/GLOSSARY.md`, `docs/decisions/`, `docs/handoffs/` | memori yang bisa dibaca manusia |
| Bukti | `docs/evidence/`, `docs/specs/`, `cases/`, `craft/` | artefak per gate |

## Tiga jalur
- **Build**: `/ees-start` lalu `ees-intake` (G0), `ees-spec` (G1), `ees-plan` (G2), `ees-build` (G3, G4), `verify` (G5), `ees-review` (G6), `ees-ship` (G7), `ees-memory` (G8).
- **Reverse engineering**: `ees-re-intake` (R0, R1), `ees-re-triage` (R2, R3), `ees-re-spec` (R4, R5), `ees-re-rebuild` (R6 sampai R8).
- **Craft**: `ees-craft-study` (C0 sampai C2), jalur build untuk C3, `ees-craft-parity` (C4, C5).
- Pendukung: `ees-map`, `ees-diagnose`, `ees-tool-intake`.

Tiga skill hanya bisa dijalankan manusia: `ees-ship`, `ees-tool-intake`, `ees-re-rebuild`.

## Aturan update
- File kit yang belum kamu ubah diperbarui oleh `ees update`.
- File yang sudah kamu ubah tidak ditimpa; versi kit ditaruh sebagai `<file>.ees-new`.
- File benih (AGENTS.md, CLAUDE.md, REVIEW.md, STATE, GLOSSARY, TOOLS, skill `verify`) tidak pernah disentuh setelah ada.
- `settings.json`, `.mcp.json` dan `.gitignore` digabung; aslinya dicadangkan di `.ees/backup/`.

Rincian keamanan: [SECURITY.md](SECURITY.md). Rincian uji: [TESTING.md](TESTING.md).

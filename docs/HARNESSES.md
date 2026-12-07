# Harness coding agent

Dokumen ini menjelaskan adapter untuk tujuh target. Base kit hidup di `.claude/`, dengan `AGENTS.md` dan guard hook. `ees harness list` menampilkan target. `ees harness status` membaca kondisi project. Status verifikasi real session tetap **NOT_RUN** bila belum dijalankan.

## Cara pasang

Saat install mesin, `bash install.sh --harness codex,gemini` mencatat default harness untuk project baru. `--dry-run` hanya menampilkan rencana. Pilihan installer yang diterima code adalah `claude`, `codex`, `gemini`, `opencode`, `copilot`, dan `cursor`.

Di project, `ees new path --harness codex,gemini` membuat project baru lalu memasang adapter. `ees init . --harness codex,gemini` memasang kit ke folder yang sudah ada lalu memasang adapter. Help command menyebut `codex`, `gemini`, `cursor`, `copilot`, dan `opencode`; untuk target umum `agents`, pakai command adapter langsung.

Perintah adapter:

- `ees harness list` menampilkan folder skill, instruction file, guard level, dan file yang akan ditulis.
- `ees harness status` membaca adapter yang sudah tercatat dan guard yang terhubung.
- `ees harness add <id>` memasang satu adapter. `ees harness add all` memasang semua target yang bisa ditambahkan oleh action itu.
- `ees harness remove <id>` melepas satu adapter. `ees harness remove all` melepas semua adapter yang tercatat.
- `ees harness sync` melepas lalu memasang ulang adapter yang tercatat, untuk menyegarkan hasil setelah update.
- Tambahkan `--dry-run` ke action untuk melihat rencana tanpa menulis.

Setiap write adapter dicatat di `.ees/harness.json`. Untuk `codex`, `gemini`, dan `agents`, isi skill disalin ke `.agents/skills` dengan frontmatter yang diperkecil menjadi `name` dan `description`. Field Claude-only tidak dibawa sebagai field yang sama. Skill yang disalin hanya mempertahankan name dan description pada frontmatter, lalu body-nya.

## Peta tujuh target

| ID | Skill folder yang dibaca | Instruction file | Yang ditulis `ees harness add` | Guard level | Cara blocking |
|---|---|---|---|---|---|
| `claude` | `.claude/skills` | `CLAUDE.md` | Tidak ada write adapter. Ini base kit. | hook | Hook base di `.claude/settings.json` menjalankan `guard.sh` pada event pre-tool, dengan mode `bash`, `files`, atau `auto` sesuai event. Guard menolak call berbahaya dengan exit code 2. |
| `cursor` | `.claude/skills` | `AGENTS.md` | `.cursor/hooks.json` untuk `beforeShellExecution`. Cursor juga memakai Claude hooks di `.claude/settings.json`. | hook | Hook mode `auto` menerima payload tool. Command yang diblok membuat guard exit 2. Jika guard tidak ada atau rusak, generated command berakhir dengan `|| exit 2`. |
| `copilot` | `.claude/skills` | `AGENTS.md` | Folder `.github/hooks`, file bernama `ees-guard.json`, event `preToolUse`. Copilot juga memakai Claude hooks. | hook | Sama, yaitu guard menjalankan mode `auto` dan exit 2 berarti deny. |
| `opencode` | `.claude/skills` | `AGENTS.md` | `opencode.jsonc`, atau `opencode.json` bila file itu sudah ada, berisi deny rules. | rules | Tidak ada shell hook. OpenCode memakai static deny rules. Ini bukan guard hook penuh. Approval prompt harus tetap aktif. |
| `codex` | `.agents/skills` | `AGENTS.md` | Skill copies dan `.codex/hooks.json` dengan `PreToolUse` untuk Bash, patch, Edit, dan Write. | hook | Guard command mode `auto` memblokir dengan exit 2. Hook Codex perlu dipercaya sekali melalui `/hooks`. |
| `gemini` | `.agents/skills` | `AGENTS.md` | Skill copies, hooks, dan `context.fileName` di `.gemini/settings.json`. | hook | Hook `BeforeTool` menjalankan mode `auto`. Exit 2 adalah block. Generated command tidak bergantung pada variable project directory harness. |
| `agents` | `.agents/skills` | `AGENTS.md` | Skill copies di `.agents/skills` saja. | none | Tidak ada guard yang dipasang. Gunakan sandbox atau approval mode milik host tersebut. |

Untuk hook adapter, command generated mencari `.claude/hooks/guard.sh` dari `$PWD` ke atas. Ia tidak bergantung pada `CLAUDE_PROJECT_DIR` atau `GEMINI_PROJECT_DIR`. `guard.sh` memakai Python guard bila tersedia. Mode `bash`, `files`, dan `auto` fail closed jika Python atau file guard hilang. Mode `format` dan `session` tidak memblok.

## Apa yang sudah dites

### 1. Ada test di repository

Fixture guard ada di [tests/fixtures/guard_harness.jsonl](../tests/fixtures/guard_harness.jsonl), dengan jumlah payload per harness berikut. `agents` dan `opencode` tidak punya payload pada fixture ini, jadi jumlahnya 0.

| Harness | Jumlah payload fixture |
|---|---:|
| `claude` | 21 |
| `cursor` | 12 |
| `copilot` | 16 |
| `opencode` | 0 |
| `codex` | 13 |
| `gemini` | 18 |
| `agents` | 0 |

Adapter add, remove, dry-run, config shape, path safety, dan shared skill copy punya unit test di [tests/tools/test_harness.py](../tests/tools/test_harness.py). Runner untuk semua payload guard dan exit code ada di [tests/l1_harness.py](../tests/l1_harness.py). Test ini memanggil script guard repository dengan payload fixture, bukan sesi coding agent real.

### 2. Hanya dibaca dari vendor documentation

Catatan riset [research/harness_map.md](research/harness_map.md) ditulis pada 2026-12-06 dari dokumentasi vendor. Catatan vendor menyatakan hook dan permission behavior seperti `PreToolUse`, `BeforeTool`, `beforeShellExecution`, dan `preToolUse`. Catatan itu juga menyatakan bahwa OpenCode tidak punya shell pre-tool hook yang terverifikasi, sehingga adapter memakai permissions. Klaim vendor tersebut adalah hasil baca dokumentasi, bukan bukti sesi di mesin ini.

Semua item yang ditandai **NOT VERIFIED** di catatan riset itu tetap NOT VERIFIED. Daftarnya mencakup: tidak ada numbered Agent Skills spec version atau tagged release; exact Cursor IDE stable version, Ubuntu install command, user Rules path, dan pembagian nama terminal UI atau Grok Build; exact Claude installer command, full extension frontmatter matrix, dan semua headless permission flags; Codex AGENTS import syntax, custom command directory, custom subagent directory, dan status `.codex/skills` sebagai native alias; Gemini exact `BeforeTool` decision JSON schema, subagent frontmatter, dan sandbox flags; Copilot VS Code hook atau MCP details, imports atau size limits, exact headless `-p`, dan Ubuntu install command; OpenCode shell pre-tool hook API; serta semua field lain untuk Pi, Amp, Qwen Code, Kiro, Droid, Cline, Roo, Kilo, Antigravity, Windsurf, Goose, Zed, dan Aider. Versi, detail, dan behavior yang tidak ditemukan di official source tidak dianggap terverifikasi.

### 3. NOT_RUN

Sesi real di Codex CLI, Gemini CLI, Cursor, Copilot CLI, dan OpenCode adalah **NOT_RUN**. Run dengan model free atau open-source juga **NOT_RUN**. Tidak ada klaim bahwa skill terbaca dalam sesi asli atau bahwa guard memblokir `sudo true` di host tersebut.

## Batas yang diketahui

- Sebagian harness memperlakukan hook gagal sebagai allow kecuali hook exit code 2. Karena itu command generated diakhiri dengan `|| exit 2`.
- Project hook dapat membutuhkan trust satu kali. Codex secara eksplisit memberi catatan trust melalui `/hooks`.
- OpenCode hanya mendapat deny rules, bukan shell hook.
- `agents` hanya mendapat skill copies tanpa guard wiring.
- Copy skill untuk shared host mempertahankan body, tetapi frontmatter hanya name dan description. Field Claude-only tidak ikut sebagai konfigurasi portable.
- L1 fixture menutup Claude, Codex, Gemini, Cursor, dan Copilot. Fixture itu tidak menutup OpenCode rules atau `agents` host.
- Test fixture bukan bukti bahwa CLI vendor real, model real, sandbox vendor, atau permission UI bekerja sama di laptop.

## Temuan dari CI (7 Des 2026)

Job `harness` di CI memasang empat CLI lain lewat add-on dan menjalankan perintah yang tidak butuh model atau login. Ini pengamatan, bukan sesi nyata; gate A7 tetap NOT_RUN.

- Copilot CLI 1.0.121: `copilot skill list` menyebut 23 dari 23 skill EES di proyek.
- Gemini CLI 0.71.0: terpasang. `gemini skills list --all` tidak menampilkan skill proyek karena folder belum di-trust, dan hook proyek dimatikan sampai folder di-trust. Jadi skill dan guard baru aktif setelah kamu trust folder itu di Gemini CLI.
- Codex CLI 0.174.0: terpasang. Tidak ada perintah daftar skill tanpa model, jadi belum ada pengamatan soal skill.
- OpenCode 1.19.6 (versi terbaru di npm; pin awal 2.4.5 tidak ada di npm): **adapter belum bekerja**. OpenCode menolak `opencode.jsonc` buatan adapter dengan pesan bahwa aturan izin format V2 tidak didukung OpenCode V1. Jangan jalankan `ees harness add opencode` atau `ees harness add all` di proyek yang dipakai dengan OpenCode 1.x; kalau sudah, lepas dengan `ees harness remove opencode`. Perbaikan (menulis aturan format V1) belum dibuat.

## Melepas lagi

Jalankan `ees harness remove <id>`, atau `ees harness remove all`. Adapter membaca `.ees/harness.json` untuk tahu file yang dibuat, byte lama, dan hash yang dicatat.

Jika file buatan EES belum berubah, file itu dihapus. Jika config plain JSON punya isi lama yang tersimpan, isi lama dipulihkan. Jika config plain JSON sudah berubah, entry EES dilepas sambil perubahan lain dipertahankan bila bentuknya masih bisa dibaca. Jika file berubah dan tidak bisa dipulihkan dengan aman, file itu **kept** dan harus dibersihkan manual.

Skill copy yang tidak berubah dihapus. Skill copy yang sudah diubah user dibiarkan dan dilaporkan sebagai `kept`. `.agents/skills` tetap ada selama masih dipakai target shared lain. Setelah target shared terakhir dilepas, copy yang tidak berubah baru dihapus. Base Claude kit tidak dilepas oleh `ees harness remove`.

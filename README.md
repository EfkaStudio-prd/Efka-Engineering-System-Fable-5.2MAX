# Efka Engineering System Fable 5.2 MAX

Versi 2.0.0-rc.1. Skor CI versi ini hanya sah bila tertulis di cabang `ci-evidence` (`latest/score/SCORECARD.md`) untuk commit yang kamu pakai; README ini tidak mengutip angka. Skor 100.0, READY, yang pernah dipublikasikan adalah milik versi 1.0.0-rc.1 saja. Gate adopsi di mesin kamu (model asli, pilot dan harness lain) masih NOT_RUN sampai kamu jalankan sendiri, lihat [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md).

## Apa ini

Satu perintah install, lalu coding agent kamu (Claude Code sebagai rujukan utama; Codex CLI, Gemini CLI, Cursor, Copilot CLI dan OpenCode lewat adapter) menjadi sistem engineering dengan guardrail, memori, bukti dan enam tim:
- **BUILD**: software dari ide sampai rilis teruji, perubahan codebase, reverse engineering yang sah dan craft.
- **DESIGN**: halaman web, layar app, dashboard dan diagram yang sengaja dirancang serta diperiksa aksesibilitasnya.
- **RESEARCH**: jawaban dari web, dokumen atau codebase dengan klaim yang terikat sumber, tanggal, konflik dan gap.
- **CONTENT**: dokumen Word, workbook Excel, deck PowerPoint, PDF dan prose yang siap dikirim.
- **OFFICE**: kesinambungan sesi, memori proyek, status answer-first, handoff dan ringkasan file besar.
- **CAD**: DXF, G-code, STL dan part dari dimensi untuk router CNC, laser dan printer 3D.

BUILD tetap mencakup tiga jalur kerja lama:
- **Software engineering**: dari ide sampai app siap pakai (gate G0 sampai G8).
- **Reverse engineering**: bedah software, format file, protokol, firmware secara sah dan berbasis bukti (R0 sampai R8).
- **Craft anything**: membuat versi sendiri dari sesuatu yang sudah ada tanpa menyalin (C0 sampai C5).

Untuk rujukan rinci enam tim, lihat [docs/TEAMS.md](docs/TEAMS.md). Katalog kit eksternal di `teams/CATALOG.md` hanya referensi; tidak ada yang dipasang otomatis.

## Referensi penerapan MAX di mesin produksi

![Struktur sistem MAX](docs/assets/system-structure-max.png)

Pada 2026-12-11 kit ini diterapkan penuh dari profil `min` menjadi sistem engineering maksimal di satu mesin produksi (WSL2, 92/93 tool terpasang, LSP 12 server, GPU RTX 3050 aktif, REA + Ghidra + IDA Free ter-wire). Tahapan upgrade, skor sebelum-sesudah, dan bukti test-nya dicatat di [docs/UPGRADE-MAX-2026-12-11.md](docs/UPGRADE-MAX-2026-12-11.md); catatan kanonis lengkap ada di repository penerapan `EfkaStudio-prd/efka-production`. Catatan ini adalah bukti penerapan lokal, bukan skor CI - skor resmi tetap hanya di cabang `ci-evidence`.

## Untuk siapa

Pemula vibe coding yang tidak mau pusing menyiapkan sandbox, guardrail, skill, memori, alat deterministik dan add-on dari nol. Cocok juga untuk engineering yang perlu bukti, pemeriksaan file dan handoff yang konsisten.

## Pasang (Ubuntu 22.04 atau 24.04, termasuk WSL2)

Claude Code saja:

```bash
sudo apt-get update && sudo apt-get install -y git && git clone https://github.com/EfkaStudio-prd/Efka-Engineering-System-Fable-5.2MAX.git ~/.ees/src && bash ~/.ees/src/install.sh
```

Dengan adapter harness tambahan, tambahkan `--harness` pada perintah install, misalnya:

```bash
sudo apt-get update && sudo apt-get install -y git && git clone https://github.com/EfkaStudio-prd/Efka-Engineering-System-Fable-5.2MAX.git ~/.ees/src && bash ~/.ees/src/install.sh --harness codex,gemini
```

Nilai yang tersedia untuk `--harness`: `claude`, `codex`, `gemini`, `opencode`, `copilot` dan `cursor`. Tanpa `claude` di daftar, Claude Code tidak dipasang. Repo ini privat, jadi `git clone` minta login GitHub (lihat [docs/WINDOWS-WSL2.md](docs/WINDOWS-WSL2.md)). Jangan pakai sudo untuk `install.sh`; skrip minta sudo sendiri saat perlu. Adapter juga dapat ditambah di proyek dengan `ees harness add <nama>`.

| Profil | Isi | Perintah |
|---|---|---|
| min | inti saja | `bash ~/.ees/src/install.sh --profile min` |
| std (default) | inti + Node ruang user + REA | `bash ~/.ees/src/install.sh` |
| max | std + browser, dotnet, kaitai, android, gh | `bash ~/.ees/src/install.sh --profile max` |

Lihat rencana tanpa mengubah apa pun: `bash ~/.ees/src/install.sh --dry-run`. Ghidra hanya lewat `--with native` (unduhan besar).

## Pakai

```bash
ees new proyek-pertama && cd proyek-pertama && claude
```

Di dalam Claude Code ketik `/ees-start`. Teks pembuka siap tempel ada di [prompts/FIRST_RUN.md](prompts/FIRST_RUN.md). Di harness lain, minta agent memakai skill `ees-start`; rincian adapter ada di [docs/HARNESSES.md](docs/HARNESSES.md).

| Perintah | Guna |
|---|---|
| `ees new <nama>` | proyek baru yang sudah dipasangi kit |
| `ees init` | pasang kit ke folder yang sudah ada (file kamu tidak ditimpa) |
| `ees doctor` | cek mesin dan proyek, dengan cara memperbaiki |
| `ees selftest` | uji guard hook proyek dengan semua fixture |
| `ees add <nama>` | pasang add-on (`ees add --list`) |
| `ees re` | sesi Claude Code dengan MCP reverse engineering (REA) |
| `ees update`, `ees uninstall --yes` | segarkan atau lepas kit dari proyek |
| `ees team [nama]` | lihat enam tim, skill, alat dan gate |
| `ees harness list|status|add|remove|sync` | lihat, pasang, segarkan atau lepas adapter harness |
| `ees worker init|project|agent|once|run|status|approve|submit|result` | worker antrean git: terima job dari orchestrator di mesin ini (lihat docs/WORKER-LINK.md) |

## Alat tim

Semua alat di bawah dipanggil lewat `bin/ees` dan implementasinya di `lib/eesx` memakai Python standard library only:

| Perintah | Guna |
|---|---|
| `ees check gcode|dxf|stl|web|diagram|doc|prose|cite|secrets|auto` | pemeriksaan deterministik untuk file deliverable; `auto` memilih dari ekstensi |
| `ees check cite <report> --sources <folder> --per-number` | pemeriksaan laporan terhadap folder sumber dan citation per angka |
| `ees pack <file-or-folder>` | outline singkat dengan nomor baris untuk file besar |
| `ees binview <file>` | triage biner statis; file tidak pernah dijalankan |
| `ees cad writer --out FILE` | membuat writer DXF mandiri di proyek |
| `ees cad init` | membuat contoh profil mesin di `cad/machines.json` |

`ees check` dan `ees cad` hanya pemeriksaan atau pembuatan artefak; agent tidak mengirim apa pun ke mesin. Untuk detail tim dan contoh gate, gunakan `teams/teams.json` dan `teams/CATALOG.md`, serta [docs/TEAMS.md](docs/TEAMS.md).

## Isi repo

- `install.sh`, `lib/`: installer dan pemeriksa mesin; `lib/eesx` berisi alat tim Python standard library only.
- `bin/ees`: CLI.
- `kit/`: yang masuk ke tiap proyek. 23 skill, 4 subagent, 4 rules, guard hook fail closed, settings sandbox ketat, template memori dan bukti.
- `teams/`: definisi enam tim dan katalog kit eksternal yang tidak dipasang otomatis.
- `addons/`: add-on opsional dengan versi dipin.
- `tests/`, `tools/`: uji L0 sampai L8 dan scorecard.
- `bench/`: aturan, task, checker tersembunyi dan runner benchmark L8.
- `playbooks/`: panduan langkah demi langkah.

## Pengujian dan skor

Scorecard versi 2 memiliki layer L0 sampai L8 dengan bobot `5, 10, 10, 15, 5, 20, 10, 10, 15` dan minimum cek `40, 40, 45, 20, 8, 90, 300, 30, 30`, berurutan dari L0 sampai L8. READY memerlukan skor minimal 98, tidak ada FAIL kritis dan setiap layer melaporkan minimum cek. L6 menguji alat tim, L7 menguji adapter harness dan L8 menjalankan benchmark arm kit serta tanpa kit dengan checker tersembunyi.

Cara lokal dan batas pembuktiannya ada di [docs/TESTING.md](docs/TESTING.md). Hasil CI versi 2 dibaca dari cabang `ci-evidence`, bukan dari README ini. Sesi nyata di harness selain Claude Code dan run dengan model gratis atau open source masih NOT_RUN.

## Dokumen

[Arsitektur](docs/ARCHITECTURE.md), [Keamanan](docs/SECURITY.md), [Pengujian dan skor](docs/TESTING.md), [Pilihan stack](docs/STACK.md), [Masalah umum](docs/TROUBLESHOOTING.md), [Gate adopsi](docs/ACCEPTANCE.md), [Windows + WSL2](docs/WINDOWS-WSL2.md).

Dokumen tambahan versi 2: [Tim](docs/TEAMS.md), [Harness](docs/HARNESSES.md), [Benchmark](docs/BENCHMARK.md) dan [Worker link](docs/WORKER-LINK.md).

Playbook: [01 hari pertama](playbooks/01-hari-pertama.md), [02 bangun app](playbooks/02-bangun-app.md), [03 ubah fitur](playbooks/03-ubah-fitur.md), [04 bedah codebase](playbooks/04-bedah-codebase.md), [05 reverse engineering](playbooks/05-reverse-engineering.md), [06 craft](playbooks/06-craft.md), [07 debug dan rilis](playbooks/07-debug-dan-rilis.md).

## Batas yang perlu kamu tahu

- Skor CI versi 2 hanya yang tertulis di cabang `ci-evidence`. Skor 100.0, READY, yang lama hanya untuk versi 1.0.0-rc.1.
- Benchmark tim (L8): 27 dari 30 baris pada run DEV. Arm dengan kit dan arm tanpa kit lolos jumlah cek yang sama, jadi kit belum terbukti membuat hasil lebih baik; lihat [docs/BENCHMARK.md](docs/BENCHMARK.md).
- L0 sampai L8 adalah bukti otomatis atau benchmark terkontrol, bukan bukti mutu kode model asli, model lain atau laptop kamu.
- Sesi nyata di harness selain Claude Code dan run dengan model gratis atau open source masih NOT_RUN.
- Tidak ada yang diuji pada mesin nyata, di perangkat lunak CAM atau di laptop pemilik. Gate A1 sampai A10 di [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md) harus kamu jalankan sendiri.
- Agent tidak bisa `git push`: kredensial disembunyikan dari sandbox. Kamu yang push dari terminal sendiri.
- Hanya untuk kerja yang sah: software milik sendiri atau yang boleh kamu periksa. Tidak untuk membobol DRM, lisensi, login atau kontrol akses.
